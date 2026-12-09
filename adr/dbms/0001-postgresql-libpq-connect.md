# PostgreSQL 接続（libpq MVP）

Status: Accepted

repos:

- naxus-compiler#d59d4e5

naxus から **PostgreSQL へ初回接続**する。ORM・マイグレーション・プールは対象外。

## 方針

- **床**: [`libpq`](https://www.postgresql.org/docs/current/libpq.html)（`runtime/naxus_pg.c`、AOT で `-lpq`）。
- **表層**: 組み込み **`Pg`**（`import` 不要）。接続は不透明 **`native`**（`PGconn *`）。
- **スコープ**: 同期・単一スレッド・1 接続を `connect` → クエリ → `close` で明示管理。
- **JSON / repository**: 部分更新・`Json.patch` は [compiler 0023](../compiler/0023-json-collections-and-db-updates.md) のまま**別フェーズ**。

## API（MVP）

| メソッド | 引数 | 戻り | 意味 |
|----------|------|------|------|
| `Pg.connect` | `conninfo: string` | `native` | `PQconnectdb`。失敗は null 相当（`native` 0） |
| `Pg.scalar` | `conn: native`, `sql: string` | `double` | 1 行 1 列を数値化（例: `SELECT 1`）。失敗は `-1` |
| `Pg.close` | `conn: native` | `double` | `PQfinish` |

`conninfo` は libpq の接続文字列（`host=… port=… dbname=…` または URI）。

## 検証

- [`examples/pg/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/pg)
- `mise run aot-pg` — ローカル `127.0.0.1:5432` で Postgres が起動しているとき `SELECT 1` → exit **1**（`App.run` の戻り `double` 1.0 の下位 8 ビット）。未起動時は **skip**（exit 0）。

## 後続

- パラメータ化クエリ・文字列行の取得・エラーメッセージの表層化
- 接続プール・`DATABASE_URL` 読み取り（プロセス env）
- repository / `Json.patch` と組み合わせた CRUD 例