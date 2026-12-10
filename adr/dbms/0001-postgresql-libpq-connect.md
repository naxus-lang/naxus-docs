# PostgreSQL 接続（libpq MVP）

Status: Accepted

repos:

- naxus-compiler#pending

## 方針

- **床**: `runtime/naxus_pg.c`（libpq）。
- **表層**: **`Pg`**（[`stdlib/db/pg`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/db/pg.nx)）+ アプリの **`PgAdapter`**（lifecycle）+ 組み込み **`PgConnection`**（低レベル／内部）。
- **import**: `stdlib/db/pg` など（リポジトリ `stdlib/` ルートから解決）。
- **txn / lifecycle**: [dbms 0002](0002-pg-request-transaction.md)、[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)、[common 0004](../common/0004-io-stream-open-close.md)。

## 表層 API

**`Pg`**（stdlib）— 接続 owner（`this` が床のキー）。

| メソッド | 意味 |
|----------|------|
| `connect()` | `PgSettings.conninfo()` で接続確保（通常は `PgAdapter.open` 経由） |
| `disconnect()` | 接続解放 |
| `select(sql)` | MVP: 数値 1 列 → **`double`**（将来: SQL から行型推論） |

**`PgAdapter`**（examples）— Nest の Adapter 相当。bootstrap が `open` / `close` を呼ぶ。

**アプリ**は `constructor(private pg: Pg)` と **`this.pg.select`** のみ。`naxus_pg_*` は stdlib 内のみ。

## 床（`PgConnection` / `naxus_pg_ds_*`）

ランタイムが **`Pg` の `this`** をキーに接続を保持。txn は `naxus_pg_ds_begin_request_txn` / `end_request_txn`。

## 検証

- `mise run aot-pg` — `SELECT 1` → exit **1**（未起動時 skip）