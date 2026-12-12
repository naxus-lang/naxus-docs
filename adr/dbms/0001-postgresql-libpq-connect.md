# PostgreSQL 接続（libpq MVP）

Status: Accepted

repos:

- naxus-compiler#pending

## 方針

- **床**: `runtime/naxus_pg.c`（libpq）。
- **表層**: **`Pg`**（[`stdlib/db/pg`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/db/pg.nx)）+ **`PgQuery`**（[`pg-query.nx`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/db/pg-query.nx)）+ アプリの **`PgAdapter`**（lifecycle）。
- **Connection 型は表層に分けない** — 接続 owner は **`Pg` のみ**（[design/pg-orm-target-api.md](../../design/pg-orm-target-api.md)「接続モデル」）。プール後続も **`Pg` 1 本**で制御（[dbms 0002](0002-pg-request-transaction.md)）。
- **import**: `stdlib/db/pg` など（リポジトリ `stdlib/` ルートから解決）。
- **txn / lifecycle**: [dbms 0002](0002-pg-request-transaction.md)、[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)、[common 0004](../common/0004-io-stream-open-close.md)。

## 表層 API

**`Pg`**（stdlib）— DataSource 相当。インスタンス **`private handle: native`** を持つ。ctor は **`PgSettings` のみ** DI（`connect` 前は未接続）。

| メソッド | 意味 |
|----------|------|
| `connect(): void` | `PgSettings.conninfo()` で接続確保（通常は `PgAdapter.open` 経由） |
| `disconnect(): void` | 接続解放 |
| `from(table)` | `PgQuery` を開始（クエリチェイン；[dbms 0003](0003-schema-catalog-query-builder.md)） |

**`PgAdapter`**（examples）— Nest の Adapter 相当。bootstrap が `open` / `close` を呼ぶ。

**アプリ**は `constructor(private pg: Pg)` と **`this.pg.from(…).select(…).many()`** のみ。`naxus_pg_*` は stdlib 内のみ。

## 床（`naxus_pg_*` / `Pg.handle`）

- 正本: 接続は **`Pg.handle` の `native`**。クエリは `naxus_pg_query_begin(handle, table)` 等（`PgQuery` は床側 `NaxusPgQuery { ds, table }`）。
- **移行期**: `naxus_pg_ds_open(pg_inst, conninfo)` のように **`Pg` インスタンスを渡して `handle` を埋める** FFI があり得る（runtime／コンパイラは当面そのまま）。目標は **`native` 返却 + stdlib が `handle` を保持**し、床が class レイアウトを知らない形。
- txn: `naxus_pg_ds_begin_request_txn` / `end_request_txn`（`@Transactional` から注入された `Pg` の handle 基準）。

**レガシー**: コンパイラ組み込み **`PgConnection.open` / `scalar`** は ORM ルート外（旧スカラー）。新規アプリ・`examples/pg` では使わない。

## 検証

- `mise run aot-pg` — `SELECT 1` → exit **1**（未起動時 skip）