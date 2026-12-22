# PostgreSQL 接続（libpq MVP）

Status: Accepted

M19.5 の接続所有と実行経路は [0004](0004-direct-libpq.md) を参照。

repos:

- naxus-compiler#9c60cd0

## 方針

- **床**: `runtime/naxus_pg.c`（libpq）。
- **表層**: **`Pg`**（[`compiler/packages/@naxus/db/pg`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/db/pg.nx)）+ **`PgQuery`**（[`pg-query.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/db/pg-query.nx)）+ アプリの **`PgAdapter`**（lifecycle）。
- **Connection 型は表層に分けない** — 接続 owner は **`Pg` のみ**（[packages/orm.md](../../packages/orm.md)「接続モデル」）。プール後続も **`Pg` 1 本**で制御（[dbms 0002](0002-pg-request-transaction.md)）。
- **import**: `stdlib/db/pg` など（リポジトリ `stdlib/` ルートから解決）。
- **txn / lifecycle**: [dbms 0002](0002-pg-request-transaction.md)、[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)、[common 0004](../common/0004-io-stream-open-close.md)。

## 表層 API

**`Pg`**（stdlib）— DataSource 相当。インスタンス **`private handle: native`** を持つ。ctor は **`PgSettings` のみ** DI（`connect` 前は未接続）。

| メソッド | 意味 |
|----------|------|
| `connect()` | `PgSettings.conninfo()` で接続確保。接続済みなら再利用。成功 0、失敗 -1 |
| `disconnect()` | 接続解放後にハンドルを `null` に戻す。未接続でも安全 |
| `scalar(sql)` | 数値 1 件を取得 |
| `from(table)` | `PgQuery` を開始（クエリチェイン；[dbms 0003](0003-schema-catalog-query-builder.md)） |

**`PgAdapter`**（examples）— Nest の Adapter 相当。bootstrap が `open` / `close` を呼ぶ。

**アプリ**は `constructor(private pg: Pg)` と **`this.pg.from(…).select(…).many()`** または `this.pg.scalar(sql)` を使う。`naxus_pg_*` を直接呼ばない。

## 床（`naxus_pg_*` / `Pg.handle`）

- `naxus_pg_connect(conninfo)` が返す不透明な libpq ハンドルを `Pg` 自身が保持し、`naxus_pg_close(handle)` で解放する。**C は `.nx` のクラスを受け取らず、生成も返却もしない**。フィールド配置の変更で C の読み書き先が変わらないようにする。
- `PgQuery` は `from` ごとのクエリ記述であり、接続の所有者でも DI プロバイダでもない。`many()` までをコンパイル時に畳み、パッケージが呼ぶ extern の結果を呼び出し側で行に変換する。現行のパッケージは `naxus_pg_ds_query_json(handle, sql)` を呼ぶ。関数名はコンパイラに持たない（[0035](../compiler/0035-expression-generic-object.md)）。JSON バッファはパース後に呼び出し側が解放する。
- txn: `naxus_pg_ds_begin_request_txn` / `end_request_txn`（`@Transactional` から注入された `Pg` の handle 基準）。

**レガシー**: コンパイラ組み込み **`PgConnection.open` / `scalar`** は ORM ルート外（旧スカラー）。新規アプリ・`examples/pg` では使わない。

## 検証

- `mise run aot-pg` — `users` を取得して `1` / `alice`、exit **0**（未起動時 skip。`pg-init` がテスト用の `users` を初期化する）。
- `mise exec -- cargo test --bin naxus pg_handle_lifecycle -- --ignored` — ローカル DB で二重接続・切断・再接続を確認する（テーブル初期化なし）。