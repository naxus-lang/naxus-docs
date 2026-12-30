# ブラウザの DOM とイベント

開発 SDK の Web アプリは [画面の登録](#m32-の-web-画面の配置)からブラウザ用 JS を生成します。アプリの `target` は指定できません。

## M26 の DOM 直接操作の試作

以下は当時の JS 単独出力を使った内部比較用の例です。

```nx
import { Browser } from '@naxus/browser/browser';

class App {
  constructor(private browser: Browser) {}

  display(): void {
    this.browser.setText("result", this.browser.inputValue("query"));
  }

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

## M32 の静的ファイル配信

[M32.4.1 の開発 SDK](https://github.com/naxus-lang/naxus-docs/issues/125) では、Native の Web アプリだけで UTF-8 の HTML と CSS を配信できます。画面登録、ブラウザ用 JS の生成、SSR、API、DB は不要です。[静的サイトの実例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/static-web) は次の `src/main.nx` を使います。

```typescript
import { WebApplication } from '@naxus/app';
import { WebServer } from '@naxus/web';

@WebApplication()
class App {
    constructor(private web: WebServer) {}

    run() { return this.web.listen(8080); }
}
```

例の `naxus.toml` があるディレクトリで、次の順に実行します。

```sh
naxus check
naxus build --release
./out/release/static-web --port 8081
```

ブラウザで `http://127.0.0.1:8081/` を開き、Ctrl+C で停止できます。`--port` を省くと、この例では `8080` で待ち受けます。現在の `listen` は整数リテラルを受け取ります。起動時には `--port` と 1〜65535 の十進数を指定して、同じ実行ファイルを別ポートで動かせます。

ビルド時にパッケージ直下の `public/` を探索し、検査したファイルの内容を実行ファイルに組み込みます。入口が `src/main.nx` でも `src/public/` は探索しません。ディレクトリ登録や `naxus.toml` の追加設定は不要です。公開ファイルを追加、変更、削除したときは再ビルドしてください。起動時の作業ディレクトリや要求パスを使ったファイル探索は行いません。

| ファイル | URL | Content-Type |
|---|---|---|
| `public/index.html` | `/` | `text/html; charset=utf-8` |
| `public/about.html` | `/about.html` | `text/html; charset=utf-8` |
| `public/css/site.css` | `/css/site.css` | `text/css; charset=utf-8` |

`GET` は元のバイト列を返します。`HEAD` は同じステータス、MIME とバイト数の `Content-Length` を返し、本文を送りません。クエリはファイル選択に使いません。`public/` がなくても起動でき、未登録のパスや対象外のメソッドには空の 404 を返します。`/index.html` を `/` の別名にしたり、未知のパスに先頭ページを返したりしません。

公開対象は拡張子が小文字の `.html` と `.css` で、名前には半角英数字、`_`、`-`、`.` を使えます。先頭が `.` の名前、予約パスの `/out` と `/__naxus` 以下、シンボリックリンクと複数のハードリンクを持つファイルは除外します。パッケージ直下の画面用 `index.html` や翻訳辞書も公開されません。

[画面の登録](router.md#画面の登録と分割)を併用した場合、`naxus check` と `naxus build` は公開ファイルと画面が同じ URL を使うと、ファイルと登録位置を示してエラーにします。公開 URL の重複検査には配信対象になる前の拡張子なしのファイルも含めます。

| 公開ファイル | 画面 | 結果 |
|---|---|---|
| `public/index.html` | `/` | 同じ URL を使うためエラー |
| `public/article/help` | `/article/:slug`（`slug: string`） | `help` が有効な値なのでエラー |
| `public/article/help` | `/article/:id`（`id: int`） | `help` は整数に一致しないため共存可能 |

画面を登録したアプリでは、開発 SDK が[配信用の一式](../adr/compiler/0087-browser-rendering.md#開発-sdk-の画面と資産の受け渡し)を同じプロファイルの `.naxus-web/` に組み立てます。配信用の `public/` には生成した `main.mjs`、上記の HTML・CSS、`.png` と直下の `favicon.ico` が入ります。パッケージの `public/main.mjs` と `public/main.mjs.map` は生成物と衝突するため拒否します。隠しファイル、リンク、対象外の拡張子は取り込みません。パッケージ直下の `i18n/` にある辞書（`.json`）は一式の中で公開ファイルと分けます。

### 画面を登録した Web と API の分離起動

[分離起動に対応する開発 SDK](https://github.com/naxus-lang/naxus-docs/issues/127) では `.naxus-web/native` を一式の中で起動します。単体の実行ファイルを起動した場合は、従来の HTML・CSS のみを配信します。次は Web をポート 8081 で公開し、別に起動した API に接続する例です。

```sh
./out/release/.naxus-web/native --port 8081 --api-port 19273
```

起動時に実行ファイルの位置を基準に、ファイル一覧と `.version`、`web-v1` 内の版と経路表を照合します。一式が壊れていると起動しません。起動後は検査した内容を保持するため、新しい一式への切り替えには Web を再起動します。API の再起動時に Web の再ビルドや再起動は不要です。

- `GET` と `HEAD` では公開対象の HTML・CSS に加え、`/main.mjs` と生成した `/screen-<SHA-256>.mjs` を `text/javascript; charset=utf-8`、PNG を `image/png`、`/favicon.ico` を `image/x-icon` で返します。Debug のマップ、翻訳辞書、型と経路の記録、実行ファイルは配信しません。
- 登録済みのクライアント描画の URL には生成した入口 HTML を返します。文字列内のピリオドは[ルーターの規則](router.md)に従い `%2E` を使います。欠落資産、未知のパス、対象外のメソッドは空の 404 です。
- テキストは `Accept-Encoding` に応じて gzip 圧縮し、`Vary: Accept-Encoding` を付けます。公開資産には `nosniff`、`no-store`、`no-referrer` を指定します。HTML にはさらに `X-Robots-Tag: noindex, nofollow` と、外部スクリプトと接続先を同一オリジンに限る CSP を設定します。入口 HTML のインラインスクリプトには、検査済みの内容から計算した SHA-256 を指定します。イベント属性や任意のインラインスクリプトの実行は許可しません。
- `--api-port` を指定すると、`/api` と `/api/` 以下だけを `127.0.0.1` の指定ポートへ送ります。ポートは 1〜65535 で、Web と別の値を使います。指定を省いた場合は 404 です。`/apiary` は API には届きません。クエリと本文を保持し、応答のステータス、型、長さと本文を引き継ぎます。再送や転送先の追跡は行いません。接続不能や不完全な応答は 502、5 秒の期限切れは 504 です。受け取れる Native API の応答はヘッダー込みで 16 MiB までです。

[言語の接頭辞](router.md#m32-の言語別-url)を含む衝突検査、SSR、SSG、ISR と認証の接続確認は後続の対象です。

## M32 の Web 画面の配置

[M32.1.1 で決定した設計](../adr/compiler/0087-browser-rendering.md#m32-の-web-画面の配置と-css)です。[開発 SDK の実例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/web-screens)は、入口 HTML にある二つのカウンターを別々に操作できます。専用 CSS と初期 HTML の組み立ては別工程です。[ルートの登録例](router.md#画面の登録と分割)の外枠を入口 HTML の二か所に配置します。import は省略しています。

```typescript
// main.nx
@WebApplication({ root: AppComponent, routes: AppRoutes })
class App {
    constructor(private web: WebServer) {}
    run() { return this.web.listen(8080); }
}

// app-component.nx
@Component({
    selector: "app-root",
    templateUrl: "./app.html",
    styleUrl: "./app.css"
})
class AppComponent {}
```

```html
<!-- index.html -->
<link rel="stylesheet" href="/styles.css">
<app-root></app-root>
<app-root class="compact"></app-root>
```

```html
<!-- app.html -->
<header class="title">記事</header>
<router-outlet></router-outlet>
```

- `root` は外枠の型です。単画面では `routes` と `router-outlet` を省けます。静的ファイルを配信するだけなら `@WebApplication()` を使い、外枠や専用タグ、ブラウザ用 JS は不要です。
- 外枠の `selector` は必須です。小文字で始まるハイフン付きの要素名を使います。配置のための `id` や手動の `mount()` は不要です。入口 HTML に一致する要素が一つもなければ、`naxus check` と `naxus build` が外枠の宣言と対象 HTML を示してエラーにします。
- 通常は一か所に置きます。例のように独立した二か所に書くと、両方に `AppComponent` が生成されます。各インスタンスのフィールドと画面スコープは独立し、URL とアプリ全体で共有する [Store](store.md) の状態は共通です。[専用 CSS](../language/templates.md#m32-の-web-コンポーネントの-css) で二つ目だけ余白を変えられます。
- 配置の対象は入口 HTML に直接書いた要素です。別の静的 HTML や起動後に挿入された同名の要素には自動で配置しません。`router-outlet` は各外枠の中で URL に対応した子画面を表示する位置です。

## BrowserApplication

次の例は M26.2.3 の手動起動方式です。現在の開発 SDK ではこの方式を拒否します。[画面の登録](#m32-の-web-画面の配置)を使ってください。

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
| `setInt(id: string, value: int): void` | 符号付き 32 ビットの整数を十進表記で表示します。 |
| `setI64(id: string, value: i64): void` | 符号付き 64 ビットの整数を BigInt で受け取り、丸めずに十進表記で表示します。 |
| `onInput(id: string, handler: JsHandler): void` | input 要素の input イベントを購読します。 |
| `onClick(id: string, handler: JsHandler): void` | HTML 要素の click イベントを購読します。 |

`JsHandler` は SDK の登録用引数です。`this.display` のように、現在のクラスの引数なし・戻り値 `void` のメソッドを指定します。`this.display()` は呼び出し式なので登録には使えません。同じ要素の同じイベントに同じメソッドを重ねて登録しても、1イベントで実行されるのは1回です。

ブラウザへの接続には Naxus ランタイムを使います。[`@Requires` の廃止方針](../adr/compiler/0087-browser-rendering.md#依存制約の宣言)に従い、利用側で依存を列挙する必要はありません。検索・集計を独立したサービスに置けば、同じソースを Native と JS で照合できます。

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

- `request(method, url, body, done): int` は要求番号を返します。GET と HEAD は本文を送りません。ほかのメソッドは JSON 文字列を送ります。同一オリジンの資格情報を使い、ブラウザの HTTP キャッシュを読み書きせず、リダイレクトを拒否します。要求ごとに番号を保持し、置き換える前に `cancel(ticket)` で取り消します。取消と画面破棄では完了処理を呼びません。
- 引数なしの `done(): void` の実行中だけ、その要求の結果を参照できます。別の要求を開始しても元の結果を保持します。完了処理が入れ子になった場合は最も内側の結果だけを公開し、復帰時に元の結果に戻します。処理中に取り消した結果は直ちに参照できなくなります。`status(ticket)` は HTTP コードです。通信失敗と15秒のタイムアウトでは 0 です。`count(ticket)` は成功時のオブジェクト数です。単一オブジェクトは1行、配列は要素数、非成功や不正な形式は -1 です。
- `body(ticket)` は応答本文の文字列、`contentType(ticket)` は Content-Type からパラメーターを除いて小文字にしたメディア型です。非成功の HTTP 応答でも読み取れます。未受信、通信失敗、完了処理の終了後は空文字列です。
- `kind(ticket, row, key)` で0始まりの行の項目を検査します。`"string"` は `text(ticket, row, key)`、安全な整数を示す `"int"` は `integer(ticket, row, key)` で読みます。型の違う項目を読むと例外になります。型付き構造体への自動変換は行いません。
- 開発 SDK では、単一オブジェクトと配列のどちらも、[元の十進表現から判定](../adr/compiler/0023-json-collections-and-db-updates.md#開発-sdk-の-json-整数判定)します。`1`、`1.0`、`1e2` は整数です。`1.25`、`1.00000000000000001`、`1e-400` は `"number"` で、`integer` は型不一致になります。開発版の行 API と `Json.decodeStrict` の `int` は −2147483648 ～ 2147483647 を受け取れます。大きな整数は `Json.decodeStrict` で `i64` のフィールドに読み取ります。
- 行 API で整数を読むには、`JSON.parse` の reviver に数値の原文（`context.source`）を渡すブラウザが必要です。原文を取得できない場合、`kind` は数値に `"number"` を返し、`integer` は型不一致になります。
- `quote(value)` は JSON の文字列リテラル、`decimal(value)` は整数の十進文字列を返します。
- `segment(value): string` は URL のパス要素を1つ符号化します。空文字、単独の `.` と `..`、単独サロゲートなど符号化できない入力には空文字を返します。**連結前に戻り値を確認し、空文字なら URL を組み立てず、送信を中止してください。** `%2E` と `%2E%2E` も URL の解決時にそれぞれ現在の階層と親の階層を指すため、置き換えには使えません。`a.b` と `...` はそのまま使えます。`A/B` は `A%2FB` となり、`/articles/` に続けると解決後も `/articles/A%2FB` です。
- クエリのキーと値には `queryPart(value)` を使います。`.` と `..` も値として使えます。空白は %20、+ は %2B、& は %26、= は %3D です。各要素を符号化してから ?、=、& でつなぎます。未指定を省き、空文字と0を保持するかは呼び出し側で決めます。

### 同一オリジンへの書き込み

`write(method, url, body, done): int` は明示的に選ぶ送信方法です。POST・PUT・DELETE を受け付けます。既存の request の呼び出しには XSRF ヘッダーを追加しません。

~~~nx
let body = Json.encodeEnvelope<CreateRequest>(draft);
this.ticket = this.http.write("POST", "/api/articles", body, this.loaded);
~~~

- 送信前に URL を解決します。別オリジン、ユーザー情報を含む URL、空や重複を含む不適切な XSRF-TOKEN、画面破棄後の呼び出しでは送信せず0を返します。完了処理も呼びません。初期化が必要なら、アプリケーションが先に GET で Cookie を取得します。
- ブラウザが管理する Cookie と、読める XSRF-TOKEN の値を設定した x-xsrf-token を使います。Accept は application/json です。空文字は本文なしで Content-Type も省きます。空のオブジェクトを送るときは文字列 `"{}"` を指定します。本文があれば Content-Type は application/json です。
- [構造体からの変換](../adr/compiler/0023-json-collections-and-db-updates.md)で本文を確定し、要求番号が正のときは request と同じ方法で完了・取消を処理します。通信失敗や取消から更新結果は確定できません。送信の自動再試行はありません。

`HttpClient.writeHeaders(method, url, body, name, value, second, other, done)` は write と同じ条件で、追加ヘッダーを最大2組指定できます。使わない組は名前と値を両方とも空文字にします。名前は英字で始まる英数字とハイフン、値は空白を含まない表示可能な ASCII 文字列です。大文字と小文字を区別せず同名の指定を拒否します。Accept、Content-Type、X-Xsrf-Token、Authorization、Cookie、Host、Origin、Referer、Connection、Content-Length、Transfer-Encoding、Sec- と Proxy- で始まる名前も拒否します。検査に失敗すると要求番号は0です。実際に送信できるヘッダーはブラウザの制限も受けます。

`HttpClient.randomUuid()` はブラウザの crypto.randomUUID が使えるときに UUID を返します。使えない場合は空文字です。

`@naxus/browser/session-storage` の SessionStorage は同じタブの sessionStorage に文字列を保存します。`write(key, value, lifetimeMs)` はミリ秒単位の正の有効期間を `i64` で受け取り、期限を表現できない場合や書き込み失敗時に false を返します。read(key) は期限を延ばさず、期限切れの記録を読み取り時に削除します。未登録・期限切れ・読み取り失敗は空文字です。remove(key) で明示的に削除できます。認証情報は格納しないでください。

外枠のない JSON オブジェクトは、必須の string フィールドだけを持つ構造体から送信できます。例えば Registration は username だけを持ちます。

~~~nx
let row = new Registration { username: this.username };
let body = Json.encodeFields<Registration>(row);
this.ticket = this.http.write("POST", "/api/auth/register", body, this.loaded);
~~~

部分更新用の Json.encodePatch では、同じ構造体の2つの値で内容と各項目の扱いを指定します。例の Fields は title と description が string、UpdateRequest の article 内は同名の省略可能な文字列です。

~~~nx
let values = new Fields { title: "次の題", description: "" };
let modes = new Fields { title: "value", description: "null" };
let body = Json.encodePatch<UpdateRequest>(values, modes);
~~~

value は文字列そのもの、null は JSON の null、omit は項目の省略です。未知の指定で戻り値が空文字になったときは送信しません。パスの1要素を組み立てるときは空文字、単独のドット、二連ドットと NUL を除外します。削除で204を期待する場合はステータスを確認し、本文を JSON として解析しません。

### 入れ子と整数を持つ応答

HTTP ステータスとメディア型を確認し、`Json.decodeStrict<T>(this.http.body(this.ticket))` を呼びます。直後の `Json.peekDecodeError()` が空文字なら、子構造体や配列を含めて成功しています。開発版では JSON の整数を元の表記から読み、`int` と `i32` は符号付き 32 ビット、`i64` は符号付き 64 ビットの範囲で検査します。行 API でも数値の原文を使います。

成功用とエラー用の構造体をステータスで選び、形式不明でもステータスを保持します。失敗・取消で前の表示を残す場合は、各要素とアプリケーション固有の制約を確認した後でまとめて表示状態を更新します。型の範囲は[JSON と構造体](../adr/compiler/0023-json-collections-and-db-updates.md)、サーバー側の復号は[HTTP サーバー](http.md)を参照してください。

### 文字列配列を持つ応答

`struct Labels { names: List<string>; }` を定義し、完了処理で次のように読みます。空配列は成功です。欠落、null、未知のキー、不正な要素がある場合は、変更前の表示を保てます。

~~~nx
loaded(): void {
  if (this.http.status(this.ticket) == 200) {
    if (this.http.contentType(this.ticket) == "application/json") {
      let result = Json.decode<Labels>(this.http.body(this.ticket));
      let error = Json.peekDecodeError();
      if (error == "") {
        this.message = this.http.decimal(result.names.length()) + " 件";
      } else {
        this.message = error;
      }
    }
  }
}
~~~

変換直後に成功だけを確認するには `Json.peekDecodeOk()` を使います。どちらの場合も、成功を確認してからフィールドを読みます。[構造体の対応範囲と所有権](../adr/compiler/0023-json-collections-and-db-updates.md)も参照してください。

[要求と画面の寿命](../adr/compiler/0087-browser-rendering.md#m27-記事アプリと-http-要求)
