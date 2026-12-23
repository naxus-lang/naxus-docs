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
- `setValue(value)`、`reset()`、`disable()`、`enable()` を使えます。reset は宣言時の値に戻して dirty と touched を解除します。無効化した項目は検証対象から外れます。一つのコントロールには同時に一つの要素を接続します。各行で個別状態が必要な場合は行の子コンポーネントに宣言します。

## Store との接続

コンポーネントで `Store<ProfileState>` を注入し、form に `[storeForm]="ProfileState.editForm"` を加えます。[State の実例](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/forms/features/profile/profile-state.nx) では `@Selector() editForm(): Profile` と `@Action(Profile) edit(value: Profile): void` を対にします。名前の文字列パスや App への登録は不要です。

Store の現在値を接続時に読み、ユーザー編集と明示的な値変更だけを同期 dispatch します。Selector から届いた確定値を反映する処理は dispatch しません。同値の再入力、正規化、変更を受理しなかった場合にも入力を確定値へ合わせます。フォームの値自体に debounce はかけません。

確定値は State の DI スコープ、編集状態はコントロールを持つコンポーネント、IME とイベントは要素を含む表示範囲の寿命に従います。画面の破棄後も存続する State から再接続時に値を復元できます。dirty や touched は別の画面には引き継ぎません。

[双方向記法](../language/templates.md#双方向入力) · [Store の通知規則](store.md) · [生成と性能](../compiler/template-ir.md#フォームの更新)
