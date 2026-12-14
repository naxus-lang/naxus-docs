# M19.5 での libpq 直接呼び出し

Status: Proposed

## 目的

[開発計画の M19](../../design/compiler-next.md) で拡張する C ABI を PostgreSQL 接続で検証する。現在の [接続モデル](0001-postgresql-libpq-connect.md) と [トランザクション境界](0002-pg-request-transaction.md) を保ち、`runtime/naxus_pg.c` の役割を Naxus のパッケージに移す。PostgreSQL との通信には引き続き libpq を使う。

## 移行内容

- `.nx` の `extern` から libpq を呼び出す。接続の管理、トランザクション状態の判定、読み取り専用接続の検査、SQL の組み立てをパッケージに実装する。識別子の引用と値のパラメータ化を維持する。
- ORM の取得結果を `PGresult` から直接 struct に変換し、中間 JSON の生成と再解析を省く。SQL の NULL と空文字列を区別する。結果を解放した後も使う値は、その前に所有する値へ変換する。
- 旧 `PgConnection` の呼び出し経路と、JSON を明示的に返す既存 API の互換性を確認する。互換性が必要な処理はパッケージ側に残し、C ラッパーへの参照とビルド設定を取り除く。

## 完了条件

- `runtime/naxus_pg.c` を削除した状態で PostgreSQL のサンプルをビルド・実行できる。
- `mise run aot-pg-isolated` で記事の作成・参照・更新、読み取り専用の権限、識別子の引用、CLI・HTTP の失敗時の rollback を確認する。
- 正常終了、SQL エラー、行の変換途中の失敗で接続と結果がそれぞれの寿命に従って一度だけ解放されることを検証する。
