# 外部テンプレート

Naxus 製開発 SDK の JS アプリケーションで使える機能です。対象は [M26.2.2](../ROADMAP.md#m262-フロントエンドと描画エンジン) の静的検査です。`naxus check` と `naxus build` は同じ検査を行います。現在のビルドにはテンプレートの描画やイベントの登録は含まれません。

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

## 宣言と名前解決

- `@Component` はクラスに指定します。必須の `templateUrl` は宣言ファイルと同じディレクトリか、その配下の外部 `.html` を相対パスの文字列で指定します。埋め込みの `template`、重複、未知の設定はエラーです。`selector` と `styleUrl` は任意の空でない文字列です。要素の照合や CSS の読み込みは行いません。
- 画面の値は型を明記したフィールドから参照します。`string`、`int`、`boolean`、`double` と、これらの型または直接 import した構造体を要素とする `List<T>` に対応します。初期値には対応するリテラルまたは `new List<T> {}` を指定できます。`private` フィールドとコンストラクターの注入先はテンプレートの変数に含めません。
- 最も内側のブロックから外へ行変数と `#名前` の要素参照を探し、続いてクラスのフィールドを探します。`this.query` と書くとクラスのフィールドを直接選びます。要素参照は同じブロックの中で宣言より前からも見えます。
- 式には変数、フィールド参照、文字列・整数・真偽値のリテラル、同型の値の比較を使用できます。順序比較は数値が対象です。代入、表示式でのメソッド呼び出し、任意の JavaScript は使用できません。
- `@if` の条件は `boolean`、`@for` の反復対象は `List<T>`、必須の `track` の式は `int` または `string` です。行変数はキーと行本体で使えます。`@else` と `@empty` はそれぞれ直前の条件と反復に対応します。`@empty` から行変数は見えません。キーの実行時の重複や行の移動は検査対象外です。

## 4種類の型検査

| 種類 | 例 | 規則 |
|---|---|---|
| テキスト | `{{ count }}` | `string`、`int`、`boolean` を許可します。表示規則は文字列、十進整数、`true` / `false` です。リストや構造体の暗黙の文字列化は行いません。 |
| 属性 | `[attr.data-query]="query"` | `data-*`、`aria-*`、登録された属性名に `string` を指定します。固定属性の値はリテラルです。イベント属性や属性値の中の `{{ }}` は使えません。 |
| プロパティ | `[value]="query"` | `input`・`textarea`・`select` の `value` は `string`、これらの要素と `button` の `disabled`、`input` の `checked` は `boolean` です。 |
| イベント | `(input)="search(keyword.value)"` | 同じクラスの同期メソッドを1回呼び出す形で書きます。引数の個数・順序・型が一致し、戻り値は明示した `void` が必要です。 |

対応する要素、属性、プロパティ、イベントは [ブラウザモジュールの定義](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/browser/template.types) に限ります。HTML 全体を受理するパーサーではありません。属性値を引用符で囲み、要素名は小文字で指定します。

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
