# PACKAGES-0005 PostgreSQL の SQL 生成と接続ポリシーがパッケージ・コンパイラ・ランタイムに分散している

| 項目 | 内容 |
|---|---|
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 責務の重複 |
| 関連工程 | M19・M24・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

[PostgreSQL の仕様](../../../packages/postgres.md)では SQL と libpq の処理をパッケージが担当します。`compiler/packages/@naxus/cqrs/pg/query-db.nx` の `readerAllowed` と `count` に相当する処理を、`compiler/runtime/naxus_service_pg.c` の `reader_allowed` と `nx_app_count` も実装しています。前者は `PQescapeIdentifier` を使い、C 側は識別子を自前で引用します。`compiler/src/semantic/application/queries.nx` も `QueryDb` を識別して SELECT 文を組み立てます。

## 原因の仮説と影響範囲

同期呼び出しとアプリケーション実行経路の片方だけを修正すると、利用できる識別子や失敗時の扱いが分かれる可能性があります。実 DB での差は未検証です。別の DB に対応する前に仕様の担当を決める必要があります。

## 改善案

SQL 方言、読み取り接続の条件、行変換、トランザクションの規則を DB 関連パッケージに集約します。コンパイラには汎用の型検査を残し、資源管理や ABI の都合で残す処理は境界を明記します。

## 解決条件と検証方法

- `count`、条件付き SELECT、引用を要する識別子、読み取り接続の許可・拒否を、同期とアプリケーションの各対応経路で比較します。
- 行変換の失敗、コミット、ロールバック、接続返却も確認します。経路間の差には仕様上の根拠を残し、同じ規則を複数箇所で編集する必要をなくします。

## 対応履歴

- 2026-12-26　M27.2（`naxus` の `9d86742`）でSQL 生成と読み取り接続の判定箇所を照合しました。
