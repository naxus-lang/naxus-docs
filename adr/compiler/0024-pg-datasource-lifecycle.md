# PgDataSource lifecycle（compile-time DI）

Status: Accepted

repos:

- naxus-compiler#pending

[`PgAdapter`](../../naxus-compiler/examples/pg/pg-adapter.nx) の **open / close** をユーザーが `App.run` に書かず、DI bootstrap が呼ぶ（中で [`Pg`](../../naxus-compiler/stdlib/db/pg.nx) の `connect` / `disconnect`）。

## 挙動

`__naxus_user_main` で:

1. provider 順に各 class `init`（既存）
2. **provider 順**に `PgAdapter` がいれば `@PgAdapter_open(ptr %PgAdapter_inst)` を呼ぶ
3. `@App_run(ptr %App_inst)`（既存）
4. **provider 逆順**に `@PgAdapter_close(ptr %PgAdapter_inst)`

他の I/O holder（将来 `FileStream`）は別 ADR で同型を検討。MVP は **`PgAdapter` 名固定**。

## 前提

- `PgAdapter.open()` は `Pg.connect()` に委譲する（床は `stdlib/db/pg` 内の `naxus_pg_ds_*`）。
- `PgAdapter.close()` は `Pg.disconnect()` に委譲する。

参照: [common 0004](../common/0004-io-stream-open-close.md)、[dbms 0002](../dbms/0002-pg-request-transaction.md)。