# HTTP サーバー

同期の `Http.serve` と非同期の `HttpServer` は別々に待ち受けます。自己ホスト開発版では、どちらも `@naxus/http` でハンドラーの応答を組み立てます。非同期サーバーは既定で 4 ワーカーです。接続ごとに同じワーカーで再開し、同一接続の要求は順番に処理します。要求スコープと [DB 接続](postgres.md)の返却を確認します。

[ADR 0076](../adr/compiler/0076-web-application.md)

## M32 の API アプリの起動

開発用 SDK では [M32.1.1 の起動設計](../adr/compiler/0087-browser-rendering.md#m32-のアプリ種別と起動処理)に従い、`@ApiApplication()` を付けた `App` に `HttpServer` を注入します。`@naxus/http` の `@Controller` を付けたクラスを同じパッケージから集めます。入口から個々のクラスを import する必要はありません。別のパッケージ、テスト用の `.test.nx` と `.spec.nx`、生成先の `out` は検索の対象外です。

同じ HTTP メソッドと最終パスを重複して登録すると、コンパイラは両方の宣言箇所を示します。同じパスで GET と POST を分けることはできます。

`App.run()` の中でログ出力、設定の読み込み、初期化、条件分岐、早期リターンを通常のメソッドと同じように記述できます。次の例では、アプリ側の `ConfigService` が設定を検査します。import は省略しています。

```nx
@ApiApplication()
class App {
  constructor(
    private server: HttpServer,
    private options: HttpOptions,
    private config: ConfigService
  ) {}

  run() {
    if (this.config.validate() == false) {
      return 1.0;
    }
    console.log("Starting server");
    this.options.bind("127.0.0.1");
    return this.server.listen(8081);
  }
}
```

検査に失敗すると、待受を開始せずに `1.0` を返します。成功すると、通常の DI で受け取った `HttpOptions` に待受先を設定し、`listen()` の結果を返します。

この起動経路では、別のメソッドからの待受や実行時に決めたポートも使えます。`HttpsOptions` や `PgPoolSettings` を使う構成には、引き続き個別の設定検査があります。

## 開発版の HTTPS

自己ホスト開発版の [Web の例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/web)で、`http-config.nx` に次の設定を書きます。`@ApiApplication` の `App.run()` は `this.config.configure();` の後で `return this.server.listen(19084);` を実行します。

~~~nx
import { HttpOptions, HttpsOptions } from '@naxus/http';

class HttpConfig {
  constructor(private http: HttpOptions, private https: HttpsOptions) {}

  configure(): void {
    this.http.limits(4, 4096, 512, 30000);
    this.https.tls("cert-chain.pem", "private-key.pem");
  }
}
~~~

`limits` の直後に `tls` を一度だけ呼びます。引数は順に PEM 形式の証明書チェーンと秘密鍵を指す空でない文字列リテラルです。相対パスはサーバーを起動したディレクトリから解決します。読み込みに失敗した場合や鍵が証明書と一致しない場合、サーバーは待ち受けを開始せずに終了します。

既定のアドレスは `127.0.0.1` です。HTTPS、[SSE と WSS](websocket.md) は同じポートを使用します。`tls` を省くと平文で待ち受けます。[待ち受けと TLS の仕様](../adr/compiler/0076-web-application.md#待ち受けと-tls)も参照してください。

## 通常メソッドの呼び出し

開発版では、同期 HTTP と非同期 HTTP のハンドラーからコンストラクターで注入したクラスの通常メソッドを呼べます。例えば、次のクラスを別ファイルから import し、コントローラーで `constructor(private labels: Labels) {}` と宣言すると、`return Http.ok(this.labels.format(req.body));` のように呼べます。

~~~nx
class Labels {
  format(value: string): string {
    return "label=" + value;
  }
}
~~~

通常メソッドの経路を使うのは、状態を持たず、デコレーターのないクラスです。引数と明示した戻り値には `string`、`int`、`double`、`boolean` が使えます。戻り値には `void` も使えます。依存先もこの条件を満たす必要があります。要求スコープや HTTP 固有の型を扱う処理には既存の経路を使います。戻り値が文字列でも、内部で `Http.cookie` を呼ぶクラスやそれに依存するクラスは要求を参照できる経路に残ります。

ハンドラー内で、文字列を受け取って `CSize` を返す `strlen` などの C 関数も利用できます。ハンドルや借用した C ポインタを扱う処理は通常メソッド内で完結させ、必要な値をコピーして返してください。[コンパイラの処理](../compiler/self-hosting.md#http-から通常メソッドを呼ぶ)も参照してください。

## 要求中の入出力と資源の保管

開発版の `@naxus/http/request-io` は Native の HTTP サーバー内で使う低水準の宣言です。通常メソッド内から同じワーカーの別の要求へ処理を譲れます。

- `nx_web_now()` は単調時計のミリ秒です。`nx_web_wait_io(fd, direction, until)` は読み込み 1、書き込み 2、いずれか 3 の準備を絶対期限まで待ちます。再開時は入出力を再試行します。期限切れ、取り消し、不正な指定では負の値を返します。`nx_web_wait_cleanup` は取り消し後も相手への通知を試みるために使います。最初の後処理待ちから要求ごとに最長 100 ミリ秒です。
- `nx_web_acquire(slot, limit, pending, until)` は同時使用数を制限します。サーバー単位で 0〜4 の各番号を独立に使えます。接続プールは 0〜3、一時データは 4 を使います。最初の設定で上限と待機数が決まり、上限に達した後は先着順です。異なる設定、満員、期限切れ、取り消しでは NULL を返します。待機中の通信と資源の生成・解放ではロックを保持しません。許可を得たメソッドが終了すると枠が戻ります。
- [型を固定した外部資源の保管](../adr/compiler/0067-c-abi.md#型を固定した外部資源の保管)を使うと、枠を戻す前に資源を保管できます。取得関数・解放関数とキーが一致する場合だけ再利用します。一つの枠で同時に取り出せる資源は一つです。全ワーカーの終了後にサーバーが残った資源を解放します。[PostgreSQL の標準パッケージ](postgres.md#要求間で接続を再利用する)は番号 0 を使います。

`nx_web_array_init` は同時数1の許可を保持している間に、最大16 MiB の固定長領域を初回だけ確保し、以降は同じ大きさかを検査します。`nx_web_array_number` は指定したバイト位置の i64 を読み、`nx_web_array_write` は i64 と直後のバイト列を書きます。`nx_web_array_read` は指定範囲をコピーします。ポインターを渡す際は実際に確保したバッファー長の範囲に収めます。検査・更新は同じ許可の下で完了し、通信前に解放します。期限やキーの意味はアプリケーションが管理し、終了時にサーバーが領域を消去・解放します。

## 認証先への HTTPS 送信

自己ホスト開発版の Native サーバーで、要求の処理中に `@naxus/http-client` を使います。認証先のホスト、ポート、パスは API 側の固定設定から選びます。ブラウザの Host、ヘッダー、復帰先 URL や応答の Location を設定に使わないでください。認証情報を送信できる操作は `SignInHttps.postForm` です。

~~~nx
import { SignInHttps, FormField } from '@naxus/http-client';

class Provider {
  exchange(code: string): string {
    let token = new SignInHttps { host: "issuer.example", port: 443, path: "/token" };
    let form = new List<FormField> {};
    form.add(new FormField { name: "code", value: code });
    form.add(new FormField { name: "grant_type", value: "authorization_code" });
    let reply = token.postForm(form);
    if (reply.error != "") { return ""; }
    return reply.body;
  }

  keys(): string {
    let keys = new SignInHttps { host: "issuer.example", port: 443, path: "/keys" };
    let reply = keys.getJson();
    if (reply.error != "") { return ""; }
    return reply.body;
  }
}
~~~

この例の返り値は API 内部で型を確認するための JSON です。ログやブラウザには渡しません。トークン交換に必要な全項目、鍵の選択や本人確認は呼び出し側で扱います。1要求ごとに独立した接続を使います。自動再送と転送追跡は行いません。特に POST の切断時は、対向が処理を確定したか分かりません。

| 項目 | 制約 |
|---|---|
| 宛先 | DNS 名または IPv4、ポート 1〜65535、単一の `/` で始まる ASCII のパスとクエリ（計 8192 バイトまで）。スキーム、資格情報、フラグメントを渡しません。 |
| TLS | 既存の非同期接続と OpenSSL を使い、証明書チェーンと接続名を検証します。認証先への平文接続や検証の無効化はできません。 |
| POST | `application/x-www-form-urlencoded`。UTF-8 のバイトごとに符号化し、空白は `+`、値に含まれる `+` は `%2B` にします。1〜64項目、名前は1〜256バイト、符号化後の本文は16 KiBまでです。 |
| 応答 | HTTP/1.1、200、`application/json` のオブジェクトまたは配列。ヘッダーは32 KiBまで、本文は256 KiBまでです。単一の Content-Length または拡張・トレーラーのない chunked を受け取ります。圧縮や切断だけによる終端は扱いません。 |
| 期限と取消 | 名前解決から応答まで合計5秒です。要求側の期限や切断でも中止し、接続とバッファを解放します。開始済みの名前解決は完了後に結果を破棄します。 |

`JsonReply` の成功時は `status == 200`、`error == ""` で、`body` に検査済みの UTF-8 文字列が入ります。失敗時の本文は空です。非200の `status` やメディア型の `type`、入力の `invalid`、上限の `size`、期限の `timeout`、取消の `cancelled`、通信の `io`、形式の `protocol` を区別します。応答コードを採用できない場合は `status == 0` です。

公開データの取得には `PublicJson` の `https(host, port, path)`、ローカル検証には `loopback(port, path)` を使います。後者の宛先は平文の `127.0.0.1` に固定しています。どちらも匿名 GET のみで、本文は4 MiBまでです。`valid(host, port)` は接続せずに書式を確認します。宛先と公開パスの許可は呼び出し側で確認します。

同じパッケージの `JsonDocument` は読み取り用の `NativeHandle<IoFile>` を所有します。メモリーの UTF-8 データを `nx_io_decode` で開き、`read()` でオブジェクトまたは配列の JSON であることを検査します。復号失敗・NUL・構文不正では空文字列を返します。

### 認可先への HTTPS 遷移

Native サーバーでは `@naxus/http-client` の `SignInHttps.redirect(fields)` が、設定済みのホスト・ポート・パスにフォームの名前と値をエンコードして `Location` を設定します。呼出し元は成功時に 302 を返します。クエリ付きのパスは指定できません。ポート 443 は省略し、最大64項目、名前は空でない256バイト以内、値は2,048バイト以内、URL 全体で2,048バイト以内です。不正な宛先・重複設定・有効な要求がない場合は false を返します。宛先はサーバー設定に固定し、受信ヘッダー・クエリ・応答・トークンから組み立てません。通常の `Http.redirect` は従来どおり同一オリジンへのパスに限定されます。

## 経路の優先順位と未一致

自己ホスト開発版の `Http.serve` と `HttpServer` は、どちらも `@naxus/http` の規則で候補を調べます。

1. 同期の `@HttpCompose` はコンストラクター引数の順に、非同期の `@ApiApplication` は直接 import したコントローラーを末尾から調べます。既定ルーターでは HTTP メソッドと固定パスだけを照合します。固定経路の照合中にパス変数やクエリを解析しません。
2. 同じ巡回で `@UseRouter` のコントローラーに到達したら、独自の `matches` に宣言順で候補を渡します。どれにも一致しなければその場で `fallback` の応答を返します。そのため、後で調べるコントローラーの固定経路には到達しません。
3. まだ応答が決まっていない場合、既定ルーターが変数を含む経路を調べます。最後まで一致しなければ本文が空の404です。

`HttpRouter` と `UseRouter` は `@naxus/http` から import できます。独自ルーターは標準の `HttpRouter.matches` に固定経路や単一の `int`・`string` 引数の照合を委ねられます。

## Native アプリケーションの名前付きパス

HttpServer のコントローラーでは @Get・@Post に加え、@Head・@Put・@Delete を使えます。HEAD は経路を明示し、通常応答と同じ長さを返して本文を省きます。HttpRequest を受け取るメソッドでは本文・ヘッダーと同じ要求から Http.param で値を取得します。

~~~nx
@Delete("/users/:name/items/:id")
remove(req: HttpRequest) {
  let id = Http.param("id");
  return new HttpResponse { status: 204.0, body: "", contentType: "" };
}
~~~

既定ルーターは固定経路を先に調べます。パスを / で区切ってから変数を1回だけパーセント復号します。+ はそのままです。%2F は変数内のスラッシュ、%252F は文字列 %2F です。空要素、単独のドット、二連ドット、不正な符号化、NUL、変数名の重複がある経路は一致しません。未定義の名前には空文字を返します。単一引数を受け取る従来の経路はこの復号を行いません。例えば `/tags/a%2Fb` の `string` 引数は `a%2Fb` のままです。最後の `/:名前` に空でない1区間が対応し、同期側では経路の照合前にクエリを含む要求先が511バイトを超えると400を返します。経路に渡す文字列は先頭511バイトまで、`int` は非負でその型の範囲に収まる十進数に一致します。`+42` は整数の42として一致します。開発版では `2147483647` は一致し、`2147483648` はこの候補を通過しません。

`HttpServer` は204で本文・Content-Type・Content-Length を、304で本文・Content-Length を省きます。204でも Set-Cookie は独立した行で送れます。同期の `Http.serve` は HEAD・204・304 に従来の送信処理を使います。例えば本文と種類が空の204でも Content-Type は text/plain、Content-Length は0です。

## Native アプリケーションのクエリ

Http.queryValues(req.query) で要求内だけ有効な QueryValues を取得します。生の & と最初の = で分割し、キー・値ごとに + を空白にしてパーセント復号を1回行います。名前が同じでも出現順に保持します。空の区切りは読み飛ばします。

`Http.parseQuery(req.query)` は従来どおり、符号化したままのキーと値を Map に入れ、同じキーの最後の値を残します。入力は先頭1023バイトまでで、キーは255バイト、値は511バイトまでです。例えば `key=a+b&key=c%2Bd` は `parseQuery` の `get("key")` で `c%2Bd`、`queryValues` では順に `a b` と `c+d` になります。

~~~nx
let q = Http.queryValues(req.query);
if (q.valid() == false) { return Http.badRequest("invalid query"); }
if (1 < q.count("term")) { return Http.badRequest("duplicate term"); }
return Http.ok(q.first("term"));
~~~

- valid() はパーセント表記と UTF-8 の成否です。失敗すると前半の項目も取り出せません。最初に成否を確認します。
- count(key) は出現数です。first(key) と at(key, index) は先頭または0始まりの指定位置を読みます。該当なしは空文字なので、未指定と空値の区別には出現数を使います。hasNul(key) は先頭値に NUL があるかを調べます。
- integerStatus(key) と integer(key) は先頭値を読みます。前後の空白を除き、空値は0です。符号付き十進数、小数、指数表記、符号なしの 0x・0o・0b 表記を読みます。integer の状態でのみ整数値を使います。既定値、重複、最小・最大値はアプリケーションで検証します。

| integerStatus の結果 | 意味 |
|---|---|
| integer | `int`（開発版では符号付き32ビット）で正確に表せる整数 |
| invalid | 数値として不正な表記 |
| subunit、fraction、negativeFraction | 0より大きく1未満の小数、1以上の非整数、負の非整数 |
| overflow、underflow | 整数の上限超過、下限未満 |
| infinite | 正の Infinity または十進整数部が309桁を超える正値。負の同条件は最小値・整数の両検査を失敗させるため negativeFraction に分類します。 |

JSON 本文の数値には[別の文法と厳密な整数変換](../adr/compiler/0023-json-collections-and-db-updates.md)を使います。

## Native アプリケーションの JSON 要求

HttpServer.listen の処理で、Http.byteLength(req.body) はバイト数を返します。Http.isJson(req) は Content-Type が application/json で、パラメーターがないか UTF-8 の charset だけの場合に真を返します。ヘッダーのキーは小文字です。

本文の個々の項目を使わないとき、Json.isObjectOrArray(req.body) で JSON の構文と最上位の種類をまとめて検査できます。オブジェクトか配列なら真、空文字、破損した JSON、null、その他のスカラーなら偽です。本文の省略を許す場合は、空文字を先に判定します。Content-Type とサイズは呼び出し側で確認します。

~~~nx
let input = Json.decodeInput<CreateRequest>(req.body, "article.tagList");
let path = Json.peekDecodeError();
~~~

[要求の構造体](../adr/compiler/0023-json-collections-and-db-updates.md)に合えば path は空文字です。成功を確認してから input を参照します。上の例では article.tagList を省略した場合だけ、空の文字列リストに変換します。明示的な null は型違いになり、path に article.tagList が入ります。既定値が不要なら第2引数は空文字です。構文不備は $json、既知キーの重複は $duplicate、型違い・必須値欠落は最初の該当パスです。

部分更新では、子構造体の全項目を省略可能な文字列として宣言し、Json.decodePatch を使います。成否を確認してから Json.inputState に子構造体と項目名のリテラルを渡します。省略なら omit、明示的な null なら null、空文字を含む文字列なら value が返ります。

~~~nx
let update = Json.decodePatch<UpdateRequest>(req.body);
if (Json.peekDecodeOk() == false) { return Http.badRequest("invalid"); }
let state = Json.inputState(update.article, "description");
~~~

平坦な要求では、次のように必須の string だけを持つ型を指定します。[JS からの送信例](browser.md)と[エラーの区別](../adr/compiler/0023-json-collections-and-db-updates.md)も参照してください。

~~~nx
let row = Json.decodeInput<Registration>(req.body, "");
if (Json.peekDecodeOk() == false) { return Http.badRequest(Json.peekDecodeError()); }
return Http.ok(row.username);
~~~

## 開発版の共通応答

ハンドラーが返す `HttpResponse` のフィールドは `status`、`body`、`contentType` です。通常の応答で `contentType` が空の場合は `text/plain` を使います。Content-Length は本文の UTF-8 バイト数です。例えば `Http.ok("日本語")` は200で9バイトです。

| 戻り値または状況 | ステータス | Content-Type | 本文 |
|---|---|---|---|
| `Http.ok(text)` | 200 | text/plain | 指定した文字列 |
| `Http.badRequest(text)` | 400 | text/plain | 指定した文字列 |
| `Http.json(value)` | 200 | application/json | JSON に変換した値 |
| `Http.empty()` | 200 | なし | 空 |
| 既定の経路に一致しない | 404 | text/plain | 空 |
| ハンドラーの未処理の失敗 | 500 | text/plain | 空 |

独自ルーターの `fallback` やインターセプターが応答を返した場合は、その内容を使います。標準の `HttpRouter.fallback` を明示的に呼ぶと本文は `Not Found` です。既定の経路に一致しない場合はこのメソッドを呼びません。[経路の優先順位と未一致](#経路の優先順位と未一致)も参照してください。

[応答の決定と送信の境界](../adr/compiler/0076-web-application.md#開発版の応答の決定と送信)

## 空の200応答

Http.empty() は200と Content-Length が0の応答を返し、Content-Type は送りません。Http.ok("") は従来どおり text/plain の空文字列を返します。`HttpServer` の204では Content-Length も送りません。いずれも指定した Cookie を送信できます。

## 要求と応答の Cookie

Http.cookie(name) は現在の要求の Cookie から同名の値を取り出します。未指定、空値、同名の重複は空文字です。同じ行の `id=x; id=y` のような重複と、複数行の扱いは区別します。

`HttpServer` は Origin、Cookie、X-Xsrf-Token、Content-Type、Sec-WebSocket- で始まる各項目の同名行が複数あれば、ハンドラーを呼ぶ前に400を返します。受理した同名の一般ヘッダーは受信順にカンマと空白で結合します。`Http.serve` は最後の値を残します。例えば X-Tag が順に a と b なら、`req.headers.get("x-tag")` は非同期で `a, b`、同期で `b` です。単一の値を要求するアプリケーションでは、結合後の値全体を検査してください。例えば数値だけの項目に `1, 2` は使えません。

Http.setCookie(name, value, httpOnly) は現在の応答に Set-Cookie を1行追加します。複数回呼んでも別々に送られます。名前・値はそれぞれ1〜2048バイトで、英数字、ハイフン、下線、ピリオド、チルダを使用できます。無効な値や出力バッファの上限超過では500になり、作成途中の Cookie は送信しません。

従来の boolean 引数では Path=/、SameSite=Lax のセッション Cookie になります。属性を指定するときは `@naxus/http` から `CookieOptions` を import します。

~~~nx
let options = new CookieOptions {
  path: "/api", domain: "example.invalid", maxAge: 900, httpOnly: true, secure: true
};
Http.setCookie("session", value, options);
~~~

発行と更新には同じ設定を使い、削除するときは Http.clearCookie("session", options) を呼びます。削除指示は同じ名前、Path、Domain を持つ空の値で、Max-Age=0 と過去の Expires を含みます。通常の発行では空の値を拒否します。

| 項目 | 条件 |
|---|---|
| path | / で始まり、// では始まらないパスです。英数字と - . _ ~ / のみ、最大2048バイトです。 |
| domain | 空なら Domain を省略します。指定時は ASCII の英数字とハイフンによる1〜63バイトのラベルをピリオドで区切り、全体で253バイトまでです。先頭と末尾のハイフンや空のラベルを拒否します。 |
| maxAge | 秒単位の int です。0はセッション Cookie で、1〜2147483647なら Max-Age を付けます。 |
| httpOnly・secure | true にした属性を付けます。サーバーが直接 TLS を終端するときは常に Secure が付きます。SameSite は Lax です。 |

Cookie の発行に加えて、アプリが利用者と要求の正当性を検証する必要があります。

## Native のリダイレクト

Http.redirect("/done") は空本文の302と Location を返します。クエリを1項目だけ付けるときは Http.redirect("/done", "message", value) を使います。復号済みの値の UTF-8 バイトをパーセント符号化します。キーは Cookie 名と同じ文字集合です。パスとキーはアプリが選びます。

遷移先は同一オリジンのパスに限ります。パスの条件は上記の path と同じです。1引数形式では、パスの後ろに ? で始まるクエリを指定できます。パスに使える文字に加え、?、=、&、+、% と16進数2桁の組を受け付けます。完成した遷移先は最大2048バイトです。

要求ごとに Set-Cookie と Location の各行をコピーして、改行込みで合計8192バイトまで保持します。Location の重複や組み立ての失敗では500になり、作成済みの追加行をすべて破棄します。送信開始後の切断時には Cookie の適用状態を再照会してください。任意のヘッダー行を追加する API は提供しません。
