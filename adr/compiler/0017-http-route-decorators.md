# HTTP ルートデコレータ（Get / Controller）

Status: Accepted

repos:

- naxus-compiler#e716134

[0016](0016-compile-time-decorators.md) の第一 consumer。ルート定義の**正**は stdlib のデコレータ定義 class、**効果**はコンパイラ同梱の HTTP handler。

## stdlib（定義 class）

| ファイル | class | ctor（スキーマ） |
|----------|-------|------------------|
| [`stdlib/http/get.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/get.nx) | `Get` | `path: string` |
| [`stdlib/http/controller.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/controller.nx) | `Controller` | `prefix: string`（適用は 0〜1 引数。handler が 0 個を空プレフィックスとして解釈） |

利用側は `import { Get } from '.../get.nx'` のうえ、メソッドに **`@Get("/path")`**。任意で class に **`@Controller("prefix")`**。

## handler の効果

- class ごとに HTTP メソッド + パスを収集（`GET` 固定は `Get` handler の規約）
- 手書き **`handle(req: HttpRequest)`** と **同一 class 上の `@Get`** は**排他**
- ルートが 1 本以上あれば、コンパイラが **`handle(req)` を合成**（AST → 既存 codegen / `FnEmit`）。中身は `naxus_string_eq` による分岐（従来の `HttpMatch` 相当）
- 不一致時は **404 + `"Not Found"`**（コンパイラ固定）
- `@Get` 付きメソッド: 仮引数なし・戻り **`HttpResponse`**（[0014](0014-http-request-response-handler.md)）
- `Http.serve` の第 2 引数 class は、手書き `handle` **または** 非空ルート表のどちらか必須

`naxus_string_eq` はルート合成利用時に [0014](0014-http-request-response-handler.md) と同様に `extern` 注入。

## 例

- [`examples/http/http-controller.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/examples/http/http-controller.nx) + [`main.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/examples/http/main.nx)
- `mise run aot-http` — `GET /` → `hello`、`GET /health` → `ok`、その他 404

## 手書きルータ

[`HttpMatch`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/http-match.nx) / [`HttpResponses`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/http/http-responses.nx) と **`AppRouter.handle` による if 分岐**は引き続き有効（デコレータ非使用の選択肢）。[0015](0015-http-surface-map-builtin.md) の表層方針は維持。

## 後続

- `@Post`、パスパラメータ、複数 Controller の 1 ルータへのマージ
- HTTP handler の **別 crate 化**（[0016](0016-compile-time-decorators.md) の registry 分離）