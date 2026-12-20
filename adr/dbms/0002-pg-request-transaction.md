# PostgreSQL — リクエスト txn と `@Transactional`

Status: Accepted

M19.5 の接続所有と実行経路は [0004](0004-direct-libpq.md) を参照。

repos:

- naxus-compiler#98cd6e0

[dbms 0001](0001-postgresql-libpq-connect.md) の **`Pg`** 接続に対する **トランザクション境界**とデコレータの意味。

## 方針

- **`Pg` は DI シングルトン**（`App.run` / `Http.serve` 存続中 1 インスタンス）。リクエストごとに new しない。
- **接続の open/close** — bootstrap / teardown が **`PgAdapter.open()` / `close()`** → `Pg.connect()` / `disconnect()`（[compiler 0024](../compiler/0024-pg-datasource-lifecycle.md)）。
- **トランザクション** — [0036](../compiler/0036-interceptor-scopes.md) の入口フックを使う。`TransactionInterceptor` を直接注入し、対象の入口に `@Transactional()` を指定する。複数のフックを指定した場合は、この依存を同じ階層の最後に注入する。
- **開始** — `before()` が `Pg.begin()` を呼ぶ。非ゼロなら本体とその層の終了処理は走らない。二重開始に失敗した内側が外側の接続を終了することはない。
- **成功** — `after()` が `Pg.commit()` を呼ぶ。失敗状態の接続には ROLLBACK を発行し、失敗を伝播する。
- **失敗** — 開始済みの層が `error()` で `Pg.rollback()` を呼ぶ。外側の型付きエラー変換より先に処理する。
- **移行** — Service 側の宣言を外し、CLI は `App.run()`、HTTP は対象ルートに移す。トランザクションの開始と終了を行う extern は `packages/naxus-db-orm/pg-ffi.nx` に置く。

## HTTP

`examples/pg-http` では `/api/db` だけに適用する。`/health` とルート不一致では開始しない。未処理の失敗は当該リクエストに 500 を返す。CLI の未処理失敗は標準エラーに原因を出し、終了コード 1 を返す。

## 並列

- MVP: [compiler 0008](../compiler/0008-http-serve-mvp.md) 同様 **単一スレッド**。更新用の Pg 接続を **1 本**共有。
- 後続: **接続プール**（**`Pg.connect` / `disconnect` でプール全体**を lifecycle）+ リクエストごとに借りた接続上で txn（**`Pg` DI インスタンスは増やさない**）。表層に Connection 型は出さない（[design/pg-orm-target-api.md](../../design/pg-orm-target-api.md)）。

## 検証

- `mise run aot-pg-isolated` で一時 DB で正常系と SQL エラー時の rollback を確認する。型付きエラーでは、挿入直後の行数と変換時に同じ接続で数えた行数を比較し、変換に先立って rollback が完了したことを確かめる。
- 任意: HTTP + Postgres 例（compile-only 可）

## CQRS を選んだ場合

[依存制約](../compiler/0041-optional-dependency-policies.md) を利用する標準例では、同一 PostgreSQL に対して役割の異なる 2 接続を開く。CommandDb は既存の Pg を使う。HTTP ルートまたは CLI の App.run に明示した `@Transactional()` が複数の Command を一括で確定し、失敗時にはまとめて取り消す。

QueryDb は専用ロールで独立して接続する。DB 管理者は対象表への SELECT のみ付与する。接続時にスーパーユーザーと public スキーマの表などへの更新権限を検査し、既定のトランザクションを読み取り専用にする。接続に失敗した場合に Pg へ切り替えない。型付きの列選択と件数取得を提供し、任意の SQL を渡す窓口を設けない。未確定の Command の変更は読めない。直後に必要な値は Command の戻り値を使う。

`mise run aot-pg-isolated` は一時サーバーで参照ロールの INSERT 拒否、書き込みロールの誤設定、列の取得、識別子の引用、未確定行の不可視性、2 件目の throw による全体の rollback を検証する。 HTTP ではソケットを開かずに生成されたコールバックへ順にリクエストを渡し、拒否 409 → 空の状態 200 → 作成 201 → 公開済み 200 と最終的な 2 行を確認する。

## M7.5・M8 の追記

[Command の戻り値と記事更新の整合性](../compiler/0046-command-results.md) を参照。
