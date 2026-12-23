# Oracle で公開状態の統計が計画を変える条件

[調査の要点](README.md)・[共通測定](measurements.md)・[追試手順](reproduce.md)

Oracle AI Database 26ai Free Lite 23.26.4.0.0 を使いました。**同じ索引を残したまま、公開状態の統計を切り替えると、100 件の検索が全表走査と索引走査の間で切り替わりました。** 確認したのは実行計画と読み取り回数です。Oracle の内部実装については、公式資料と実測できる範囲で説明します。

## 実行された経路の確認

通常の表は[データブロック](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/logical-storage-structures.html)に行を置き、[B-tree 索引](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/indexes-and-index-organized-tables.html)から ROWID を使って行に到達できます。公開状態だけの索引には点数がないため、本試験で点数を返すには表への参照が必要です。`TABLE ACCESS BY INDEX ROWID BATCHED` は複数の行位置をまとめて、同じブロックへの繰り返しのアクセスを減らす経路です。[アクセス経路](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/optimizer-access-paths.html)

試行 B で実際に SELECT を実行し、`gather_plan_statistics` と固有のコメントを付けました。全結果を取得・照合後、試験利用者の SQL 全文を照合して SQL ID と子カーソル番号を特定し、[V$SQL_PLAN_STATISTICS_ALL](https://docs.oracle.com/en/database/oracle/oracle-database/26/refrn/V-SQL_PLAN_STATISTICS_ALL.html)を読みました。`EXPLAIN PLAN` は推定計画なので、これと実行時統計を区別します。[実行計画の取得方法](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/generating-and-displaying-execution-plans.html)

| 条件 | 表への経路 | 表の推定出力 | 表の実出力 | ルートの LAST_CR_BUFFER_GETS |
|---|---|---:|---:|---:|
| ID 範囲 | INDEX RANGE SCAN → ROWID BATCHED | 1,001 | 1,000 | 82 |
| 公開 | INDEX RANGE SCAN → ROWID BATCHED | 100 | 100 | 103 |
| 非公開 | TABLE ACCESS FULL | 99,900 | 99,900 | 7,750 |
| 点数別 | TABLE ACCESS FULL → SORT GROUP BY | 100,000 | 100,000 | 7,756 |

点数別では最後に 97 組が返りました。右端は一貫性読み取りのバッファー取得回数です。同じブロックの再参照もあり得ます。物理ディスクの読み出し回数や PostgreSQL のバッファー統計と同じ単位での比較はできません。

## 頻度統計だけを切り替えた対照

基準表の[統計作成](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/oracle/__init__.py)では `FOR ALL COLUMNS SIZE 1 FOR COLUMNS SIZE 2 published` を明示しています。`USER_TAB_COL_STATISTICS` で公開状態の異なる値は 2、ヒストグラムは FREQUENCY、バケット数は 2 でした。公開状態に極端な偏りがあることを計画作成に利用できる条件です。[ヒストグラム](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/histograms.html)・[コストとカーディナリティ](https://docs.oracle.com/en/database/oracle/oracle-database/26/tgsql/query-optimizer-concepts.html)

追加試験では 5 列を ID 順に複製し、同じ主キーと二次索引を作成しました。複製した 1 枚を使い、全件を統計に取り込み、ヒストグラムなし → あり → なし → ありの順で収集し直しました。各回で新しいコメントを付けて解析させ、2 条件の応答を検算しました。以下の各組は 2 回とも同じ値でした。

| 公開状態の統計 | 条件 | 推定 → 実出力 | 選んだ経路 | LAST_CR_BUFFER_GETS |
|---|---|---:|---|---:|
| NONE、1 バケット | 公開 | 50,000 → 100 | 全表 | 7,702 |
| FREQUENCY、2 バケット | 公開 | 100 → 100 | 索引 → 表 | 103 |
| NONE、1 バケット | 非公開 | 50,000 → 99,900 | 全表 | 7,702 |
| FREQUENCY、2 バケット | 非公開 | 99,900 → 99,900 | 全表 | 7,702 |

頻度の情報を外すと公開状態 2 値を等頻度とする推定になりました。頻度を与えると、公開 100 件での取得回数が約 98.7% 減りました。非公開は推定値が変わっても経路は同じです。複製表と基準表のブロック配置は同一とは限らないため、7,750 と 7,702 の差を統計の効果には含めません。時間短縮率と統計収集費用は測っていません。

## 読み取りの一貫性と確定

READ COMMITTED の読み取りでは文の開始時点に対応する一貫したデータを参照し、必要に応じて undo を使って過去の状態を復元します。SCN はこの時点を扱うための番号です。[一貫性と同時実行](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/data-concurrency-and-consistency.html)

SGA のバッファーキャッシュと redo ログバッファーは役割が違います。ログを書き出す LGWR と変更済みのデータブロックを書き出す DBWn が別に働きます。確定の応答と全データブロックの書き戻しを同一視できません。[メモリ構成](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/memory-architecture.html)・[プロセス構成](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/process-architecture.html)・[トランザクション](https://docs.oracle.com/en/database/oracle/oracle-database/26/cncpt/transactions.html)

共通試験で競合と正常な停止・再起動後の値を確認しました。専用機能や別エディションでの計画、強制終了時の復旧、統計が古くなった場合の切替点は未確認です。
