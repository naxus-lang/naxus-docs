# I/O ストリーム — open / close と DI

Status: Accepted

repos:

- naxus-compiler#f74e311

PostgreSQL・ファイル・将来のソケットなど、**OS / C ランタイムが持つハンドル**の共通表層。

## 原則

1. **床** — `runtime/*.c` + libpq 等。**Postgres ORM 表層**では holder は [`Pg`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/db/pg.nx) の **`native` フィールド**（`PgConnection` 組み込み型にアプリを載せない）。
2. **`Pg`** — 接続 owner（DataSource 相当）+ `from` → **`PgQuery`**。**`PgAdapter`** — アプリ側 lifecycle 薄層。接続とトランザクションの `extern` は `packages/naxus-db-orm/pg-ffi.nx` に置く。
3. **lifecycle** — アプリ共有の `@Lifecycle()` を依存順に起動し、開始済みのものだけを逆順に終了する。PgAdapter も同じ宣言で open / close を実行する（[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)）。`App.run` に書かない。プール後続も **open/close は `Pg` に集約**。
4. **txn** — [`@Transactional`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/db/transactional.nx) を付けた入口で開始（[dbms 0002](../dbms/0002-pg-request-transaction.md)）。
5. **業務** — `constructor(private pg: Pg)` と `this.pg.from(...).select(...).many()`。接続ハンドルを引数で渡さない。
6. **設定** — `PgSettings` 等、副作用なし。

## Postgres（参照）

- 床: [dbms 0001](../dbms/0001-postgresql-libpq-connect.md)
- 例: `examples/pg/`

## 操作ごとのストリーム

`Files` を DI で共有し、`openRead`、`openWrite`、`openText` ごとに独立した object を返す。明示的な `close()` で結果を確認し、所有者の破棄時に管理領域を解放する。途中の throw と早期 return でも取得済みの資源を回収する。[ADR 0055](../compiler/0055-file-io-and-native-ownership.md) に `NativeHandle<T>` と C 側の責務を定める。

表層 README: [`compiler/packages/@naxus/io/README.md`](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/io/README.md)。
