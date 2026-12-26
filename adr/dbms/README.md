# adr/dbms

独立 DBMS プロダクトと naxus の連携に関する決定。

- [0001 — PostgreSQL 接続（libpq MVP）](0001-postgresql-libpq-connect.md)
- [0003 — Drizzle 型クエリ（パッケージパターン・コンパイラ非仕様）](0003-schema-catalog-query-builder.md)
- [0004 — M19.5 での libpq 直接呼び出し](0004-direct-libpq.md)
- [0005 — M24 の非同期 PostgreSQL プール](0005-async-pool.md)
- [0006 — 主キー順の行配置と世代別の部分更新（M29.2、提案）](0006-page-snapshots.md)
- [0007 — 単一書き手による世代の一括公開と復旧（M29.3、提案）](0007-transaction-recovery.md)
- [0008 — 読み取り世代の固定と更新競合の判定（M29.4、提案）](0008-concurrent-snapshots.md)
- [0009 — 大量取込用の多段主キー索引と末尾追加（提案）](0009-bulk-index.md)
- [0010 — 末尾への追記と確定位置の公開（提案）](0010-append-publication.md)
- [0011 — 多段主キー索引での任意位置の挿入・更新・削除（提案）](0011-index-edits.md)
- [0012 — 分散した変更に向けた本文分離と索引の部分コピー（提案）](0012-split-values.md)
- [0013 — 読み取り世代を保護した旧版の自動回収と同期公開（提案）](0013-reuse.md)
- [0014 — テーブル作成時に行指向か列指向を選ぶ（提案）](0014-table-layout.md)
- [0015 — 固定長表の WAL と変更ページの書き戻し（提案）](0015-table-wal.md)
- [0016 — 更新と並行した変更ページの書き戻し（提案）](0016-background-checkpoint.md)
- [0017 — 多段主キー索引の WAL と並行書き戻し（提案）](0017-tree-wal.md)
- [0018 — 多段索引の WAL と旧版の自動回収、書き戻し制御（提案）](0018-managed-wal.md)
- [0019 — 書き戻す前の旧版再利用、保存済みの表の集約と並行読み取り（提案）](0019-compact-wal.md)
- [0020 — 先行世代の保存中に限り、次の世代を延長する（提案）](0020-elastic-wal.md)
- [0021 — 多段索引の一括確定と読み取り世代の保持（提案）](0021-tree-transactions.md)
- [0022 — 記事の型と同一世代での実行計画の比較（提案）](0022-article-query.md)
- [0023 — 公開記事の部分索引と本文読込前の絞り込み（提案）](0023-article-index.md)
- [0024 — 記事の管理ファイルに 2 世代を保持する（提案）](0024-paired-article-head.md)
- [0025 — 記事の確定世代を別接続に公開し、本体を書き戻す（提案）](0025-article-background.md)
- [0026 — 公開記事の値を含むキャッシュと読取接続ごとの処理（提案）](0026-article-public-cache.md)
- [0027 — 公開記事の本文を検索した範囲ごとに保持する（提案）](0027-article-demand.md)
- [0028 — 記事表のローカル接続と確定後の応答喪失（提案）](0028-article-server.md)
- [0029 — SQL 実行系を記事の例から分離する](0029-sql.md)
- [0030 — アプリと同一プロセスで組み込み KV を扱う](0030-embedded.md)

[基本設計と採用判断](../../development/dbms/architecture.md)に、各提案の検証結果と PostgreSQL を基準にした正式採用の条件をまとめています。

横断方針は [adr/common](../common/) に短く書き、詳細はここに置く。
