# 外部テンプレート

Naxus 製開発 SDK の JS アプリケーションで使える機能です。[M26.2.2 と M26.2.3](../ROADMAP.md#m262-フロントエンドと描画エンジン) では `naxus check` と `naxus build` が同じ検査を行います。明示的に[マウントする画面](#コンポーネントの生成と破棄)には直接 DOM を生成・更新する処理とイベント処理を出力します。

## 検索画面

[検索例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/templates) の `features/search/` に次の3ファイルを置きます。アプリケーションの `main.nx` から `SearchComponent` を import します。型検査のために状態管理や親子コンポーネントの生成は必要ありません。

`city.nx`

```typescript
struct City {
  id: int;
  name: string;
}
```

`search-component.nx`

```typescript
import { City } from './city.nx';

@Component({
  selector: "app-search",
  templateUrl: "./search.html"
})
class SearchComponent {
  query: string = "";
  count: int = 0;
  results: List<City> = new List<City> {};

  search(value: string): void {
    this.query = value;
  }

  clear(): void {
    this.query = "";
  }
}
```

`search.html`

```html
<label>都市名<input #keyword [value]="query" (input)="search(keyword.value)"></label>
<button type="button" (click)="clear()">クリア</button>
<p [attr.data-query]="query">検索語「{{ query }}」</p>
<p>検索結果 {{ count }} 件</p>
@if (count > 0) {
  <ul>
    @for (city of results; track city.id) {
      <li>{{ city.name }}</li>
    }
  </ul>
} @else {
  <p>該当する都市はありません。</p>
}
```

この例のフィールドは検査対象の型を示します。入力値から検索結果を求める処理は含みません。検索語「京」で2件となる設計上のデータと描画例は[テンプレート IR](../compiler/template-ir.md)を参照してください。

## 条件分岐と一覧

M26.2.6 から、マウントした画面でも制御ブロックを実行します。[都市検索](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/store)では `SearchState.results` の購読先で `this.results = cities;` と記述します。書き込み可能なコンポーネントの `List<T>` フィールドには同じ型の一覧をコピーできます。`@Input` は引き続き読み取り専用です。

`@if` の条件が同じ間は表示中の側を更新します。条件が切り替わると旧範囲を破棄し、該当する側だけを生成します。`@else` を省略した場合、偽のときは何も表示しません。一覧の外側を残して空表示に切り替える場合は次のように書けます。

```html
<ul>
  @for (city of results; track city.id) {
    <li>{{ city.name }}</li>
  } @empty {
    <li>該当する都市はありません。</li>
  }
</ul>
```

- 同じ `@for` の中で一意かつ安定したキーを指定します。整数は64ビットの値を保ち、文字列への変換はしません。別の一覧や別の画面とは独立です。
- 残ったキーの DOM と子コンポーネントを保ち、表示、子の入力、イベント引数には現在の行データを使います。削除時は子とその購読、リスナー、更新予約を解放します。同じキーが後で復帰した場合は新しい行になります。
- 要素がゼロの間は `@empty` の内容を維持します。省略時は空になります。行変数は `@empty` では使用できません。
- キーの重複時は、その一覧を変更する前に更新を拒否します。例えば `[1, 2, 2]` なら `Duplicate track key 2 at indices 1 and 2` と反復箇所の番号が出ます。添字は0始まりです。次の正常な更新で再開できます。画面全体や Store の変更を巻き戻す処理はありません。
- 開発サーバーが Source Map に付ける `x_naxus.tracks` の `id` が診断の反復箇所に対応します。`path` は外部 HTML、`offset` はキー式先頭の0始まりの Unicode スカラー位置です。配信 JS には HTML のパスや内容を埋め込みません。

## コンポーネントの生成と破棄

[動作する検索例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/components)は、親と子の宣言、サービス、外部 HTML と寿命の試験を `features/search/` にまとめています。アプリの `App` が [BrowserApplication](../packages/browser.md#browserapplication) をコンストラクターで受け取り、`this.ui.mount<SearchComponent>("search")` で ID が `search` の要素に画面を作ります。

親は `SearchInputComponent` を通常の `.nx` import で直接参照します。子の `selector` は `app-search-input` です。親の `search.html` に同じタグを二つ書くと、二つのインスタンスが作られます。

```html
<app-search-input [value]="first" (searched)="searchFirst($event)"></app-search-input>
<app-search-input [value]="second" (searched)="searchSecond($event)"></app-search-input>
```

子の宣言を抜粋します。

```typescript
@Component({
  selector: "app-search-input",
  templateUrl: "./search-input.html"
})
class SearchInputComponent {
  @Input({ required: true })
  value: string;

  @Input()
  disabled: boolean = false;

  @Output()
  searched: EventEmitter<string> = new EventEmitter<string>();

  draft: string = "";

  onChanges(): void {
    this.draft = this.value;
  }

  change(value: string): void {
    this.draft = value;
    this.searched.emit(value);
  }
}
```

子の `search-input.html` は各インスタンスの入力要素を参照します。

```html
<input #keyword [value]="draft" [disabled]="disabled" (input)="change(keyword.value)">
```

### 入力と通知

- 入力と通知の値には `string`、`int`、`double`、`boolean` を使えます。フィールドは公開し、型を明記します。`private` と再代入は禁止です。
- `@Input({ required: true })` は親からの指定が必須です。`@Input()` は省略時の初期値を宣言します。`[value]="first"` は親の式を検査し、`value="東京"` は文字列を渡します。暗黙の型変換や同じ入力の二重指定は認めません。
- `@Output()` の型と初期化式には同じ `EventEmitter<T>` を指定します。`emit(value)` は型が一致する値を一つ受け取り、親に同期通知します。親の `$event` は T です。ハンドラーは同期の `void` メソッドです。通知名に `input` と `click` は使えません。
- 子は直接 import した宣言から解決します。未解決、候補の重複、自己参照、入力不足は子タグで診断します。未知の入力・通知は名前、型不一致は式または引数、宣言の誤りは該当する `.nx` に報告します。子のタグ内への内容の挿入には対応していません。

### 寿命

親から HTML の記述順で子を生成します。フィールドと [DI の共有範囲](../compiler/dependency-injection.md#ブラウザの画面スコープ)を準備し、通知を接続してから入力を渡します。入力を受け取った場合の `onChanges()`、初回だけの `onInit()`、DOM の初期化とイベント登録が続きます。各フックは任意の引数なし同期メソッドで、戻り値は `void` です。

親のイベント処理が終了すると、その親から子に渡す値を再評価し、入力が変わった子の `onChanges()` を呼びます。イベントと所有者付き購読による表示変更はマイクロタスクでインスタンスごとにまとめます。Store の通知やイベントの直後には DOM に以前の値が残ることがあります。更新処理は子への入力を確認し、変化があれば `onChanges()` を呼んでから DOM を更新します。初期購読の同期通知は初期表示に取り込みます。破棄した対象への予約は無効です。

[固定 DOM の更新処理](../compiler/template-ir.md#固定-dom-の更新処理)と同じく、一覧の各行でもテキスト、属性、プロパティの変更を個別に反映します。CSS の適用は含みません。

画面を破棄すると、生成の逆順に子を破棄してから親を解放します。各インスタンスは受信を止め、所有する[購読](reactive.md)、親への通知接続とテンプレートのリスナーを解除し、`onDestroy()` を一度だけ実行して DOM を取り除きます。生成途中の失敗でも作成済みの子と登録を解放します。

## M32 の Web コンポーネントの CSS

M32.1.1 で決定した設計です。開発 SDK では、ブラウザでの描画時にコンポーネントごとの専用 CSS を適用できます。

[外枠を二か所に置く例](../packages/browser.md#m32-の-web-画面の配置)では、共通の `styles.css` を入口 HTML の `link` で読み込みます。共通 CSS は `style` にも書けます。コンポーネント専用の `app.css` は、宣言元の `.nx` からの相対パスで `@Component` の任意の `styleUrl` に指定します。`@WebApplication` や `naxus.toml` への再登録は不要です。指定したファイルがなければ `naxus check` と `naxus build` が `styleUrl` の位置でエラーを報告します。

```css
/* app.css */
.title { padding: 12px; }
:host(.compact) .title { padding: 4px; }
```

コンパイラは `.title` の適用先をこのコンポーネントのテンプレート内に限定します。`:host` は配置先の `<app-root>` 自身を表すので、`class="compact"` が付いた側の見出しだけ余白が 4px になります。別のコンポーネントや子のテンプレート内にある同名のクラスには、この規則は直接一致しません。共通 CSS と通常の CSS の継承は有効です。

同じ型を複数配置しても専用 CSS は一度だけ読み込みます。SSR・SSG・ISR の初期 HTML に、初期表示に必要な CSS の参照を含める処理は未実装です。[遅延読み込み](../packages/router.md#m32-のルート設計)の画面では、表示前に必要な CSS を読み込みます。[Tailwind CSS](../tooling/cli.md#m32-の-tailwind-css-の導入) も共通 CSS として併用できます。

## 宣言と名前解決

以下は現行の Web 向け開発 SDK の規則です。[Web 画面の外枠](../packages/browser.md#m32-の-web-画面の配置)には `selector` が必要です。

- `@Component` はクラスに指定します。必須の `templateUrl` は宣言ファイルと同じディレクトリか、その配下の外部 `.html` を相対パスの文字列で指定します。埋め込みの `template`、重複、未知の設定はエラーです。`selector` は小文字で始まるハイフン付きの要素名です。外枠にも子の要素にも使わない場合は省略できます。`scope` は直接 import したスコープのクラスです。
- `styleUrl` は省略できます。指定する場合は宣言ファイルと同じディレクトリか、その配下にある `.css` への相対パスを使います。Web 画面で指定したファイルがない場合、`check` と `build` は `styleUrl` の位置を示します。開発 SDK はコンポーネントの描画処理と一緒に専用 CSS を出力します。ブラウザでは `@scope` を使い、最初の描画前にコンポーネントの型ごとに一度だけ `style` 要素を追加します。
- 画面の値は型を明記したフィールドから参照します。`string`、`int`、`boolean`、`double` と、これらの型または直接 import した構造体を要素とする `List<T>` に対応します。初期値には対応するリテラルまたは `new List<T> {}` を指定できます。`private` フィールドとコンストラクターの注入先はテンプレートの変数に含めません。
- 最も内側のブロックから外へ行変数と `#名前` の要素参照を探し、続いてクラスのフィールドを探します。`this.query` と書くとクラスのフィールドを直接選びます。要素参照は同じブロックの中で宣言より前からも見えます。
- 式には変数、フィールド参照、文字列・整数・真偽値のリテラル、同型の値の比較を使用できます。順序比較は数値が対象です。代入、表示式でのメソッド呼び出し、任意の JavaScript は使用できません。
- `@if` の条件は `boolean`、`@for` の反復対象は `List<T>`、必須の `track` の式は `int` または `string` です。行変数はキーと行本体で使えます。`@else` と `@empty` はそれぞれ直前の条件と反復に対応します。`@empty` から行変数は見えません。キーの重複は実行時に診断します。

## 4種類の型検査

| 種類 | 例 | 規則 |
|---|---|---|
| テキスト | `{{ count }}` | `string`、`int`、`boolean` を許可します。表示規則は文字列、十進整数、`true` / `false` です。リストや構造体の暗黙の文字列化は行いません。 |
| 属性 | `[attr.data-query]="query"` | `data-*`、`aria-*`、登録された属性名に `string` を指定します。固定属性の値はリテラルです。イベント属性や属性値の中の `{{ }}` は使えません。 |
| プロパティ | `[value]="query"` | `input`・`textarea`・`select` の `value` は `string`、これらの要素と `button` の `disabled`、`input` の `checked` は `boolean` です。 |
| イベント | `(input)="search(keyword.value)"` | 同じクラスの同期メソッドを1回呼び出す形で書きます。引数の個数・順序・型が一致し、戻り値は明示した `void` が必要です。 |

標準の要素、属性、プロパティ、イベントは [ブラウザモジュールの定義](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/browser/template.types) に限ります。HTML 全体を受理するパーサーではありません。属性値を引用符で囲み、要素名は小文字で指定します。

`input` イベントは `input` と `textarea`、`click` は対応する全要素で使用できます。`#keyword` は入力要素を指すので `keyword.value` は `string` です。イベント式の中では `$event.type` も `string` として扱います。`$event` 自体を引数に渡す場合は、イベントに対応する `InputEvent` を `@naxus/browser/input-event` から、または `MouseEvent` を `@naxus/browser/mouse-event` から import します。[Browser API](../packages/browser.md) の `JsHandler` は従来どおり引数なしのメソッド参照を受け取ります。

## 診断と再検査

| 入力 | 報告箇所 | 理由 |
|---|---|---|
| `{{ qurey }}` | `qurey` | 名前が見つかりません。 |
| `{{ results }}` | `results` | `List<City>` は表示できません。 |
| `[attr.data-query]="count"` | `count` | `string` が必要です。 |
| `<p [value]="query"></p>` | `value` | `p` には対応するプロパティがありません。 |
| `<input [value]="count">` | `count` | `input.value` は `int` を受け取りません。 |
| `(input)="search(count)"` | `count` | ハンドラーの引数には `string` が必要です。 |
| `{{ city.nmae }}` | `nmae` | 行の型にこのフィールドがありません。 |

設定やファイルの指定に誤りがある場合は宣言元の `.nx`、テンプレートの誤りは元の HTML に報告します。解析した版の Unicode スカラー値で開始位置と終端を含まない終了位置を保持します。CLI の行と列は1始まりです。LSP は同じ版のテキストから0始まりの UTF-16 列を計算します。例えば `<p>京𠮷 {{ query }} / {{ qurey }}</p>` の `qurey` は CLI の24列目、LSP の文字オフセット24です。

開発サーバーは HTML の変更も監視します。検査に失敗すると直前の正常な配信内容を維持し、修正後に再検査します。テンプレートの監視用パスはアプリ JS に含めません。

## 双方向入力

M26.2.7 では、書き込み可能なコンポーネントの公開フィールドを次のように結びます。

```html
<input [(value)]="query">
<textarea [(value)]="description"></textarea>
<input type="checkbox" [(checked)]="enabled">
<select [(value)]="city">
  <option value="13">東京都</option>
  <option value="27">大阪府</option>
</select>
<app-search-input [(value)]="query"></app-search-input>
```

- 入力の type を省略した場合と text・search・password、textarea、単一選択の select は string、checkbox は boolean を使います。複数選択、数値への自動変換、ファイル入力には対応しません。
- 子の `[(x)]` は同型の `@Input() x` と `@Output() xChange` を要求します。子では `<input [value]="value" (valueChange)="change($event)">` として、確定した文字列を同期メソッドで親へ通知できます。既存の `(input)` は生のイベントを扱います。引数なしの `(change)`、`(blur)` ハンドラーも使用できます。
- 子の Input 自体、行変数、要素参照、プロパティ経由の代入や計算式は書き込み先にできません。一つの入力に同じ値の明示バインディング、更新イベント、フォームコントロールを重複して指定できません。型不一致は値、重複は該当する名前で診断します。
- 変換中の文字列は DOM だけに残し、通常の外部更新は表示への反映を保留します。入力が変わって確定したら確定値を優先し、元の値に戻った場合は最新のモデルを表示します。同値は通知も再代入もしません。値の差し替え時はフォーカス中のテキスト要素の選択開始・終了・方向を、新しい長さに収まる範囲で復元します。

複数の項目を一緒に検証して送信する方法は [フォームと Store の連携](../packages/forms.md) を参照してください。

## リンクと画面の表示位置

[子ルートを表示する各外枠](../packages/router.md#子画面の切り替え)に、空の `<router-outlet></router-outlet>` を一つ置きます。分岐や行の外に固定し、名前や属性は付けません。`pages` のリンクには `<a [routerLink]="/settings/security">設定</a>` のように親からのパスを含めます。既存の `@Component({ templateUrl: "./app.html", routes: AppRoutes })` とルート型を使う表では、直接 import したルート型を `<a [routerLink]="HomeRoute">ホーム</a>` の形で指定できます。パラメーター付きのルートは同じ要素の `[routerParams]` を宣言された構造体と照合します。

通常の a 要素は固定の href（先頭が `/`、`#`、`http://`、`https://`）、target、rel、download に対応します。routerLink と固定 href の重複はエラーです。[ルート表と画面の寿命](../packages/router.md)を参照してください。
