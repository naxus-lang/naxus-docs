# HTTP ルートデコレータ（Get / Controller）

Status: Accepted

repos:

- naxus-compiler#86763ed

[0016](0016-compile-time-decorators.md) の `describe()` でルート候補を宣言する。実行時に候補を採用する条件と、すべての候補が外れたときの応答は、アプリ共有の DI class に記述する。これにより独自の URL 規則や応答をライブラリから提供できる。

## リクエストが届くまで

1. コンパイラはデコレータの `method` と `path`、Controller の prefix から候補を収集する。`path` はデコレータのコンストラクタ引数名を指す。`binding: "request"` は HttpRequest 1 個を要求し、`"auto"` はハンドラの宣言に合わせる。HTTP メソッド名から引数を推測しない。
2. デコレータの `router` がルーターの型名を指定する。Controller の `@UseRouter(T)`、さらに合成先の `@UseRouter(T)` がこの指定を上書きする。`UseRouter` 自体も `routerArg` で ClassRef 引数を示すデコレータである。
3. 合成した `handle` ごとに 1 種類のルーターを使う。異なるルーターを持つ Controller をまとめるときは合成先に共通のルーターを指定する。コンパイラは委譲先を確定してから DI の依存を追加し、メソッドの型を検査する。
4. リクエストごとに候補を宣言順に調べ、最初に `matches` が非ゼロを返したハンドラを呼ぶ。全件がゼロなら `fallback` を呼ぶ。[Interceptor](0036-interceptor-scopes.md) の App 層は未一致時にも適用し、Controller 層とメソッド層は選ばれたルートにだけ適用する。

```nx
@UseRouter(ReportRouter)
class ReportController {
  @Get("/list")
  list() {
    return new HttpResponse { status: 200.0, body: "reports", contentType: "" };
  }
}
```

`matches(req: HttpRequest, method: string, path: string, parameter: string): double` の最後の引数は `""`、`"int"`、`"string"` のいずれか。標準の `stdlib/http/http-router.nx` は HTTP メソッドとパスを比較し、パラメータがあればランタイムの照合関数を呼ぶ。`fallback(req: HttpRequest): HttpResponse` の標準応答は 404。`examples/routing` は `/export` を `/list` の別名として受け付け、未一致なら 410 を返す。

旧形式の `RouteRole` で `router` を省略した場合は標準の HttpRouter を使う。標準ルーターが import されていない旧コード向けに、ビルド時に同梱した同じ .nx ソースを読み込む。`binding` 省略時は auto となる。従来の独自 POST デコレータでリクエスト引数を必須にするには `binding: "request"` を明記する。

## stdlib（定義 class）

| ファイル | class | ctor（スキーマ） |
|----------|-------|------------------|
| [`compiler/packages/@naxus/http/get.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/get.nx) | `Get` | `path: string` |
| [`compiler/packages/@naxus/http/controller.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/controller.nx) | `Controller` | `prefix: string`（適用は 0〜1 引数。handler が 0 個を空プレフィックスとして解釈） |
| [`compiler/packages/@naxus/http/post.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/post.nx) | `Post` | `path: string` |
| [`compiler/packages/@naxus/http/http-compose.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/http-compose.nx) | `HttpCompose` | 引数なし |

利用側は `import { Get } from '.../get.nx'` のうえ、メソッドに **`@Get("/path")`** / **`@Post("/path")`**。任意で class に **`@Controller("prefix")`**。複数 controller を 1 台の `Http.serve` に載せるときは gateway class に **`@HttpCompose()`** し、ctor で各 controller を DI 注入する。

## handler の効果

- class ごとに HTTP メソッド + パスを収集（メソッド名は `describe()` の `method`。`GET` は `Get` の定数であり、コンパイラの固定名ではない）
- 手書き **`handle(req: HttpRequest)`** と **同一 class 上の `@Get`** は**排他**
- ルートが 1 本以上あれば、コンパイラが **`handle(req)` を合成**（AST → 既存 codegen / `FnEmit`）。候補ごとにルーターの `matches` を呼ぶ
- `@Get` 付きメソッド: 仮引数なし、`req: HttpRequest` 1 個、またはパス末尾 **`/:name` と同名の `int` / `string` 1 個**（いずれか）。戻りは **`HttpResponse`**（[0014](0014-http-request-response-handler.md)）。`:name` は `naxus_http_route_param_int` / `_string`；一致は `int` 用 `_match_int`（数値のみ）と `string` 用 `_match`。
- `@Post` 付きメソッド: **`req: HttpRequest` 1 個**・戻り `HttpResponse`。
- **`@HttpCompose`**: 自身に HTTP デコレータを付けず、ctor 注入された各 controller のルート表を**先勝ち順にマージ**し、合成 `handle` から **`this.<field>.<method>(…)`** で委譲する。
- `Http.serve` の第 2 引数 class は、手書き `handle` **または** 非空ルート表のどちらか必須

`naxus_string_eq` / `naxus_http_route_param_*` はルート合成利用時に [0014](0014-http-request-response-handler.md) と同様に `extern` 注入。

## 例

- [`examples/http/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/http) — `HealthController` + `@Controller("/api")` の `UserController` + `@HttpCompose()` の `HttpGateway`（`UserService` に JSON 業務）
- `mise run aot-http` — 上記に加え `GET /api/echo-q`、`GET /api/tags/:name`（string パラメータ）、`GET /api/users/42` の `contentType: application/json`

## 手書きルータ

[`HttpMatch`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/http-match.nx) / [`HttpResponses`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/http/http-responses.nx) と **`AppRouter.handle` による if 分岐**は引き続き有効（デコレータ非使用の選択肢）。[0015](0015-http-surface-map-builtin.md) の表層方針は維持。

## 後続

- パスパラメータの複数セグメント、ミドルセグメントの `:param`
- HTTP handler の **別 crate 化**（[0016](0016-compile-time-decorators.md) の registry 分離）