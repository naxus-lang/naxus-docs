# Http.serve — Request / Response ハンドラ

Status: Accepted

repos:

- naxus-compiler#86763ed

[0008](0008-http-serve-mvp.md) の `handle()` 無引数 + `string` 戻りを **廃止**し、受信モデルを言語に出す。

## API

- **`Http.serve(port, this.<controller>)`** — 変更なし（組み込み）。
- Controller: **`handle(req: HttpRequest) -> HttpResponse`**
  - `HttpRequest`: `method` / `path`（`?` より前）/ `query`（`?` 以降・先頭 `?` なし）/ `body` / `headers: Map<string, string>`（キーは小文字。床は `naxus_http.c`）
  - `HttpResponse`: `status: double`, `body: string`, `contentType: string`（空なら応答は `text/plain`）
  - 組み込み: **`Http.parseQuery(query: string) -> Map<string, string>`**（`&` 区切り MVP）、**`Http.get(url: string) -> string`**（同期クライアント・`http://host:port/path`）
- 1 ファイル 1 struct のため型は `http-request.nx` / `http-response.nx` などに分割して import。

## ランタイム

[`runtime/naxus_http.c`](https://github.com/naxus-lang/naxus/blob/main/compiler/runtime/naxus_http.c) がリクエスト行をパース → `handle(inst, &req)` → 返却 `HttpResponse` の `status` / `body` / `contentType` で HTTP 応答。`HttpResponse` の戻りはシングルスレッド用 **スクラッチ**にコピー（codegen）。

HTTP のヘッダーと本文が別々に届く場合も、ヘッダー末尾と Content-Length で指定された本文が揃ってからハンドラに渡す。ヘッダーはリクエスト行を含め 2047 バイト、本文は 4095 バイトまで。本文の上限を超えると 413 を返す。受信待ちは 1 回につき 5 秒で打ち切る。チャンク転送は対象外。

## 付随

- `string` の **`==` / `!=`**（`naxus_string_eq`）をルーティング用に許可。
- `naxus_string_eq` は使用時に resolve が合成 `extern` を注入。

## 例

[`examples/http/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/http) + `mise run aot-http`（`GET /` → `hello`、`GET /nope` → `Not Found`）。

## ルーティング（追記）

- 手書き `handle` 内で `HttpMatch` 等を使う従来方式に加え、**`@Get` / `@Controller`** による compile-time ルート合成がある（[0017](0017-http-route-decorators.md)）。`Http.serve` の契約（`handle(req) -> HttpResponse`）は合成 `handle` でも同じ。

## 追記（query / headers）

- `path` はクエリを含まない。`query` は空文字可。
- `headers` はリクエストヘッダを `Map<string, string>` に詰める（MVP: キー小文字化のみ）。
- `@Get` でも `req: HttpRequest` 仮引数 1 個ならクエリ／ヘッダを読める（[0017](0017-http-route-decorators.md)）。

## 追記（parseQuery / get / Content-Type）

- `Http.parseQuery` は `naxus_http_parse_query` → 新規 `Map`（URL decode・`+` は未対応）。
- `Http.get` は同一プロセス同期 GET のみ（`Http.serve` と**同じスレッド**で自己呼び出しするとデッドロックするため、ハンドラ内でのループバックは避ける）。
- `mise run aot-http` — `GET /api/echo-q?q=`（parseQuery）、`Content-Type: application/json`（`contentType` フィールド）。

## 後続

ヘッダの case 保持、非同期クライアント、クエリの URL decode。表層／床の分離方針は [0015](0015-http-surface-map-builtin.md)。

## M7.5・M8 の追記

[リクエストごとの HTTP 応答の所有者](../compiler/0045-http-response-lifetime.md) を参照。
