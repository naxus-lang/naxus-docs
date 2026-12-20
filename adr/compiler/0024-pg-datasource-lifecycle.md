# PgDataSource lifecycle（compile-time DI）

Status: Accepted

repos:

- naxus-compiler#pending

## アプリ共有の provider

`stdlib/di/lifecycle.nx` の `@Lifecycle()` をアプリ共有の DI class に付ける。`describe()` が起動と終了のメソッド名を `open` と `close` で指定する。どちらも引数なしで `void` または `double` を返し、数値の場合は 0 を成功とする。子スコープへの適用や同じ class への重複宣言は診断する。

1. 全 provider のコンストラクタを呼ぶ。
2. 依存先から順に起動する。途中で失敗したら App.run を省略し、開始済みのものだけを逆順に閉じる。
3. 全件開始してから App.run を呼ぶ。
4. 正常終了・失敗のどちらでも開始済みのものを逆順に閉じ、DI 領域を解放する。

`examples/pg` と `examples/pg-http` の PgAdapter は明示的に `@Lifecycle()` を宣言する。移行期間の 1 リリースは無指定の PgAdapter に警告を出し、従来の open / close を適用する。明示宣言が優先される。次のリリースで互換処理を撤去する。

## 前提

- `PgAdapter.open()` は `Pg.connect()` に委譲する。`Pg` が `naxus_pg_connect` の戻り値を保持する。
- `PgAdapter.close()` は `Pg.disconnect()` に委譲する。

## FFI 境界

`native` は不透明ハンドルであり、LLVM でどちらも `ptr` になることを理由にクラス型と相互変換しない。`private native` フィールドは `null` で初期化し、所有クラス内でのみ代入・クリア・`null` 比較ができる。コンストラクタ注入の依存は変更できない。

クエリはライブラリ側の値として扱い、C の戻り値をクラスと見なさない。現段階では `table` 引数のファクトリ、可変長の列指定、JSON を行に変換する終端の本体をまとめて検査し、SQL を定数化する。未対応の式や未完のチェインは診断し、実行時の代替処理は生成しない。これは [0025](0025-generics-monomorph-route-a-orm.md) の一般化までの制限である。

参照: [common 0004](../common/0004-io-stream-open-close.md)、[dbms 0002](../dbms/0002-pg-request-transaction.md)。