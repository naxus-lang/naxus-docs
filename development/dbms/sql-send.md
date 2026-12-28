# M29.10.2.5　サーバーSQLで応答の長さと本文をまとめて送る試作

2026年12月28日、macOS arm64。**2案とも取り下げました。** 送信の時間は短くなりましたが、主キー検索で規模と指標をまたいで安定した効果を確認できませんでした。この時点では試作前の[全操作の比較](sql-before-resume-read-p99.md)と[4指標の原票](sql-header-speed.csv)を維持しました。

## 主キー検索での差

[直前の全体測定](sql-header.md)で、初期4,096行の主キー検索はサーバーSQLが43,249.75件/秒、p50 / p95 / p99 が22.60 / 27.06 / 31.71 µs、PostgreSQL 19.0 が125,080.88件/秒、7.67 / 9.67 / 10.58 µs です。サーバーSQLは Python で SQL 本文の送信開始から応答受信まで、PostgreSQL は C で準備済み文の実行を計時します。2案の比較はサーバーSQLだけの交互測定です。PostgreSQL の同じ送信区間は計時していません。

各案と変更前の順序を交互にして、17操作、初期256・4,096行、各8巡、予熱16件、計測256件で比較しました。計278,528件で中断・欠測0件です。[全操作](sql-send-pairs.csv)・[各巡](sql-send-pair-rounds.csv)・[中断記録](sql-send-interruptions.csv)

| 試作 | 初期行数 | 指標 | 変更前 | 変更後 | 変化率 % | 改善した巡数 |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| vector | 4,096 | ops_s | 44,893.86 | 44,448.38 | -0.99 | 5/8 |
| vector | 4,096 | p50_us | 21.65 | 21.98 | 1.54 | 4/8 |
| vector | 4,096 | p95_us | 25.83 | 26.46 | 2.42 | 3/8 |
| vector | 4,096 | p99_us | 31.71 | 31.90 | 0.59 | 4/8 |
| vector | 256 | ops_s | 45,896.34 | 45,101.89 | -1.73 | 1/8 |
| vector | 256 | p50_us | 21.44 | 21.79 | 1.65 | 2/8 |
| vector | 256 | p95_us | 24.98 | 26.58 | 6.42 | 1/8 |
| vector | 256 | p99_us | 29.04 | 30.71 | 5.74 | 1/8 |
| joined | 4,096 | ops_s | 44,082.19 | 43,598.41 | -1.10 | 5/8 |
| joined | 4,096 | p50_us | 22.25 | 22.50 | 1.13 | 4/8 |
| joined | 4,096 | p95_us | 26.54 | 25.94 | -2.28 | 5/8 |
| joined | 4,096 | p99_us | 32.31 | 29.00 | -10.25 | 5/8 |
| joined | 256 | ops_s | 44,507.13 | 44,361.97 | -0.33 | 6/8 |
| joined | 256 | p50_us | 22.21 | 22.08 | -0.57 | 5/8 |
| joined | 256 | p95_us | 26.02 | 26.81 | 3.04 | 4/8 |
| joined | 256 | p99_us | 29.04 | 31.17 | 7.32 | 4/8 |

ops_s は成功件数毎秒です。時間は µs です。改善は成功件数毎秒では増加、時間では短縮を指します。vector と joined はどちらも同じ変更前との比較です。

## 送信区間の切り分け

同じ DB に対する同一接続の主キー検索で、通常は4バイトの長さと本文にそれぞれ1回ずつ書込みを行っていました。送信を変えた範囲は、通常の v5、明示取引の外の SELECT 成功応答だけです。vector は writev で2領域を渡し、短い送信の後は未送信部分だけを従来の transfer で送ります。joined は最大65,540バイトの局所領域に長さと本文を複写し、transfer を1度呼びました。ソケットの送信期限設定は維持しました。遅い受信相手との実待ち時間の一致は未検証です。

計器を加えた別ビルドの4,096行、各8巡、予熱を除く各2,048件の算術平均です。送信は最初の書込呼出しから最後の書込完了まで、全体はクライアントでの送信開始から受信完了までです。受信と送信は重なるため、差分をそのまま全体から引くことはできません。通常版の p50・p95・p99 と分けて判定しました。

| 診断 | 書込回数 | 送信 µs | 全体 µs |
| --- | ---: | ---: | ---: |
| 初期確認 | 2 | 1.008 | 30.686 |
| vector の変更前 | 2 | 0.955 | 28.856 |
| vector | 1 | 0.735 | 29.105 |
| joined の変更前 | 2 | 0.966 | 29.757 |
| joined | 1 | 0.635 | 29.226 |

各巡の時間は µs、個別の時間は ns、bytes は本文長、writes は実際の書込呼出し数です。[初期の各巡](sql-send-initial-rounds.csv)・[個別](sql-send-initial-samples.csv)・[vector の各巡](sql-send-meter-vector-rounds.csv)・[個別](sql-send-meter-vector-samples.csv)・[joined の各巡](sql-send-meter-joined-rounds.csv)・[個別](sql-send-meter-joined-samples.csv)

vector の最初の区間診断では、送信を変えていない準備用の書込み文にも計器が記録を要求したため、計測前に応答の欠落で停止しました。該当要求は再送せず、計器を修正して別の試験 DB で開始しました。通常版の交互測定への混入はありません。

## 試験と原状確認

- 各案で長さと本文の全バイトを旧版と比較し、デバッグ版・リリース版で計24件ずつ一致しました。特殊文字の ID、0件、索引、型、エラー、明示取引と取消、元 DB の照合を含みます。[vector](sql-send-wire-vector.csv)・[joined](sql-send-wire-joined.csv)・[復元後](sql-send-wire-restored.csv)
- 各試作で短い送信、EINTR、0バイト、EPIPE、EAGAIN、EIO、異常後の再送禁止、本文65,536 / 65,537バイト、所有権を試験しました。通常出力・上限、世代固定、復旧、結果不明の回帰試験も実行しました。試作用の単体試験は専用作業領域に保管しています。
- 認証、CLI 要求、隔離実行、組み込み、確定、結果不明の処理は変更していません。取り下げ時は対象を試作ファイルと照合してから戻しました。全427入力と再ビルドしたデバッグ版・リリース版が直前の全体測定と一致しました。Release の SHA-256 は `9e3a323a2a4b2f02365cd8f6006518937ad504d025bb57f2c34d50b781cab049` です。同じ条件の[全82工程の試験](sql-regression.md)と全体測定を再利用し、復元後は受信・作業領域の単体試験とフレーム比較を実施しました。

## 再現方法

DBMS の専用環境に各版の入力と実行ファイルを保管しました。通常の交互測定は各試作の current に一致する入力で、固定 SDK、未使用の出力先、独立した試験 DB を使用します。各案を着手前と比べます。

~~~sh
d=.work/sql-opt24
mise run benchmark -- "$d/vector" --server-only --previous .work/sql-opt23/full
mise run benchmark -- "$d/joined" --server-only --previous .work/sql-opt23/full
~~~

次は保存済み原票の検算です。区間診断の再現は未使用の出力名に変更して `--verify` を外します。生の応答の比較には各対象版でビルド後に `wire.py` と版名を指定します。

~~~sh
export PYTHONPATH=.
p=.work/layout312/bin/python
d=.work/sql-opt24
"$p" -B "$d/check.py" vector joined
"$p" -B "$d/send.py" previous previous initial --verify
"$p" -B "$d/readsend.py" previous vector meter-vector --verify
"$p" -B "$d/readsend.py" previous joined meter-joined --verify
"$p" -B "$d/verify-send.py" initial vector joined
~~~
