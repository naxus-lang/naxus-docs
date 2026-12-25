# macOS と Ubuntu Server での多段索引・WAL と PostgreSQL の比較

2026-12-25　[検証一覧](README.md)・[同期の重なりと長時間試験](sync.md)・[前回の I/O 単体試験](reserve.md)・[方式の判断](architecture.md)・[世代管理の提案](../../adr/dbms/0020-elastic-wal.md)

**取引の p99 が PostgreSQL より短かったのは、macOS で 9 条件中 9 条件、Ubuntu Server で 9 条件中 7 条件でした。** Ubuntu の 100 万件と 1,000 万件の挿入が未達です。1,000 万件の更新では p99 が短くても 1 件だけ 778.937 ms かかりました。PostgreSQL と同等以上を安定して満たすという条件には届かず、正式採用は保留します。

## 取引の p99

1 取引 1,000 件、単位は ms です。各操作の 100 標本を短い順に並べた 99 番目を比較します。初期件数は挿入前の行数です。

| 初期件数 | 操作 | Mac Naxus | Mac PostgreSQL | Ubuntu Naxus | Ubuntu PostgreSQL |
|---:|---|---:|---:|---:|---:|
| 10 万 | 挿入 | 6.752 | 9.682 | 8.509 | 8.964 |
| 10 万 | 更新 | 4.661 | 26.615 | 6.185 | 27.445 |
| 10 万 | 削除 | 3.567 | 10.311 | 4.947 | 8.549 |
| 100 万 | 挿入 | 10.612 | 15.673 | 15.103 | 14.811 |
| 100 万 | 更新 | 3.942 | 28.172 | 13.347 | 27.700 |
| 100 万 | 削除 | 3.992 | 12.780 | 10.919 | 19.089 |
| 1,000 万 | 挿入 | 9.169 | 11.232 | 25.262 | 21.747 |
| 1,000 万 | 更新 | 62.863 | 336.239 | 24.612 | 166.615 |
| 1,000 万 | 削除 | 31.402 | 947.634 | 20.643 | 693.192 |

中央値は両環境とも全 9 条件で Naxus の方が短く、p95 は Mac で 9 条件、Ubuntu で 8 条件、最大値は Mac で 9 条件、Ubuntu で 6 条件で短くなりました。2 巡での観測結果であり、特に 100 万件の挿入の 0.292 ms 差について、恒常的な優劣は判断できません。

## 遅い取引の内訳

### Ubuntu の挿入

| 初期件数 | Naxus p99 | 同じ取引の WAL 追記 | WAL 同期 | PostgreSQL p99 との差 |
|---:|---:|---:|---:|---:|
| 100 万 | 15.103 | 0.081 | 11.727 | +0.292 |
| 1,000 万 | 25.262 | 0.081 | 19.072 | +3.515 |

どちらも取引の 75% 以上を WAL 同期に費やし、バックグラウンドのデータファイル同期とも重なっていました。1,000 万件の挿入中央値は Naxus 10.152 ms、PostgreSQL 14.661 ms で、p99 とは順序が逆でした。

### 1,000 万件の更新と削除

- Ubuntu の更新の最大は Naxus 778.937 ms、PostgreSQL 174.808 ms です。Naxus の第 2 巡 42 回目は、前景 CPU 5.484 ms、WAL 追記 0.228 ms、WAL 同期 773.533 ms でした。データファイルの同期 770.876 ms のうち 764.817 ms が取引に重なりました。最大の 1 件は p99 に表れません。
- Mac の更新の最大は Naxus 183.482 ms、PostgreSQL 373.806 ms です。Naxus の第 2 巡 40 回目では書き戻しの完了待ちが 153.749 ms を占めました。p99 の取引では入力 23.093 ms、WAL 同期 36.660 ms が主な待ちです。この両取引に同じ 1,439.462 ms のデータファイル同期が重なっていました。
- 削除の最大は Mac で Naxus 31.507 ms、PostgreSQL 1,163.253 ms、Ubuntu で Naxus 21.500 ms、PostgreSQL 767.011 ms でした。PostgreSQL の内部工程は分割計時していません。これらの値を通常時の性能倍率として扱えません。

今回の全規模で Naxus の WAL 追記自体は Mac で最長 12.375 ms、Ubuntu で最長 4.268 ms です。以前の約 500 ms の追記停滞は再現していません。今回の同期の重複は因果関係を確定するものではありません。次の切り分けでは、同じ変更列で書き戻しの開始時刻を変え、WAL 同期、世代切替待ち、最終保存時間の変化を確認します。

## 実行環境

| 項目 | macOS | Ubuntu Server |
|---|---|---|
| OS | 27.3.1、Darwin 27.3.0 | 24.04.5 LTS、Linux 6.8.0-155-generic |
| 実行先 | Apple M4、16 GiB | 同じ Mac 上の QEMU 11.1.4、HVF、4 vCPU、8 GiB、スワップなし |
| データの置き場所 | APFS | ゲスト内の ext4、virtio、64 GiB の qcow2 差分ディスク、cache=none |
| コンパイラ | Apple clang 21 | Ubuntu clang 18.1.3 |
| Python | 3.12.16 | 3.12.3 |
| PostgreSQL | Homebrew 19.0 | 19.0 をゲストでソースからビルド |

Ubuntu では DBMS 本体も PostgreSQL もゲストで動作させました。コンテナや Mac の共有ディレクトリは使用していません。ホストの物理ストレージは共通です。ゲストからの同期は仮想ディスクを通り、メモリ量、キャッシュ、ビルド環境も異なります。OS 単独の優劣や物理 Linux サーバーの性能は判定できません。

### Linux 対応の範囲

- 対象は naxus-dbms の統合エンジンです。Mac の自己ホスト SDK 0.1.0-alpha.2 で Naxus から生成した LLVM IR と同じ SDK の C ランタイムを転送し、Ubuntu で arm64 Linux 用の ELF を作りました。測定用 IR の SHA-256 は両側とも `22cb6dcb85d6018bb7cf99d06621f7a64032b84e2926015014e41a6faf68066c` でした。Ubuntu 上だけで Naxus のソースから自己ビルドする工程は未検証です。
- Linux は単調時計とスレッド CPU 時計、/proc/self/io、並列読み込みの pthread、旧形式からの移行時の copy_file_range、WAL 確保の fallocate を使用します。プロセスの I/O カウンターは OS ごとに定義が異なります。
- 挿入・更新・削除の専用処理、NWR5 形式、同期と公開の順序は共通です。両環境の測定で WAL の事前確保は無効、索引キャッシュ上限は 64 MiB、書き戻し単位は最大 512 KiB、速度上限は 2,048 MiB/s です。

## 測定方法

初期データは 8 B の偶数キーと 512 B の本文です。挿入には奇数キー、更新・削除には既存キーを使い、各操作内で重複しないよう全域から選びます。各試行は新しい保存先で初期構築し、挿入、更新、削除を順に各 50 取引実行します。規模ごとに第 1 巡は Naxus、PostgreSQL、第 2 巡は逆順です。Ubuntu 側の測定と Mac 側の測定を順番に実行します。

両者とも生成済みのバイナリ COPY 入力を読み、コミットの同期までを含む内部時間を測定します。通信、データ生成、初期構築、最後のチェックポイント、再起動、全件検査は取引の時間から除きます。[前回](reserve.md)の外部スレッドによる追加のファイル読み込みは、今回は両環境とも無効です。

PostgreSQL は fsync、synchronous_commit、full_page_writes、I/O 計時を有効にし、wal_sync_method は fsync、shared_buffers は 256 MiB、並列実行、自動 VACUUM、JIT は無効です。取引ごとに psql を起動してサーバーログの時間を使います。更新・削除は補助表への COPY と SQL を含み、補助表の初期化を除きます。Naxus は常駐プロセスの専用命令です。要求間隔、SQL 処理、機能の範囲には差があります。PostgreSQL 全体と同等の機能や耐障害性を示す比較ではありません。

## 記録と検証

[中央値・p95・p99・最大値](platform-times.csv)・[全取引と内訳](platform-events.csv)・[巡別の容量・時間・入力のハッシュ](platform-runs.csv)

Darwin は Mac、Linux は Ubuntu、elastic は Naxus、pg-burst は PostgreSQL です。各巡の digest は同じ乱数種から測定外で再生成した 150 取引の COPY ストリームの SHA-256 です。各取引の CPU 時間と個別工程の経過時間は重なるため加算できません。空欄は計測対象外です。

全 24 試行、3,600 取引を集計しました。両環境・両エンジンで規模と巡が同じ入力のハッシュが一致し、再起動後に全件をキー順に読み出して期待するバイト列と照合しました。Naxus の data_sync_ms はその取引に重なったデータファイル同期の最長時間、overlap_ms は重なった区間の合計です。

両環境とも Debug・Release で不正入力、範囲検索、ランダムな変更、索引キャッシュ、再生、保存中のプロセス強制終了を試験しました。既存 WAL 試験は各構成で 46 回の強制終了を通過しました。Linux ではさらに各構成で削除処理中の 3 箇所での強制終了、事前確保後の論理長 0、確保失敗時の通常追記も確認しました。物理的な電源断は試験していません。

## 再実行手順

naxus-dbms 直下で、Apple Silicon 用の SDK、Python 環境、Homebrew の QEMU と PostgreSQL 19.0 を用意します。VM は .work/ubuntu に保存されます。公式 Ubuntu noble の ARM64 クラウドイメージを使い、SHA256SUMS と照合します。今回のイメージの SHA-256 は `988fa609ca9078ab9374d7574adb0c86ff108340a1afd24e1131018dcf9fb6c5` です。配布元の current は更新されます。

```sh
# 初回だけ create と setup を実行
sh tools/build/ubuntu-vm.sh create
sh tools/build/ubuntu-vm.sh start
sh tools/build/ubuntu-vm.sh setup
sh tools/build/ubuntu-vm.sh build
sh tools/build/ubuntu-vm.sh test
sh tools/build/ubuntu-vm.sh measure
sh tools/build/ubuntu-vm.sh stop
py=.work/layout312/bin/python
"$py" -B -m benchmarks.workloads.platform_probe measure
"$py" -B -m benchmarks.workloads.platform_probe report
```

Ubuntu での測定後に JSON を Mac の out/platform へ転送します。両環境分が揃ったら、集計時に試行数・入力のハッシュ・再起動後の状態を確認し、out/reports に CSV を出力します。

測定後に停止した VM は `sh tools/build/ubuntu-vm.sh start` で再利用できます。空き領域の回収には停止中に `sh tools/build/ubuntu-vm.sh trim` を使います。今回の差分ディスクの実占有量は約 57 GiB から約 1.7 GiB に減り、qemu-img check でエラーはありませんでした。
