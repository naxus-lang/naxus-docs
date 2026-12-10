# I/O ストリーム — open / close と DI

Status: Accepted

repos:

- naxus-compiler#pending

PostgreSQL・ファイル・将来のソケットなど、**OS / C ランタイムが持つハンドル**の共通表層。

## 原則

1. **床** — `PgConnection` 等の組み込み型 + `runtime/*.c`（`native` + register は使わない）。
2. **`Pg`** — [`stdlib/db/pg`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/db/pg.nx)（クエリ + 接続 owner）。**`PgAdapter`** — アプリ側 lifecycle 薄層。床 API は stdlib にのみ。
3. **lifecycle** — bootstrap が **`PgAdapter.open` / `close`**（[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)）。`App.run` に書かない。
4. **txn** — [`@Transactional`](../../naxus-compiler/stdlib/db/transactional.nx) 付きメソッドのみ（[dbms 0002](../dbms/0002-pg-request-transaction.md)）。
5. **業務** — `constructor(private pg: Pg)` と `this.pg.select(...)`。`PgConnection` を渡さない。
6. **設定** — `PgSettings` 等、副作用なし。

## Postgres（参照）

- 床: [dbms 0001](../dbms/0001-postgresql-libpq-connect.md)
- 例: `examples/pg/`

## FileStream（予定）

holder + lifecycle + 必要なら txn は Postgres と同型で後続。

表層 README: [naxus-compiler `stdlib/io/README.md`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/io/README.md)。