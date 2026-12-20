# Naxus から libpq を直接呼び出す

Status: Accepted（M19.5）

repos: [naxus-compiler#cfb2a0b, naxus-lsp#ea69926]

## 決定と理由

[接続](0001-postgresql-libpq-connect.md)と[トランザクション](0002-pg-request-transaction.md)の公開境界を保ち、PostgreSQL 専用の C ラッパーを撤去した。旧方式では列の JSON 化、バッファの複製、JSON の解析、所有文字列の生成を経ていた。[汎用フィールド展開](../compiler/0068-record-fields.md)で型ごとに読み取ることで、匿名投影にも対応し、中間 JSON を省く。

## 所有と借用

| 資源 | 所有者と解放時点 |
|---|---|
| PGconn | Pg と QueryDb が別々に所有し、接続失敗時または終了時に PQfinish |
| PGresult | 実行メソッドが所有し、PgRows への貸し出しが終わった後に PQclear |
| 列名と値 | PGresult から借り、次の結果操作の前に使用を完了 |
| 引用済み識別子 | 所有 string に複製して PQfreemem |
| 行の文字列 | List に格納し、結果を解放した後も使用可能 |

Pg 自身が @Lifecycle を持つ。サンプルの PgAdapter と固定名による自動起動は撤去した。旧 PgConnection.open は互換用の LegacyPg を呼び出しごとに初期化する。接続の明示 close は維持し、ローカル終了時にも残った接続を閉じる。ローカル接続の返却は許可しない。

## 実行規約

- 接続の client_encoding は UTF8 とする。QueryDb はスーパーユーザー、public の表と列に対する書き込み権限を検査し、default_transaction_read_only を有効にする。検査に失敗した場合は起動を中止する。
- 動的識別子は PQescapeIdentifier で引用する。静的テーブル名は定数式で二重引用符を重ねる。SQL 入力は固定件数の cStrings と PQexecParams を使用する。コマンド入力の JSON は $1::jsonb に渡す。
- 取得時は列数、列名、順序、OID を検査する。SQL NULL は空文字と区別する。整数は長さ付きの借用範囲から変換し、numeric は double を経由しない。必須列の NULL や列の不一致は PgError とする。
- PgQuery.many、QueryRows.many、型付きの絞り込みと RETURNING は PGresult から直接変換する。query、boundRows、rows、whereEqual、returning は文字列 API として維持し、NULL を JSON null として出力する。
- トランザクションは入口の Interceptor が管理する。入れ子の begin は -2、失敗状態での commit は rollback して -1 とする。QueryDb に任意 SQL の実行 API は公開しない。

[測定と検証](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/compiler-next.md#m195-の検証)を参照。
