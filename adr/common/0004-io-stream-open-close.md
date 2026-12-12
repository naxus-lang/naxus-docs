# I/O ストリーム — open / close と DI

Status: Accepted

repos:

- naxus-compiler#pending

PostgreSQL・ファイル・将来のソケットなど、**OS / C ランタイムが持つハンドル**の共通表層。

## 原則

1. **床** — `runtime/*.c` + libpq 等。**Postgres ORM 表層**では holder は [`Pg`](../../naxus-compiler/stdlib/db/pg.nx) の **`native` フィールド**（`PgConnection` 組み込み型にアプリを載せない）。
2. **`Pg`** — 接続 owner（DataSource 相当）+ `from` → **`PgQuery`**。**`PgAdapter`** — アプリ側 lifecycle 薄層。床向け `extern` は stdlib にのみ。
3. **lifecycle** — bootstrap が **`PgAdapter.open` / `close`**（[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)）。`App.run` に書かない。プール後続も **open/close は `Pg` に集約**。
4. **txn** — [`@Transactional`](../../naxus-compiler/stdlib/db/transactional.nx) 付きメソッドのみ（[dbms 0002](../dbms/0002-pg-request-transaction.md)）。
5. **業務** — `constructor(private pg: Pg)` と `this.pg.from(...).select(...).many()`。接続ハンドルを引数で渡さない。
6. **設定** — `PgSettings` 等、副作用なし。

## Postgres（参照）

- 床: [dbms 0001](../dbms/0001-postgresql-libpq-connect.md)
- 例: `examples/pg/`

## FileStream（予定）

holder + lifecycle + 必要なら txn は Postgres と同型で後続。

表層 README: [naxus-compiler `stdlib/io/README.md`](https://github.com/naxus-lang/naxus-compiler/blob/main/stdlib/io/README.md)。