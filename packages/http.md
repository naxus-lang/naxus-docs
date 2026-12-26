# HTTP サーバー

同期の Http.serve と非同期サーバーは生成経路が異なります。非同期サーバーは既定で 4 ワーカーです。接続ごとに同じワーカーで再開し、同一接続の要求は順番に処理します。要求スコープと [DB 接続](postgres.md)の返却を確認します。

[ADR 0076](../adr/compiler/0076-web-application.md)

## Native アプリケーションの名前付きパス

HttpServer のコントローラーでは @Get・@Post に加え、@Head・@Put・@Delete を使えます。HEAD は経路を明示し、通常応答と同じ長さを返して本文を省きます。HttpRequest を受け取るメソッドでは本文・ヘッダーと同じ要求から Http.param で値を取得します。

~~~nx
@Delete("/users/:name/items/:id")
remove(req: HttpRequest) {
  let id = Http.param("id");
  return new HttpResponse { status: 204.0, body: "", contentType: "" };
}
~~~

既定ルーターは固定経路を先に調べます。パスを / で区切ってから変数を1回だけパーセント復号します。+ はそのままです。%2F は変数内のスラッシュ、%252F は文字列 %2F です。空要素、単独のドット、二連ドット、不正な符号化、NUL、変数名の重複がある経路は一致しません。未定義の名前には空文字を返します。従来の string・int 引数の処理は維持します。

204の応答は本文・Content-Type・Content-Length を送りません。Set-Cookie は独立した行で送れます。

## Native アプリケーションのクエリ

Http.queryValues(req.query) で要求内だけ有効な QueryValues を取得します。生の & と最初の = で分割し、キー・値ごとに + を空白にしてパーセント復号を1回行います。名前が同じでも出現順に保持します。既存の Http.parseQuery の挙動は変えません。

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
| integer | 符号付き64ビットで正確に表せる整数 |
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

[要求の構造体](../adr/compiler/0023-json-collections-and-db-updates.md)に合えば path は空文字です。成功を確認してから input を参照します。上の例では article.tagList の省略・null を空の文字列リストに変換します。既定値が不要なら第2引数は空文字です。構文不備は $json、既知キーの重複は $duplicate、型違い・必須値欠落は最初の該当パスです。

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

## 空の200応答

Http.empty() は200と Content-Length が0の応答を返し、Content-Type は送りません。Http.ok("") は従来どおり text/plain の空文字列を返します。204では Content-Length も送りません。いずれも指定した Cookie を送信できます。

## 要求と応答の Cookie

Http.cookie(name) は現在の要求の Cookie から同名の値を取り出します。未指定、空値、同名の重複は空文字です。Cookie、X-Xsrf-Token、Content-Type の各ヘッダー行が複数あるときは、上書き前に400を返します。

Http.setCookie(name, value, httpOnly) は現在の応答に Set-Cookie を1行追加します。複数回呼んでも別々に送られます。名前・値はそれぞれ1〜2048バイトで、英数字、ハイフン、下線、ピリオド、チルダを使用できます。無効な値や出力バッファの上限超過では500になり、作成途中の Cookie は送信しません。

従来の boolean 引数では Path=/、SameSite=Lax のセッション Cookie になります。属性を指定するときは @naxus/http/cookie-options の CookieOptions を使います。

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
