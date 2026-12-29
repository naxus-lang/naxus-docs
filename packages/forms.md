# フォーム

M26.2.7 の開発 SDK で使用できます。[プロフィール編集](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/forms) は外部 HTML と機能単位の構成を使います。App はルートをマウントします。Signal や effect の登録はありません。

## 入力と保存

`Profile` は直接 import した構造体です。フィールドは `string` と `boolean` に対応し、初期値は空文字と false です。

```typescript
struct Profile {
  name: string;
  city: string;
  enabled: boolean;
}
```

コンポーネントには次のように宣言します。`FormGroup` と `FormControl` は JS コンポーネント用の組み込み型で、接続処理は SDK の公式モジュールから生成時に取り込みます。

```typescript
profile: FormGroup<Profile> = new FormGroup<Profile>();
note: FormControl<string> = new FormControl<string>("");

save(value: Profile): void {
  this.saved = value.name;
}
```

`saved` は画面表示用の string フィールドです。`templateUrl` で次の HTML を指定します。

```html
<form [formGroup]="profile" (submit)="save($event)">
  <input formControlName="name" required minlength="2" maxlength="50">
  <select formControlName="city" required>
    <option value="">選択してください</option>
    <option value="13">東京都</option>
    <option value="27">大阪府</option>
  </select>
  <input type="checkbox" formControlName="enabled">
  @if (profile.controls.name.touched) {
    @if (profile.controls.name.error == "required") { <small>氏名は必須です。</small> }
  }
  <button type="submit" [disabled]="profile.invalid">保存</button>
  <button type="reset">リセット</button>
</form>
<textarea [formControl]="note"></textarea>
```

submit はブラウザの既定送信を止めます。変換中とグループ無効時は保存せず、それ以外は全有効項目を touched にし、検証を通過した時だけ保存処理を呼びます。`$event` はその時点の独立した Profile です。DOM の再描画や HTTP 通信の完了を待つ必要はありません。個別に取り出す場合も `this.profile.value` で同じ型を取得します。無効な項目も値に含みます。送信先へのマッピングはアプリケーションが決めます。

## 検証と編集状態

- `required` は空文字を拒否し、チェックボックスでは true を要求します。前後の空白は保持します。`minlength` と `maxlength` は空でない文字列の Unicode スカラー数を検査します。ブラウザ自身の入力制限も適用されます。
- 初期接続時と値の変更時に同期検証します。単独のコントロールとテンプレートの `profile.controls.name` では `error` に最初のエラー名（`required`、`requiredTrue`、`minLength`、`maxLength`）または空文字が入ります。無効な入力も保持します。
- `valid`、`invalid`、`dirty`、`touched`、`disabled` が参照できます。ユーザーが変更した時に dirty、フォーカスを離れた時に touched になります。同期中の値の反映で dirty は立ちません。
- `setValue(value)`、`reset()`、`disable()`、`enable()` を使えます。reset は宣言時の値に戻して dirty と touched を解除します。一つのコントロールには同時に一つの要素を接続します。各行で個別状態が必要な場合は行の子コンポーネントに宣言します。

### 変換中のリセットと無効化

IME で変換中の文字は入力欄だけに表示します。[双方向入力](../language/templates.md#双方向入力)で値の変更が確定すると、コントロールに一度だけ反映します。変換中にリセットすると初期値に戻り、無効化すると直前の確定値に戻ります。どちらも未確定の文字は保存しません。

編集できる状態に戻ったら、変換の終了通知を待たずに通常入力や次の変換を始められます。例えば「東京」と表示された欄で「とう」の変換を始め、途中で欄を無効にすると「東京」に戻ります。再び有効にして全選択し、`ab` と入力すると、表示と保存値はどちらも `ab` になります。入力欄を外すと、その欄の変換状態とイベントの購読は終了します。

### 無効化と再接続

親の `FormGroup` または項目自身が無効な場合、項目の `disabled` は true になります。接続中の要素に固定の `disabled` 属性がある場合も同じです。単独の `FormControl` には親の条件がありません。無効な項目は編集と検証の対象から外れ、値は保持されます。無効化の切り替えだけでは `dirty` や `touched` は変わらず、Store に値を送信しません。

`enable()` は呼び出した対象の設定だけを解除します。親を有効に戻すと、その間に変更した項目自身の設定も反映されます。固定属性の効果は要素を外した時点で終わります。例えば `note.disable()` の後で接続先を通常の `textarea`、`<textarea disabled>`、通常の `textarea` の順に切り替えても、`note.enable()` まで編集できません。

## M32 のフォーム検証とメッセージ

入力中の検証と項目別のエラーは `FormControl` が管理します。コンポーネント側で標準メッセージを使うか、特定の違反に独自の文言を表示するかを選びます。以下は **暫定の記法** で、現行 SDK には未実装です。

```typescript
// registration-form.nx
struct RegistrationForm {
    @Min(3)
    username: string;

    @Email()
    email: string;
}

// register-component.nx
@Component({ selector: "app-register", templateUrl: "./register.html" })
class RegisterComponent {
    form: FormGroup<RegistrationForm> = new FormGroup<RegistrationForm>({
        username: {
            label: "ユーザー名",
            messages: { min: "公開する名前は{min}文字以上で入力してください。" }
        },
        email: { label: "メールアドレス" }
    });
}
```

`[formGroup]="form"` を指定したフォームの中では、表示位置だけを指定します。

```html
<input formControlName="username" required>
<small>{{ form.controls.username.errorMessage }}</small>
<input formControlName="email" required>
<small>{{ form.controls.email.errorMessage }}</small>
```

- `FormGroup` は入力型の `@Min`、`@Max`、`@Pattern`、`@Email` を各コントロールに適用します。HTML に同じ条件を重ねて書く必要はありません。フォームの `required` は空欄や未チェックを検査し、HTTP 入力の [`@Required()`](../language/syntax.md#m32-の構造体の初期化) はキーの有無を検査します。
- `label` だけを指定したメール欄では表示言語の標準メッセージを使います。ユーザー名は文字数不足のときだけ `messages.min` を使い、`{min}` に `3` を入れます。既存の `error` が返す `minLength` もこの設定に対応します。
- フォーカスを離れた後か送信操作の後に最初の違反を表示します。空欄では `required` が優先です。修正のたびに再評価し、表示する違反がなければ `errorMessage` は空文字です。

フォームが有効な場合だけ保存処理を呼びます。HTTP クライアントでは送信時に API の値検証を繰り返しません。API は受け取った入力を独立して検証します。

## Store との接続

コンポーネントで `Store<ProfileState>` を注入し、form に `[storeForm]="ProfileState.editForm"` を加えます。[State の実例](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/forms/features/profile/profile-state.nx) では `@Selector() editForm(model: ProfileModel): Profile` と `@Action(Profile) edit(ctx: StateContext<ProfileModel>, value: Profile): void` を対にします。名前の文字列パスや App への登録は不要です。

Store の現在値を接続時に読み、ユーザー編集と明示的な値変更だけを同期 dispatch します。Selector から届いた確定値を反映する処理は dispatch しません。同値の再入力、正規化、変更を受理しなかった場合にも入力を確定値へ合わせます。フォームの値自体に debounce はかけません。

確定値は State の DI スコープ、編集状態はコントロールを持つコンポーネント、IME とイベントは要素を含む表示範囲の寿命に従います。画面の破棄後も存続する State から再接続時に値を復元できます。dirty や touched は別の画面には引き継ぎません。

[双方向記法](../language/templates.md#双方向入力) · [Store の通知規則](store.md) · [生成と性能](../compiler/template-ir.md#フォームの更新)
