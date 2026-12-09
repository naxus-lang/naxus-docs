# Http.serve — Request / Response ハンドラ

Status: Accepted

repos:

- naxus-compiler#a345ab4

[0008](0008-http-serve-mvp.md) の `handle()` 無引数 + `string` 戻りを **廃止**し、受信モデルを言語に出す。

## API

- **`Http.serve(port, this.<controller>)`** — 変更なし（組み込み）。
- Controller: **`handle(req: HttpRequest) -> HttpResponse`**
  - `HttpRequest`: `method: string`, `path: string`（ランタイムがリクエスト行から詰める）
  - `HttpResponse`: `status: double`, `body: string`
- 1 ファイル 1 struct のため型は `http-request.nx` / `http-response.nx` などに分割して import。

## ランタイム

[`runtime/naxus_http.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_http.c) がリクエスト行をパース → `handle(inst, &req)` → 返却 `HttpResponse` の `status` / `body` で HTTP 応答。`HttpResponse` の戻りはシングルスレッド用 **スクラッチ**にコピー（codegen）。

## 付随

- `string` の **`==` / `!=`**（`naxus_string_eq`）をルーティング用に許可。
- `naxus_string_eq` は使用時に resolve が合成 `extern` を注入。

## 例

[`examples/http/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/http) + `mise run aot-http`（`GET /` → `hello`、`GET /nope` → `Not Found`）。

## 後続

POST / body、ヘッダ、Router、クライアント `Http.fetch`。表層／床の分離方針は [0015](0015-http-surface-map-builtin.md)。