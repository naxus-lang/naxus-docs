# PgDataSource lifecycle（compile-time DI）

Status: Accepted

repos:

- naxus-compiler#pending

[`PgAdapter`](../../naxus-compiler/examples/pg/pg-adapter.nx) の **open / close** をユーザーが `App.run` に書かず、DI bootstrap が呼ぶ（中で [`Pg`](../../naxus-compiler/stdlib/db/pg.nx) の `connect` / `disconnect`）。

## 挙動

`__naxus_user_main` で:

1. provider 順に各 class `init`（既存）
2. **provider 順**に `PgAdapter` がいれば `@PgAdapter_open(ptr %PgAdapter_inst)` を呼ぶ。戻り型が `double` なら 0 が成功。失敗時は `run` / `close` を呼ばずに DI 領域を解放してステータスを返す。`void` の場合は従来通り続行する。
3. `@App_run(ptr %App_inst)`（既存）
4. **provider 逆順**に `@PgAdapter_close(ptr %PgAdapter_inst)`

他の I/O holder（将来 `FileStream`）は別 ADR で同型を検討。MVP は **`PgAdapter` 名固定**。

## 前提

- `PgAdapter.open()` は `Pg.connect()` に委譲する。`Pg` が `naxus_pg_connect` の戻り値を保持する。
- `PgAdapter.close()` は `Pg.disconnect()` に委譲する。

## FFI 境界

`native` は不透明ハンドルであり、LLVM でどちらも `ptr` になることを理由にクラス型と相互変換しない。`private native` フィールドは `null` で初期化し、所有クラス内でのみ代入・クリア・`null` 比較ができる。コンストラクタ注入の依存は変更できない。

クエリはライブラリ側の値として扱い、C の戻り値をクラスと見なさない。現段階では `table` 引数のファクトリ、可変長の列指定、JSON を行に変換する終端の本体をまとめて検査し、SQL を定数化する。未対応の式や未完のチェインは診断し、実行時の代替処理は生成しない。これは [0025](0025-generics-monomorph-route-a-orm.md) の一般化までの制限である。

参照: [common 0004](../common/0004-io-stream-open-close.md)、[dbms 0002](../dbms/0002-pg-request-transaction.md)。