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
