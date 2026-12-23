# PostgreSQL で行幅と並列集計を分けて調べる

[調査の要点](README.md)・[共通測定](measurements.md)・[追試手順](reproduce.md)

PostgreSQL 19.0 の基準表はヒープが 58,515,456 バイト、索引合計が 2,973,696 バイトです。`avg(pg_column_size(行))` は 556 バイトでした。1 ブロックは 8,192 バイトで、ヒープ本体は 7,143 ブロックです。点数別集計で返すのは 97 組ですが、その入力を取得するために本文を含む行のページをたどります。

## 少数件と多数件の経路

[B-tree](https://www.postgresql.org/docs/19/btree.html) の葉からヒープ上の行位置を得ます。[ページ](https://www.postgresql.org/docs/19/storage-page-layout.html)内では行の位置を示す項目と行本体が分かれています。通常の索引走査ではヒープで可視性や必要な値を確認します。索引に必要な値をすべて含めても、[索引のみの走査](https://www.postgresql.org/docs/19/indexes-index-only-scans.html)でヒープ参照を省けるかはページの可視性マップにも依存します。

試行 B の永続表で、共通の計時とは別に `EXPLAIN (ANALYZE, TIMING OFF, BUFFERS, FORMAT JSON)` を取得しました。件数は集計の直前の走査、バッファーは計画の最上位の値です。

| 条件 | 経路 | 推定件数 | 実件数 | 共有ヒット | 共有読み込み |
|---|---|---:|---:|---:|---:|
| ID 範囲 | Index Scan | 924 | 1,000 | 77 | 0 |
| 公開 | Index Scan | 90 | 100 | 102 | 0 |
| 非公開 | Seq Scan | 99,910 | 99,900 | 360 | 6,783 |

公開行は 1,000 件ごとに散っています。連続した 1,000 件の方が、点在する 100 件より少ないバッファー参照で済みました。非公開では 100 件を除く全行が該当し、全 7,143 ブロックを調べました。共有読み込みには OS キャッシュからの読み込みも含まれ得ます。親ノードの値に子の値を足すと二重計上します。[EXPLAIN の読み方](https://www.postgresql.org/docs/19/using-explain.html)・[推定に用いる統計](https://www.postgresql.org/docs/19/planner-stats.html)・[索引走査の実装](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeIndexscan.c#L135)・[順次走査の実装](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeSeqscan.c#L90)

## 10 万件を 97 組にまとめる

実行計画で並列ワーカー 2 個の起動を確認しました。リーダーを含む 3 実行分の部分集計は平均 97 行ずつです。各部分をソートし、`Gather Merge` に合計 291 行を渡し、最終集計で 97 行に戻しています。行数は各段階で異なります。[並列計画](https://www.postgresql.org/docs/19/parallel-plans.html)・[集計状態の遷移と結合](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeAgg.c)

同じ永続表で `max_parallel_workers_per_gather` だけを 0 と 2 に変更しました。接続済みクライアントで結果をすべて取得するまでを測り、各条件で 4 回予熱、16 回測定を 2 ブロック行いました。

| 上限 | 実行計画の主要部分 | 中央値（ms） |
|---:|---|---:|
| 0 | 順次走査 → ハッシュ集計 → ソート | 14.80604 / 15.36592 |
| 2 | 並列順次走査 → 部分ハッシュ集計 → ソート → Gather Merge → 最終集計 | 7.68879 / 7.56877 |

並列計画では時間が 48.1% / 50.7% 短縮しました。各コンテナの CPU 上限は 2 個相当です。プロセス数と物理コア数は異なり、計画確認時に起動したワーカー数が全反復で保証されるわけでもありません。

## 数値だけを使うなら、同じ行に置いた本文はいくらかかるか

本文を含む 5 列の一時表と、本文だけを外した 4 列の一時表を ID 順に作りました。両方で `ANALYZE` を実施し、`temp_buffers=128MB`、並列ワーカー上限 0 としました。SQL はどちらも点数・公開状態・ID のみを使い、順次走査、ハッシュ集計、ソートの順です。

| 一時表 | ヒープのバイト数 | ローカルヒット / 読み込み | 中央値（ms） |
|---|---:|---:|---:|
| 本文 512 バイトあり | 58,720,256 | 7,168 / 0 | 9.03431 / 9.14992 |
| 本文なし | 4,718,592 | 576 / 0 | 6.70252 / 6.75429 |

ページは約 92% 減り、時間は 25.8% / 26.2% 減りました。ページを減らしても 10 万行の処理と 97 組への集計は残ります。本文を別の場所に保持した場合の取り出し、結合、更新、整合性維持の費用は測っていません。長い値は [TOAST](https://www.postgresql.org/docs/19/storage-toast.html) で圧縮・行外保存の対象になり得るため、本文長とヒープの大きさが常に比例するとは限りません。

## 更新で見落とせないこと

[MVCC](https://www.postgresql.org/docs/19/mvcc-intro.html) では更新前後の行版を使って各読み手に見せる行を決めます。通常の B-tree が参照する列を変えず、同じヒープページに空きがあるなどの条件で [HOT](https://www.postgresql.org/docs/19/storage-hot.html) を利用できれば、新しい索引項目を作る費用を省けます。不要になった行版の再利用には [VACUUM](https://www.postgresql.org/docs/19/routine-vacuuming.html) などの処理が関わります。復旧にはデータページに先行して変更を記録する [WAL](https://www.postgresql.org/docs/19/wal-intro.html) を使います。

共通試験で更新したのは索引外の版です。HOT の実施回数、WAL 量、VACUUM 負荷は記録していません。読み取りの改善を狙って索引に点数を持たせる場合には、点数更新と版更新を分けて確認する必要があります。[MySQL での実測](mysql.md)はこの比較の一例です。
