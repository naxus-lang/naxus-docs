# ClickHouse で並び順が変える読み取り範囲

[調査の要点](README.md)・[共通測定](measurements.md)・[追試手順](reproduce.md)

ClickHouse 26.8.73.10 の MergeTree で、公開記事 100 件を数えて点数を合計しました。**公開状態を先頭に並べると、走査対象が 100,000 行から 1,696 行に減りました。** 一方で ID 範囲の集計が読む行は 8,192 行から 9,888 行に増えました。

## ID 順では何を読んだか

[MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) は投入したデータを並べたパートとして保持し、バックグラウンドでパートを統合します。今回の `ORDER BY id` はパート内の並び順を決め、明示的な別の主キーがないため主索引にも使われます。[疎な主索引](https://clickhouse.com/docs/optimize/sparse-primary-indexes)が指すのは複数行をまとめた区画（granule）です。同じ ID を拒否する一意性制約はこの指定からは得られません。

試行 B の永続表で `EXPLAIN indexes=1` と実行時サマリーを取得しました。1 パートに 13 区画ありました。

| 条件 | 選択した区画 | read_rows | read_bytes | 返した行 |
|---|---:|---:|---:|---:|
| ID 範囲 | 1 / 13 | 8,192 | 40,768 | 1 |
| 公開 | 13 / 13 | 100,000 | 400,708 | 1 |
| 非公開 | 13 / 13 | 100,000 | 400,708 | 1 |
| 点数別 | 13 / 13 | 100,000 | 800,708 | 97 |

ID 1,001〜2,000 は主索引の二分探索で 1 区画に絞れました。公開・非公開の条件では主索引から区画を排除できず、両方で全区画を読みました。公開記事は 1,000 件ごとに分散しています。計画には [PREWHERE](https://clickhouse.com/docs/optimize/prewhere) があり、先に公開状態を調べてから点数を読みます。ただし全区画に公開記事があるため、公開 100 件でも後段で必要になる区画が残ります。[読み取り範囲の選択](https://github.com/ClickHouse/ClickHouse/blob/v26.8.73.10-lts/src/Processors/QueryPlan/ReadFromMergeTree.cpp#L3444-L3603)・[PREWHERE の実行準備](https://github.com/ClickHouse/ClickHouse/blob/v26.8.73.10-lts/src/Storages/MergeTree/MergeTreeSelectProcessor.cpp#L161-L200)

点数別では点数・公開状態・ID を走査し、集計後にソートしています。`system.columns` の本文は非圧縮 52,000,000 バイト、圧縮後 206,351 バイトでしたが、本文はこの計画に現れません。表の保存バイト数とクエリの `read_bytes` は別の指標です。後者をディスクから転送した物理量と見なすことはできません。

## 同じ 5 列で並び順を変更

一時表を 2 枚作り、どちらも 1 パート、13 区画であることを確認しました。並び順と、それに従う主索引が変わります。結果キャッシュを無効にし、最大 2 スレッド、`wait_end_of_query=1` で `elapsed_ns` を取得しました。条件を交替し、4 回予熱後に各 16 回、2 ブロックの中央値を示します。

| 条件 | ID 順の行数 | 公開状態、ID 順の行数 | ID 順（ms） | 公開状態、ID 順（ms） |
|---|---:|---:|---:|---:|
| ID 範囲 | 8,192 | 9,888 | 0.60835 / 0.66204 | 0.61487 / 0.64710 |
| 公開 | 100,000 | 1,696 | 0.54344 / 0.53119 | 0.45671 / 0.43300 |
| 非公開 | 100,000 | 100,000 | 0.59440 / 0.60915 | 0.58875 / 0.60615 |
| 点数別 | 100,000 | 100,000 | 0.94898 / 0.93975 | 0.94400 / 0.94225 |

公開状態順では末尾に公開 100 件が集まり、読むのは最後の 1 区画（`100000 - 12 × 8192 = 1696` 行）です。公開集計で `read_bytes` は 400,708 から 7,388 に減りました。読み取り行数は 98.3% 減り、時間の短縮は 16.0% / 18.5% です。計画・実行準備・結果整形などの固定費を分割計測していないため、時間の残りを特定の処理に割り当てられません。

ID 範囲には非公開行と公開行が混ざるため 2 区画が必要です。この規模では時間の差は 2 ブロックで向きが逆でした。読み取り行数が増えても、応答時間の悪化を再現できたとは言えません。初期ソート、挿入、バックグラウンド統合の費用は含めていません。[並び順の設計](https://clickhouse.com/docs/best-practices/choosing-a-primary-key)

## 集計・更新に関する適用範囲

[並列実行](https://clickhouse.com/docs/optimize/query-parallelism)では選択した範囲を複数の処理系列に分けられます。[GROUP BY](https://clickhouse.com/docs/sql-reference/statements/select/group-by) にはキーの型などに応じて集計方法を選ぶ実装があります。例えばこの版の[選択処理](https://github.com/ClickHouse/ClickHouse/blob/v26.8.73.10-lts/src/Interpreters/AggregatedDataVariants.cpp#L299-L459)には、単一の 32 ビット数値キーに対応する分岐があります。今回の実行計画から実際の内部ハッシュ表の種類やスレッドの稼働率までは確定できません。

更新には差分パートを置く [UPDATE](https://clickhouse.com/docs/sql-reference/statements/update) や、変更対象のデータを書き換える [ALTER TABLE UPDATE](https://clickhouse.com/docs/sql-reference/statements/alter/update) があります。読み取り時の差分適用や後の統合に回る仕事もあります。挿入時の原子性や耐久性は[ブロック・パーティション・設定等の条件](https://clickhouse.com/docs/guides/developer/transactional)に依存します。ここで評価したのは単一パートの読み取りです。行ロックの競合、更新完了までの時間、統合中の負荷、多数のパートを読む性能は評価していません。
