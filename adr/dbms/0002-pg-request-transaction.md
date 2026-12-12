# PostgreSQL — リクエスト txn と `@Transactional`

Status: Accepted

repos:

- naxus-compiler#pending

[dbms 0001](0001-postgresql-libpq-connect.md) の **`Pg`** 接続に対する **トランザクション境界**とデコレータの意味。

## 方針

- **`Pg` は DI シングルトン**（`App.run` / `Http.serve` 存続中 1 インスタンス）。リクエストごとに new しない。
- **接続の open/close** — bootstrap / teardown が **`PgAdapter.open()` / `close()`** → `Pg.connect()` / `disconnect()`（[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)）。
- **トランザクション** — **`@Transactional` 付きメソッド**の入口で `BEGIN`、return 前に `COMMIT`（MVP は rollback 未整備時も commit）。
- **付け場所** — DI グラフ内の任意 user class の **method または class**（Controller / Service / Repository 名は問わない）。**推奨**は Service のユースケース 1 本。
- **Repository** — 通常は付けない（外側 Service の txn に `select` で参加）。
- **MVP txn 伝播なし** — 入れ子の `@Transactional` で二重 `BEGIN` はランタイムエラー。ネスト REQUIRED は後続。

## HTTP

- 1 リクエスト = Controller → Service の呼び出し鎖。**txn は Service の `@Transactional` メソッド**で張る（薄い Controller に付けなくてよい）。
- `@Transactional` の無いルートは **autocommit**（`select` は文ごとコミット相当）。

## 並列

- MVP: [compiler 0008](../compiler/0008-http-serve-mvp.md) 同様 **単一スレッド**。接続 **1 本**共有。
- 後続: **接続プール**（**`Pg.connect` / `disconnect` でプール全体**を lifecycle）+ リクエストごとに借りた接続上で txn（**`Pg` DI インスタンスは増やさない**）。表層に Connection 型は出さない（[design/pg-orm-target-api.md](../../design/pg-orm-target-api.md)）。

## 検証

- `examples/pg/` — lifecycle + `@Transactional` on `PgService`
- 任意: HTTP + Postgres 例（compile-only 可）