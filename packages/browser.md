# ブラウザの DOM とイベント

M26.1.4 の Naxus 製開発 SDK で利用できます。アプリの [マニフェスト](../tooling/package-manager.md) に `target = "js"` を指定します。Native での import は NX2604 になります。

```nx
import { Browser } from '@naxus/browser/browser';

class App {
  constructor(private browser: Browser) {}

  display(): void {
    this.browser.setText("result", this.browser.inputValue("query"));
  }

  @Requires("runtime")
  run() {
    this.browser.onInput("query", this.display);
    this.display();
    return 0.0;
  }
}
```

HTML に対応する ID を置き、ブラウザから生成物を直接読み込みます。以下は同じディレクトリのアプリを Debug ビルドした例です。M26.1.5 の開発 SDK では、アプリのディレクトリで [`naxus dev`](../tooling/cli.md#ブラウザ開発サーバー) を実行すると、編集後の再ビルドと再読み込みを自動化できます。M26.1.6 の [`naxus debug --stdio`](../tooling/cli.md#ブラウザデバッガー) は専用の Chrome で .nx の停止とステップ実行に対応します。

```html
<label>検索語 <input id="query"></label>
<output id="result" for="query"></output>
<script type="module" src="./out/debug/main.mjs"></script>
```

[外部テンプレート](../language/templates.md)のイベント式は、引数を含めてコンパイル時に検査します。

## BrowserApplication

M26.2.3 の開発 SDK で `@naxus/browser/browser-application` から import し、`App` のコンストラクターで注入します。

```typescript
import { BrowserApplication } from '@naxus/browser/browser-application';
import { SearchComponent } from './features/search/search-component.nx';

class App {
  constructor(private ui: BrowserApplication) {}

  run() {
    this.ui.mount<SearchComponent>("search");
    return 0.0;
  }
}
```

- `mount<T>(id)` は直接 import したルートの型 T をコンパイル時に決め、指定した要素の内容を置き換えます。開発版ではアプリごとにルート型を一つ指定し、同じ型を別々の ID にマウントできます。必須入力を持つルートは指定できません。要素が存在しない場合や使用中の ID に再度マウントした場合は例外になります。
- `run()` が終了しても画面は残ります。`unmount(id)` は対応する画面を子から順に破棄し、ホスト要素を残します。破棄済みの ID には何もしません。再マウント時は新しい画面とスコープを生成します。
- [Store と都市検索](store.md)では同じ起動コードを使い、State の宣言と利用を検索機能の中で完結させます。
- コンポーネントから直接登録した `Browser.onClick`・`onInput` はそのインスタンスの破棄時に、`@Scoped` サービスからの登録はスコープの破棄時に解除します。同じ実体から同じ要素、イベント、メソッドを再登録しても配信は一度です。App からの登録は画面の破棄後も残ります。

以下は直接 DOM を操作する API です。

## Browser のメソッド

第1引数は要素の ID です。`#` は付けません。要素が見つからない場合や、入力欄に別の種類の要素を指定した場合は、対象 ID を含む例外が発生します。

| メソッド | 動作 |
|---|---|
| `inputValue(id: string): string` | input 要素の現在の値を取得します。 |
| `setValue(id: string, value: string): void` | input 要素の値を変更します。変更に伴う input イベントは発行しません。 |
| `setText(id: string, value: string): void` | textContent を更新します。入力に含まれる HTML は文字列として表示されます。 |
| `setInt(id: string, value: int): void` | 整数を十進表記で表示します。JS の Number への変換による丸めを避けます。 |
| `onInput(id: string, handler: JsHandler): void` | input 要素の input イベントを購読します。 |
| `onClick(id: string, handler: JsHandler): void` | HTML 要素の click イベントを購読します。 |

`JsHandler` は SDK の登録用引数です。`this.display` のように、現在のクラスの引数なし・戻り値 `void` のメソッドを指定します。`this.display()` は呼び出し式なので登録には使えません。同じ要素の同じイベントに同じメソッドを重ねて登録しても、1イベントで実行されるのは1回です。

[依存制約](../adr/compiler/0087-browser-rendering.md#依存制約の宣言)を明示する場合は、接続に使う Naxus ランタイムと、登録先の処理が必要とする依存を含めます。`@Requires("dom")` は NX2620 です。検索・集計を独立したサービスに置けば、同じソースを Native と JS で照合できます。

[実装と試験の範囲](../adr/compiler/0087-browser-rendering.md#m2614-の実装範囲)

## HTTP クライアント

開発 SDK の JS ターゲットでは、次のように同一オリジンの JSON API を呼び出します。[記事アプリ](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/article-app)は一覧と編集を含む例です。

```nx
import { HttpClient } from '@naxus/browser/http-client';

@Component({ selector: "app-reader", templateUrl: "./reader.html" })
class Reader {
  ticket: int = 0;
  title: string = "";

  constructor(private http: HttpClient) {}

  onInit(): void {
    this.ticket = this.http.request("GET", "/api/articles/sample", "", this.loaded);
  }

  loaded(): void {
    if (this.http.kind(this.ticket, 0, "title") == "string") {
      this.title = this.http.text(this.ticket, 0, "title");
    }
  }
}
```

- `request(method, url, body, done): int` は要求番号を返します。GET と HEAD は本文を送りません。ほかのメソッドは JSON 文字列を送ります。リダイレクトは拒否します。要求ごとに番号を保持し、置き換える前に `cancel(ticket)` で取り消します。取消と画面破棄では完了処理を呼びません。
- 引数なしの `done(): void` の実行中だけ結果を参照できます。`status(ticket)` は HTTP コードです。通信失敗と15秒のタイムアウトでは 0 です。`count(ticket)` は成功時のオブジェクト数です。単一オブジェクトは1行、配列は要素数、非成功や不正な形式は -1 です。
- `kind(ticket, row, key)` で0始まりの行の項目を検査します。`"string"` は `text(ticket, row, key)`、安全な整数を示す `"int"` は `integer(ticket, row, key)` で読みます。型の違う項目を読むと例外になります。型付き構造体への自動変換は行いません。
- `quote(value)` は JSON の文字列リテラル、`decimal(value)` は整数の十進文字列、`segment(value)` は URL のパス要素用の符号化結果を返します。

[要求と画面の寿命](../adr/compiler/0087-browser-rendering.md#m27-記事アプリと-http-要求)
