# 共通試験の条件と実測値

[調査の要点](README.md)・[追試手順](reproduce.md)・[測定基盤の README](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/README.md)

## 何をそろえたか

2026-12-23 に Apple Silicon 上の Docker Desktop（Linux ARM64、仮想マシンに CPU 10 個、約 7.65 GiB）で実施しました。[Compose](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/docker/compose.yaml) の上限はクライアントを含む各コンテナで CPU 2 個相当、メモリ 3 GiB です。CPU コアの占有は保証されません。4 サーバーを同時起動し、1 クライアントで順に集計しました。通信は Compose の内部ネットワーク内です。DuckDB はクライアント内で実行します。[ドライバーの版](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/docker/client/requirements.txt)とイメージのダイジェストを固定しました。

| 製品と実測版 | 基準の保存方法・設定 |
|---|---|
| [PostgreSQL 19.0](postgresql.md) | ヒープ、主キーと公開状態の B-tree、8 KiB ブロック、共有バッファー 128 MiB、Gather 当たり最大 2 ワーカー |
| [MySQL 8.4.13](mysql.md) | InnoDB、整数主キー、公開状態の二次索引、16 KiB ページ、バッファープール 128 MiB |
| [Oracle AI Database 26ai Free Lite 23.26.4.0.0](oracle.md) | 通常表、主キーと公開状態の索引、8 KiB ブロック、CPU_COUNT 2、ARCHIVELOG |
| [ClickHouse 26.8.73.10](clickhouse.md) | MergeTree、ORDER BY id、最大 2 スレッド、結果キャッシュ無効 |
| [DuckDB 2.0.1](duckdb.md) | 永続表に ID 順に投入、明示的な索引なし、2 スレッド、メモリ指定 2 GB |

[記事の生成規則](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/datasets/articles.py)は `articles-v1` です。ID は 1〜100,000、公開状態は 1,000 の倍数だけ 1、点数は ID を 97 で割った余りです。版は更新後に ID 42 だけ 12、他は 0 です。本文は全行同じ ASCII の `a` と `b` 511 個で、強く圧縮できるデータです。3 製品では更新試験後の表を使い、残る 2 製品では同じ最終状態を生成します。集計前に **5 製品すべてで 10 万行の全 5 列が期待値と一致**しました。

[4 種類の SQL](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/workloads/analytics.py) は以下のとおりです。`t` は試験表を指します。最初の 3 つはそれぞれ 1 行、最後は点数順に 97 行を返します。

```sql
SELECT COUNT(*), SUM(score) FROM t WHERE id BETWEEN 1001 AND 2000;
SELECT COUNT(*), SUM(score) FROM t WHERE published=1;
SELECT COUNT(*), SUM(score) FROM t WHERE published=0;
SELECT score, COUNT(*), SUM(published), SUM(id)
FROM t GROUP BY score ORDER BY score;
```

範囲は (1,000 件、47,925 点)、公開は (100 件、4,836 点)、非公開は (99,900 件、4,794,939 点) です。点数別は各組の全列を照合します。97 組の件数合計は 100,000、公開合計は 100、ID 合計は 5,000,050,000 です。

## 同じ SQL をどこで測ったか

`sh lab.sh all` で新しい表を作った 2 試行を A / B の順に掲載します。A は `art_d1b731980d`、B は `art_d93b90bdd8` です。下の集計 2 表はどちらも `internal` の出力を使います。各方式と各条件で予熱 2 回、測定 10 回、単位は ms、代表値は中央値です。[測定ループ](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/workloads/common.py)で製品の順を巡回し、通常実行と内部計測の先後を交替しました。両者は別の実行です。接続、データ投入、全列照合、検算は時間から外しました。

### クライアントとの往復を除いた内部経過時間

| 製品 | ID 範囲 1,000 件 | 公開 100 件 | 非公開 99,900 件 | 点数別 97 組 |
|---|---:|---:|---:|---:|
| PostgreSQL | 0.1205 / 0.1050 | 0.0815 / 0.0755 | 13.7195 / 12.3965 | 10.2725 / 8.9250 |
| MySQL | 0.1810 / 0.2000 | 0.1500 / 0.1390 | 44.7000 / 42.5050 | 25.1410 / 21.8920 |
| Oracle Free | 0.2115 / 0.1940 | 0.1465 / 0.1445 | 11.6350 / 9.5720 | 15.0740 / 13.4695 |
| ClickHouse | 1.6265 / 1.2608 | 1.3740 / 1.0839 | 1.7477 / 1.3523 | 2.1953 / 1.8656 |
| DuckDB | 0.5281 / 0.4951 | 0.5286 / 0.4848 | 0.5884 / 0.4923 | 1.2429 / 1.0811 |

### 接続済みクライアントでの SQL 発行から結果取得まで

| 製品 | ID 範囲 1,000 件 | 公開 100 件 | 非公開 99,900 件 | 点数別 97 組 |
|---|---:|---:|---:|---:|
| PostgreSQL | 0.4408 / 0.2849 | 0.2696 / 0.2258 | 12.9571 / 11.8626 | 10.0927 / 8.7921 |
| MySQL | 0.3810 / 0.3273 | 0.3788 / 0.2980 | 40.6936 / 37.9566 | 24.2963 / 21.8128 |
| Oracle Free | 0.3127 / 0.3293 | 0.2705 / 0.2155 | 11.6407 / 10.2936 | 15.6138 / 14.1125 |
| ClickHouse | 2.3683 / 1.8718 | 2.0900 / 1.8017 | 2.3155 / 2.3229 | 2.9564 / 2.5388 |
| DuckDB | 0.6659 / 0.6217 | 0.6195 / 0.5175 | 0.6718 / 0.5820 | 1.4127 / 1.3594 |

**内部経過時間にも待ち時間と計測処理が含まれます。** 例えば B の PostgreSQL の点数別集計では、内部計測が 8.9250 ms、通常応答が 8.7921 ms でした。両者を引いて通信時間を求めることはできません。サーバーの CPU 使用時間や、解析・計画・実行・結果生成を共通の境界で切った時間もこの 2 表からは分かりません。

| ドライバー | 内部計測の始点と終点 | 確認した内容 |
|---|---|---|
| [PostgreSQL](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/postgresql/__init__.py) | `EXPLAIN (ANALYZE, TIMING OFF, FORMAT JSON)` の Execution Time。計画作成・行送信は除外、統計収集は含みます。 | 最上位の出力行数 |
| [MySQL](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/mysql/__init__.py) | サーバーカーソルの OPEN 前後の `SYSDATE(6)`。結果の内部一時表への格納を含み、後続の FETCH は除きます。 | 計時後に全結果 |
| [Oracle](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/oracle/__init__.py) | PL/SQL の `SYSTIMESTAMP` で OPEN から BULK COLLECT、CLOSE までを測ります。 | 計時後に全結果 |
| [ClickHouse](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/clickhouse/__init__.py) | `wait_end_of_query=1` で HTTP 応答の `X-ClickHouse-Summary.elapsed_ns`。計画や結果整形を含み得ます。 | 全結果 |
| [DuckDB](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/drivers/duckdb/__init__.py) | `EXPLAIN ANALYZE` の JSON にある `query.total_time`。計画とプロファイリングを含みます。 | 記録された SQL |

通常実行は全製品で返った値を毎回検算しました。内部計測では PostgreSQL と DuckDB が同じ検算範囲を提供しないため、通常実行の照合も必要です。

### ばらつき

B の内部時間 10 標本の第 1〜第 3 四分位数です。昇順の 0〜9 番目を 0〜100% とし、間を線形補間しました。区間は信頼区間を表しません。特に 1 ms 未満での微小差と、一つの製品内での大きな差を区別します。

| 製品 | 公開 100 件（ms） | 点数別 97 組（ms） |
|---|---:|---:|
| PostgreSQL | 0.0320〜0.1143 | 8.7528〜9.8537 |
| MySQL | 0.0818〜0.1955 | 21.4683〜22.0413 |
| Oracle Free | 0.0905〜0.1948 | 13.3238〜14.1382 |
| ClickHouse | 0.9101〜1.3796 | 1.6557〜2.0141 |
| DuckDB | 0.3810〜0.6502 | 0.9849〜1.2525 |

## 3 製品の検索・更新と整合性

[更新試験](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/workloads/transactions.py)の `run` は各試行で予熱 2 回、測定 9 回です。各欄は A / B のクライアント応答の中央値（ms）です。主キー取得は点数と本文を返します。主キーと範囲の開始 ID は反復ごとに変えています。確定は ID 42 の版を 1 増やす UPDATE と COMMIT の応答までです。

| 製品 | 主キー 1 件 | 連続 1,000 件 | 公開 100 件 | 非公開 99,900 件 | 1 件更新と確定 |
|---|---:|---:|---:|---:|---:|
| PostgreSQL | 0.1943 / 0.2320 | 0.3125 / 0.3153 | 0.2270 / 0.1970 | 12.4057 / 12.1431 | 0.3934 / 0.5543 |
| MySQL | 0.1532 / 0.1741 | 0.3295 / 0.3194 | 0.2901 / 0.2409 | 40.1442 / 39.2215 | 0.9769 / 1.0933 |
| Oracle Free | 0.7971 / 0.9584 | 0.7811 / 0.7776 | 0.2331 / 0.2127 | 11.2535 / 11.4115 | 0.5229 / 0.5726 |

2 接続で READ COMMITTED を指定しました。両試行で未確定変更の不可視性、同じ行の `FOR UPDATE NOWAIT` の競合（順に `55P03`、`3572`、`ORA-00054`）、取消、確定後の可視性、古い版を条件とする更新が 0 件になること、削除の取消を確認しました。コンテナを停止・再起動後、3 製品とも全行・全列が一致しました。

PostgreSQL は `fsync` と `synchronous_commit` が on、MySQL は `innodb_flush_log_at_trx_commit=1`、バイナリログ有効、`sync_binlog=1` でした。Oracle は `commit_wait` と `commit_logging` の取得値が空でした。この試験だけで確定の保証が同一とは判断できません。強制終了・電源断、複数クライアントでの持続負荷、ClickHouse と DuckDB の更新は対象外です。

## 製品別の追加試験の読み方

各製品のページでは **表 B を起点にした別の実験** を扱います。計画の観測と反復計時を分け、計画上の推定値と実行時の値を区別しました。同じ接続で条件を巡回または交替し、各条件で 4 回予熱後に 16 回（DuckDB は 24 回）測定するブロックを 2 回行いました。各欄の「/」はブロック 1 / 2 の中央値です。表を作り直した A / B とは独立性が異なります。計画だけを確認した場合は反復測定の対象外です。

製品の仕組みの説明には各版の公開ソースと公式資料を使い、Oracle では公式資料と実行統計の範囲に限定しました。実データの偏り、キャッシュ消去なし、同じ VM の負荷、統計収集方法や索引構成の差が残ります。結果はこの条件での観測であり、一般的な製品順位や本番での性能保証には使えません。

### 同じ周回でどちらが短かったか

追加試験の 2,208 標本から、主要な条件について同じ周回の 2 方式を組にしました。表の右 2 列は、変更後の時間が変更前を下回った回数です。例えば 24/24 は、そのブロックで 24 回とも変更後が短かったことを示します。各周回はキャッシュや接続を共有するので、独立標本を前提とする有意差検定には使いません。

| 対象 | 変更前 → 変更後 | 第 1 ブロック | 第 2 ブロック |
|---|---|---:|---:|
| DuckDB 永続表、2 スレッド | 通常ハッシュ → 完全ハッシュ | 24/24 | 24/24 |
| DuckDB 一時表、点数間隔 1 | 通常ハッシュ → 完全ハッシュ | 20/24 | 24/24 |
| DuckDB 一時表、点数間隔 32 | 通常ハッシュ → 完全ハッシュ | 0/24 | 0/24 |
| DuckDB 10 万行 | 1 → 2 スレッド | 2/24 | 1/24 |
| DuckDB 100 万行 | 1 → 2 スレッド | 24/24 | 24/24 |
| DuckDB 公開 1,000 件 | ID 順に生成 → 公開状態、ID 順 | 24/24 | 24/24 |
| DuckDB 公開 100 件 | ART なし → あり | 21/24 | 21/24 |
| DuckDB 非公開 99,900 件 | ART なし → あり | 0/24 | 0/24 |
| PostgreSQL 点数別 | 並列ワーカー上限 0 → 2 | 16/16 | 16/16 |
| PostgreSQL 点数別 | 行に本文あり → 本文なし | 16/16 | 16/16 |
| MySQL 非公開 | 公開状態のみの索引 → 全表走査 | 16/16 | 16/16 |
| MySQL 非公開 | 全表走査 → 点数を含む索引 | 16/16 | 16/16 |
| MySQL 点数更新 | 公開状態のみの索引 → 点数を含む索引 | 0/16 | 1/16 |
| MySQL 版更新 | 公開状態のみの索引 → 点数を含む索引 | 7/16 | 5/16 |
| ClickHouse 公開 | ID 順 → 公開状態、ID 順 | 16/16 | 16/16 |
| ClickHouse ID 範囲 | ID 順 → 公開状態、ID 順 | 6/16 | 10/16 |

ClickHouse の ID 範囲では、変更後が短かったのは合計 16/32 回でした。同じ並び替えでも公開条件の 32/32 回と区別できます。処理時間の差の大きさはそれぞれの製品別資料を参照してください。
