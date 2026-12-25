# M29.7　記事 API の照合と別環境への復元

[検証一覧](README.md)・[構成](layout.md)・[サーバー](server.md)・[設計判断](../../adr/dbms/0028-article-server.md)・[正式採用条件](architecture.md#正式採用の判定方法)

通常版の共通操作は PostgreSQL 19.0 と応答・保存結果が一致しました。Mac から Ubuntu Server VM に 4,096 件を復元し、HTTP で全行一致を確認するまでの中央値は **43.923 ms** でした。バックアップ転送済み、VM と実行ファイルを準備済みの条件です。

## 比較した API

naxus-dbms の tests/integration/article_api.py は試験専用の HTTP アダプターです。Naxus の HTTP と PostgreSQL の利用例はありますが、確認した Process.args は引数取得用です。既存の標準入出力を使う別プロセスの制御、切断の注入、一時 PostgreSQL の管理を Python 試験側にまとめました。製品の変更経路、操作別 VSA、WAL 同期・公開・回収条件は維持しました。

- HTTP クライアントとハンドラーを要求ごとの socketpair で接続します。片側は通常版の article-client → Unix ソケット → article-server → 記事表、対照側は psql → 一時クラスタです。M27 のアプリ・DB・ポートや slug、タイトル、概要、版には依存しません。
- POST /articles/ の下に insert、get、search、update、delete を用意しました。JSON は引数、期待世代、読取専用指定の配列です。読取専用指定は試験の鍵・DB ロール選択用です。行は整数 ID、公開状態、点数、改訂番号、本文の 16 進表現です。get は ID の両端を同じにした検索で、不在は空配列です。search は下限、上限、公開状態（2 は両方）、最低点を受け取ります。
- PostgreSQL では表の token と seq を専用の 1 行に持ち、FOR UPDATE で照合し、変更と同一取引で seq を進めます。token は比較用に初期値を合わせます。行の改訂番号は入力値で、表の seq とは独立です。
- 200 ok は世代と行配列を返します。変更時は空配列です。409 failed は拒否・未送信、503 unknown は変更の成否を確認できない場合です。クライアント終了値 0、1、2 に対応し、変更の成功応答が手元で欠けた場合も結果不明とします。拒否理由は Naxus 側で細分できず、HTTP の分類はこの試験内に限定します。

### 検証結果

check_article_api.py で登録・取得・検索・更新・削除、非公開行、点数降順・同点 ID 昇順、両端と最低点を含む検索、空結果、512 バイトの全バイト値を照合しました。重複、不在更新・削除、ID 0、公開状態 2、97 点、513 バイト、読取権限での変更、旧世代は拒否されました。各変更後に両 API の全行・世代と、tx-view と PostgreSQL のバイナリ COPY を照合し、拒否前後の世代・全行も比較しました。

| 通常版の変更要求を中継した結果 | API | 再接続時の保存状態 |
|---|---|---|
| 中継が受信後、転送せず切断 | 結果不明 | seq 3、無変更 |
| サーバーの完全な成功応答を確認後に破棄 | 結果不明 | 再起動後に seq 4、1 回分だけ反映 |
| 同じ期待世代の要求を明示的に再送 | 失敗 | seq 4 のまま。別更新で seq 5 に進めた後の再送も拒否 |

自動再送しません。障害注入は Naxus 側です。PostgreSQL 側には実際に反映された変更を 1 回適用して照合しました。別の書き手が同じ内容を保存する場合、再取得した値と世代から要求者を特定できません。永続的な要求履歴や履歴をまたぐ一度限りの実行保証はありません。

## 取得と復元の手順

所有者専用の環境で通常版 article-load の単一表（NXA2 / NXA3）を扱います。実行例の変数には絶対パスを使います。ARCHIVE は新規ファイル、DEST は存在しないパスです。信頼できる経路で ARCHIVE だけを復元先へ移します。

```sh
# 取得元の naxus-dbms
.work/layout312/bin/python -B -m tools.backup.articles backup "$SOURCE" "$ARCHIVE"
# 復元先の naxus-dbms
python3 -B -m tools.backup.articles restore "$ARCHIVE" "$DEST"
```

1. tx-view の復旧・世代固定時を整合点とします。同一セッションの ready から token と seq を、操作 3 から主キー順の全行を取得します。世代固定中は nodes の共有ロックが旧世代を保護します。受付停止だけでは処理中の子や直接の書き手を排除できないため、物理ファイルの個別コピーを避けました。排他取得に失敗したら取得を中止します。
2. NAB1、元世代、長さ、バイナリ COPY の先頭に全体の SHA-256 を付け、0600 で排他的に作成してファイルを fsync します。鍵、ソケット、元 WAL は含めません。検査値は偶発破損の検出用です。暗号化・真正性保証、親ディレクトリ同期を含む電源断耐性は未検証です。
3. 復元先で検査値と長さを確認し、専用ディレクトリを 0700 で新設します。loading に article-load で全行を取り込み、索引を再構築します。tx-view の全行バイト一致、新 token、seq 0 を確認して table へ改名します。終了失敗時は公開せず、新しい復元先を使います。
4. 元表への書き込みを止めて切替先を確認し、DEST/table で新たな読取鍵と変更鍵（各 32 バイト）を標準入力から渡して起動します。利用側は再接続し、再取得した世代で新規操作を開始します。旧要求の世代だけを置き換えて再送しません。自動切替や元表との同期はありません。

取得試験では NXA2 の ready 後、走査前に通常版 API から更新を確定させ、復元結果が旧世代の全行と一致しました。測定では NXA3 の seq 1 で取得し、元表を seq 2 に進めました。VM に元表のファイル・鍵・ソケットを共有せず、合成データから期待値を独立に生成しました。全行の件数・順序・本文、公開索引の検索結果と実行計画が一致しました。新鍵でも元 token の seq 0 と 1 の要求は拒否されました。新世代で更新し、再起動後の全行・公開検索・重複拒否も確認しました。

Mac では旧読取鍵・変更鍵での拒否、バックアップの欠損、末尾切断、1 バイト破損、再取込後の検証前 SIGKILL、元表・途中停止先・既存バックアップへの上書き拒否を確認しました。停止後は loading だけが残り、正常なバックアップを再利用できました。

## 復旧時間

macOS 27.3.1 arm64、Python 3.12.16、QEMU HVF の Ubuntu Server 24.04 arm64（Linux 6.8.0-155、4 vCPU、8 GiB、Python 3.12.3）。通常版 Release、各回 4,096 行、取得ファイル 622,543 バイトです。単調時計 monotonic_ns を各環境内で使いました。単位は ms です。

| 回 | Mac 取得 | SSH 転送 | 検査・再構築・公開 | 受付開始 | API 全行照合 | 復旧合計 |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 4.032 | 69.971 | 7.593 | 5.541 | 30.585 | 43.720 |
| 2 | 3.936 | 71.803 | 8.057 | 5.540 | 34.672 | 48.269 |
| 3 | 4.233 | 73.980 | 8.132 | 5.362 | 30.429 | 43.923 |

復旧合計は VM 内でファイルを読み始める直前から最初の HTTP 全行応答の一致確認までです。受付開始はソケット出現のポーリングを含みます。元 WAL の再生は不要で、新表の初期オープン・復旧処理は検証用 tx-view と初回要求に含まれます。転送には SSH 接続と書込みを含みます。取得、転送、VM 起動、ビルド、期待値作成、後続の索引・再起動試験は合計外です。追加の並行更新試験を入れる前の予備測定は 44.246、44.048、43.533 ms でした。

同一物理ホスト上の VM で、小規模なメモリ一括処理を測定しました。別物理機、冷キャッシュ、大容量、任意時点復旧、災害時の切替時間は未検証です。取得時点以降の変更は含まれません。公開用認証・行権限も対象外です。M29.5 の追加性能検証は休止を継続し、PostgreSQL 同等以上の正式採用条件は維持します。常駐化試験の方式は採用していません。

## 再現

[配置と前提](layout.md)に従い、固定 SDK、Python 3.12、pg_config、Xcode Command Line Tools を用意します。VM は naxus-dbms README の Ubuntu 手順で create と setup を済ませた停止中の専用環境を使います。以下は naxus-dbms 直下で実行します。

```sh
set -e
py=.work/layout312/bin/python
"$py" -B -m tools.build.build .work/sdk
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.integration.check_article_api
"$py" -B -m tests.integration.check_articles
"$py" -B -m tests.server.check_server
"$py" -B -m tests.concurrency.check_transactions
"$py" -B -m tests.regression.check_article_index
"$py" -B -m tests.recovery.check_tree_wal .work/sdk
sh tools/build/ubuntu-vm.sh start
trap 'sh tools/build/ubuntu-vm.sh stop' EXIT
"$py" -B -m tests.integration.restore_vm
```

上記の配置検査、新規試験、既存の Debug・Release 回帰は通過しました。restore_vm は専用の一時領域で同じ SDK の IR とランタイムから Linux 版をビルドし、取得・転送・復元を 3 回実行します。試験で作成した VM 内の一時領域は終了時に削除します。
