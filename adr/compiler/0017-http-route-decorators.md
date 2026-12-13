# HTTP ルートデコレータ（Get / Controller）

Status: Accepted

repos:

- naxus-compiler#9c60cd0

[0016](0016-compile-time-decorators.md) の第一 consumer。ルート定義の**正**は stdlib のデコレータ定義 class が `describe()` で返す文字列定数。コンパイラはクラス名 `Get` / `Post` を登録せず、`method` / `path` / `prefix` / `compose` をルートに変換する。同名でも `describe()` がなければ効果はない。別の名前でも同じ定数なら同じルートになる。`Http.serve`、合成 `handle`、C ランタイムは維持する。

## stdlib（定義 class）

| ファイル | class | ctor（スキーマ） |
|----------|-------|------------------|
| [`stdlib/http/get.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/get.nx) | `Get` | `path: string` |
| [`stdlib/http/controller.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/controller.nx) | `Controller` | `prefix: string`（適用は 0〜1 引数。handler が 0 個を空プレフィックスとして解釈） |
| [`stdlib/http/post.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/post.nx) | `Post` | `path: string` |
| [`stdlib/http/http-compose.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/http-compose.nx) | `HttpCompose` | 引数なし |

利用側は `import { Get } from '.../get.nx'` のうえ、メソッドに **`@Get("/path")`** / **`@Post("/path")`**。任意で class に **`@Controller("prefix")`**。複数 controller を 1 台の `Http.serve` に載せるときは gateway class に **`@HttpCompose()`** し、ctor で各 controller を DI 注入する。

## handler の効果

- class ごとに HTTP メソッド + パスを収集（メソッド名は `describe()` の `method`。`GET` は `Get` の定数であり、コンパイラの固定名ではない）
- 手書き **`handle(req: HttpRequest)`** と **同一 class 上の `@Get`** は**排他**
- ルートが 1 本以上あれば、コンパイラが **`handle(req)` を合成**（AST → 既存 codegen / `FnEmit`）。中身は `naxus_string_eq` による分岐（従来の `HttpMatch` 相当）
- 不一致時は **404 + `"Not Found"`**（コンパイラ固定）
- `@Get` 付きメソッド: 仮引数なし、`req: HttpRequest` 1 個、またはパス末尾 **`/:name` と同名の `int` / `string` 1 個**（いずれか）。戻りは **`HttpResponse`**（[0014](0014-http-request-response-handler.md)）。`:name` は `naxus_http_route_param_int` / `_string`；一致は `int` 用 `_match_int`（数値のみ）と `string` 用 `_match`。
- `@Post` 付きメソッド: **`req: HttpRequest` 1 個**・戻り `HttpResponse`。
- **`@HttpCompose`**: 自身に HTTP デコレータを付けず、ctor 注入された各 controller のルート表を**先勝ち順にマージ**し、合成 `handle` から **`this.<field>.<method>(…)`** で委譲する。
- `Http.serve` の第 2 引数 class は、手書き `handle` **または** 非空ルート表のどちらか必須

`naxus_string_eq` / `naxus_http_route_param_*` はルート合成利用時に [0014](0014-http-request-response-handler.md) と同様に `extern` 注入。

## 例

- [`examples/http/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/http) — `HealthController` + `@Controller("/api")` の `UserController` + `@HttpCompose()` の `HttpGateway`（`UserService` に JSON 業務）
- `mise run aot-http` — 上記に加え `GET /api/echo-q`、`GET /api/tags/:name`（string パラメータ）、`GET /api/users/42` の `contentType: application/json`

## 手書きルータ

[`HttpMatch`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/http-match.nx) / [`HttpResponses`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/http-responses.nx) と **`AppRouter.handle` による if 分岐**は引き続き有効（デコレータ非使用の選択肢）。[0015](0015-http-surface-map-builtin.md) の表層方針は維持。

## 後続

- パスパラメータの複数セグメント、ミドルセグメントの `:param`
- HTTP handler の **別 crate 化**（[0016](0016-compile-time-decorators.md) の registry 分離）