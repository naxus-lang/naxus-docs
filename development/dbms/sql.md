# M29.9.7　SQL の通常実行と隔離実行

[4件取消の通知と検証](sql-rollback-wait.md)に、世代の再検査、成功応答、受領の条件、4件一括確定と単独更新への影響、[3方式の直近値と測定版](sql-rollback-wait-score.csv)を記録しました。

[単独更新の元行取得と再束縛](sql-update-wait.md)に、適用条件、共有受領の撤回、単独更新と取引の比較、[各方式の直近の値と測定版](sql-update-wait-score.csv)を記録しました。

[取引中の入力待ちと応答](sql-point-wait.md)に、4件一括確定の4組の変更と WAL 事前確保の撤回、4件取消と単独更新への影響を記録しました。

[取引中の主キーの応答](sql-point-return.md)に、4件一括確定の4組の変更前後、親子の CPU、p99 の悪化と4件取消・単独更新への影響を記録しました。

[取引の内部通信](sql-writer-frames.md)に、4件一括確定の各要求の内訳と3組の前後比較、4件取消の切り分けと単独更新・挿入・削除の結果を記録しました。

[取引の計測クライアント](sql-transaction-client.md)に、4件一括確定と取消の計時範囲、応答の検査、メモリ回収の診断と同一条件での実測を記録しました。

[明示取引の主キー取得](sql-transaction-edits.md)に、4件一括確定で試した4組と各巡の結果、4件取消と単独更新への影響、両規模の p99 の未達を記録しました。

2026年12月28日、[4件一括確定の並行同期を検証](sql-write-overlap.md)しました。p99 は256行で425.79→276.71 µs、PostgreSQL 138.73 µs、4,096行で249.23→295.40 µs、PostgreSQL 116.63 µs でした。4,096行の置換は短縮できず、3件とも撤回しました。作業版の変更はありません。

[明示取引の4件取消](sql-transaction-io.md)に、次の取引でも使える定義の条件、取引中の送受信、3組の結果と単独更新・一括確定の未達を記録しました。

[読取子の診断と要求・応答](sql-read-dispatch.md)に、3件ずつ5組の検証と撤回した2案、二次索引の p99 悪化と4件取消の短縮を記録しました。

[二次索引の読取](sql-index-pages.md)で先頭の索引の CRC と最後の主キー取得に既存のページ枠を利用します。結合の ON で評価に失敗しても、同じ出力区間にある未確認の終端と解除通知を検査します。

[結合での主キー取得](sql-join-points.md)では、左の行が固定長なら1回の内部要求で右の行まで読み取れます。両方の世代は同じです。左が可変長なら左を読み切った後、同じ世代で右を検索します。

[二次索引の等値検索](sql-index-follow.md)では、索引が1件に一致した場合に限り、同じ読取子で主キーを続けて取得できます。接続側は索引結果、主キー、行の索引値、世代、固定解除を照合してから返します。複数件は照合したすべての主キーを順に取得します。

[集約の待ち時間と小計](sql-reader-wait.md)では、直接列の SUM または AVG が1個だけ残り、集約値に十分な余裕があるとき、最大256行ごとに NULL を除いた件数と小計を求めます。各行の期限と256行ごとの切断検査、上限付近の逐次検査を維持します。

[集約と主キーの区間検査](sql-scan-bounds.md)では、範囲の幅を先に求め、受信した各行でキーを確認します。逆転区間は通常の検査に渡し、使用列や問合せが変われば行の長さと COPY の幅を一緒に破棄します。期限と切断確認の順序は維持します。

[主キー検索と16件範囲](sql-range-parameters.md)で、認証済みの同一接続が単表の主キー条件の整数だけを変えた場合に、読取子の世代検査・取得と接続側の解析・束縛を重ねます。全要求で計画を作り直し、実際の取得要求の全バイトが一致してから行を使います。式の残りがある場合は従来どおり評価します。

[16件範囲の分離値と結果行](sql-range-values.md)では、サーバーSQLで毎回世代を固定した後、既存のページ枠から分離値を読み、値ごとの CRC を確認します。INTEGER・BOOLEAN・NULL の行は長さを計算し、応答全体で再度上限を確認します。結果の配列確保・値の生成・追加に失敗した場合は処理を中断し、部分的な行を成功として返しません。

[主キー範囲の取得と集約](sql-aggregate-range.md)では、木の上限取得と保存枠の探索を整理しました。サーバー v5 は直前と同一の SQL 本文を参照できる場合も、要求 ID・権限・期限・計画・範囲・最新世代を毎回検査します。読取子への先行送信後は列・行の配列を小さく確保し、必要に応じて拡張します。初期確保に失敗した場合は入出力を閉じて子を回収し、接続を終了し、再送しません。

[集約で1列の値を取得する処理](sql-aggregate-scalar.md)では、macOS のサーバーSQLで通常の読取り期限だけが有効なとき、各行で従来と同じ時計を直接読みます。隔離・取引の期限がある場合の優先順、列の検査と期限切れの判定順は維持します。

[集約と範囲読取りの変更](sql-aggregate-pages.md)で、最終の範囲要求に対する応答待ちに行の配置と先頭の配列を準備します。木のフッターは検査値を引き継ぎます。同一世代で全行を検査済みの葉は、親と一致する先頭キーと末尾が指定範囲内で、前の葉との順序を確認できた場合に二分探索を省けます。直接列の SUM・AVG は加算の余裕がある区間に限り、非 NULL 件数に応じて最大256行の小計の符号を一度に補正します。

単表の直接列の SUM・AVG で、ほかに行ごとの計算が残らない場合は、切断確認の間隔である最大256行について合計・件数・行数の余裕を調べます。余裕がなければ各行で従来の順番に検査します。各行の期限確認と、正常終端でのみ状態を反映する条件は同じです。[適用条件と境界試験](sql-sum-window.md)

サーバーSQLは1要求の長さどおりに読み、後続の要求をソケットに残します。平坦な ASCII の v5 execute を直接解読できる場合にも、SQL の構文、権限、世代の照合を毎回行います。それ以外は従来の厳密な JSON 処理に渡します。[切断時の確定結果と実測](sql-frame-read.md)

サーバーSQLの読取専用の子は、同じ接続で直前に成功した最後の主キー範囲と SQL 本文が一致する場合に範囲要求を先に受け取れます。毎回の再計画と全範囲の照合、世代の再確認、固定と解除を経てから応答します。単表の直接列の SUM・AVG は、ほかに行ごとの計算が残らなければ、全行の正常な読取り後に集約状態に反映します。[条件・実測・競合試験](sql-range-overlap.md)

サーバーSQLで再利用する読取子が最後の主キー範囲を送るときは、先頭2 KiBを先に送り、16 KiBの位置で通常の送信単位に戻します。初回の受信後に行を処理できます。成功応答には範囲終端と世代の固定解除の確認が必要です。エラー時に検査する1 MiBの区切りは維持します。[初回の受信待ちと検証](sql-range-prefix.md)

サーバーSQLと組み込みSQLの主キー範囲走査で、結合・WHERE・GROUP BY がなく集約がある場合は、処理する集約を走査開始時に特定します。初期値が0の COUNT(*) は走査に成功してから件数を反映します。集約に直接渡す列と集約状態の位置を束縛時に決め、残りの集約を元の順番で評価します。サーバーSQLの全主キー範囲では受信済みの行で COPY の長さ・表ID・配置・全列の NULL 情報をまとめて照合します。[変更前後と関連試験](sql-leaf-stop.md)使用列の読取位置を走査中に再利用し、期限と切断の確認、上下限、行形式と NULL の検査を維持します。[集約走査の検証と簡易測定](sql-aggregate-scan.md)

macOS のサーバーSQLでは、v5 の明示取引外の通常の SELECT で、スリープ中も進む時計の目盛りに5分の期限を換算します。再計画時も時計と期限を引き継ぎ、毎行検査します。時刻の補正が入ると、以前と期限の瞬間がずれる可能性があります。書込、明示取引、隔離実行、EXPLAIN、組み込みSQLの時計は同じです。結合のない主キー範囲走査では、両 SQL 方式とも行の上下限、配置と全長を検査し、NULL 情報が全て0なら必要な列だけを読み取れます。切断を調べる行と NULL を含む行では全列を検査します。[診断と試験](sql-read-clock.md)・[全方式と PostgreSQL の4指標](sql-read-clock-speed.csv)

v5 で明示取引外の通常の SELECT を扱う読取子は、同じ世代で検索開始位置から葉の末尾まで、または葉の先頭から検索上限まで検査した行を、索引用の予算内で最大64枚保持します。世代とファイルを確認し、下限から求めた葉内の開始位置が同じで、上限が最後に採用したキー以上で、途中で止まった場合は次のキーより小さいことを確認します。葉間の順序と、葉と保存した行の CRC も検査します。保存した行の CRC には開始・終了の位置を含めます。再利用時は分離値を媒体から再読しません。条件評価と集約は毎回実行します。集約の引数が列なら保存した列から直接取り出す処理は、組み込みSQLでも共通です。[開始位置と CRC の検査](sql-leaf-start.md)・[集約の簡易測定](sql-leaf-start-quick.csv)・[葉全体だけを再利用した時点](sql-leaf-cache.md)

サーバーSQLの256行で「該当なし」の p50 が増えたため、[キーの順序と CPU 時間の変動](sql-repeat-absent.md)を調べました。同じキーを繰り返しても変動がありました。製品と一括測定の条件は変更していません。

サーバーSQLの v5 で明示取引外の通常の SELECT を扱う子は、要求と応答に各1本のパイプを使います。該当なしでも世代と両ログを再確認し、結果の終端と固定解除を検査します。応答の上限を確認したときに得た JSON 本文を送信まで保持します。[変更別の測定と同一クライアントでの比較](sql-reader-pipe.md)・[全方式の4指標](sql-reader-pipe-speed.csv)

隔離実行の CLI は、受信可能になるのを待った後、無通信の期限に達していれば次のデータを受理しません。サーバーSQLの木の比較では8〜16バイトの共通部分を先頭と末尾から8バイト単位で検査します。[期限境界・集約・比較長の診断](sql-preview-receive.md)・[3方式の全操作](sql-preview-receive-speed.csv)

集約の変更後に組み込みKVの16件範囲の低下を確認し、組み込みKVに限って作業領域を32バイト境界に揃えました。配置限定の時点でSQLの両実行ファイルが集約の変更後と同一であることを確認しました。その後、隔離実行の CLI の途中切断で受信待ちが続く問題を修正しました。[配置の検証と方式別の照合](sql-slot-alignment.md)・[全方式の4指標](sql-slot-alignment-speed.csv)

集約を含む分離形式の走査では、行と検査値が出力領域に収まれば値をそこに読み、照合後に行を出力対象に加えます。検査値を送信することはありません。[集約の計測と容量境界の検証](sql-value-output.md)・[3方式と PostgreSQL](sql-value-output-speed.csv)

サーバーSQLの連続更新では、同じ書込担当が継続して保持している WAL の排他を再利用します。保存先と世代の再検査、共有のたびの wal.d の排他、確定ごとの WAL 同期は維持します。[検証結果](sql-wal-lock.md)・[3方式と PostgreSQL](sql-wal-lock-speed.csv)

サーバーSQLは通常の v5 で書込担当を再利用するとき、確定前の上限検査で作成した成功応答を文の終了まで保持します。DB 識別子と次の世代の両方を確認できたときだけ、そのバイト列を返します。[変更別の試験と測定](sql-admit-result.md)・[3方式と PostgreSQL](sql-admit-result-speed.csv)

サーバーSQLでは、親から子へ送る1取引分の確定要求と、子が読み取る固定部をそれぞれまとめました。[送信と受信の検証](sql-commit-send.md)・[WAL の位置と記録長](sql-commit-send-align-rounds.csv)・[全方式の比較](sql-commit-send-speed.csv)

M29.10.2.5 のサーバーSQLでは、[連続書き込み](../../adr/dbms/0029-sql.md#サーバーsqlの連続書き込み)で読み手に公開する一時領域を差分で更新します。自動確定の UPDATE は、待機中の書込担当の世代確認と最初の取得をまとめます。[更新の計測と試験](sql-update-frame.md)・[全方式の4指標](sql-update-frame-speed.csv)

M29.10.2.5 のサーバーSQLでは、[待機中の読取専用の子が再開時の内部要求をまとめて受信](../../adr/dbms/0029-sql.md#世代確認と最初の範囲取得)します。サーバーSQLと組み込みSQLに共通する式の解析では、開き括弧が続く識別子だけを関数候補と照合し、字句解析では予約語を長さで絞ります。[主キー検索での検証](sql-resume-read.md)・[全方式の4指標](sql-resume-read-speed.csv)

M29.10.2.5 の集約で、木の読取りを調べました。[列数とキー長、隣接位置をそれぞれ8バイトで取得する変更](sql-header.md)を、共通の木の走査処理に適用しました。ノードと値の検査、保存形式、世代を固定する範囲は維持しています。[整数読取回数](sql-header-questions.csv)・[全方式の4指標](sql-header-speed.csv)

M29.10.2.5 では、サーバーSQLの単表の範囲検索、全件走査、二次索引検索で、[世代の固定を解除した通知を最後の取得結果に付けます](../../adr/dbms/0029-sql.md#単表の走査と二次索引検索の終了)。二次索引と最後の主キーの間で並行更新した場合も、同じ文の結果は一つの世代にそろい、次の文が新しい世代を取得します。[変更前後の比較](sql-range-park.md)・[3方式と PostgreSQL](sql-current-p99.md)

M29.10.2.5 では、木の走査で検査済みのキー長と値長を再利用し、同じ葉では訪問した直前のキーと比較します。再利用するサーバーSQLの読取専用セッションは、分離した値の先読みを原則8 KiB に抑えます。要求が大きい場合は値全体を読みます。世代の検査、読取の期限、各値の CRC32 を維持しています。[集約と16件範囲の変更前後](sql-words.md)・[全方式の4指標](sql-words-speed.csv)

M29.10.2.5 では、v5 の SELECT で受信済みの完全な行を直接復号し、再利用する読取子が16 KiB のバッファで送信します。式のエラーと保存先の破損が重なる場合には、進行中の範囲を従来の1 MiB の区切りか COPY 終端まで確認します。[行取得、送信と CRC32 の検証](sql-cursor.md)・[全操作の比較](sql-current-p99.md)

M29.10.2.5 のサーバーSQLでは、[単表の主キー等値検索を終えるときの固定解除](../../adr/dbms/0029-sql.md#主キー等値検索の終了)と[分離形式の行出力](sql-row-output.md)を変更しました。[葉の単位で出力した結果](sql-leaf.md)・[PostgreSQL との操作別比較](sql-current-p99.md)

[組み込み SQL の独立アプリと検証](embedded-sql.md)・[設計判断](../../adr/dbms/0029-sql.md)・[ストレージの統合試験](integration.md)・[既存の記事サーバー](server.md)・[正式採用の条件](architecture.md#正式採用の判定方法)・[サーバー SQL・組み込み SQL・KV の性能比較](server-sql-performance.md)

[隔離実行の API と CLI](#m29962-隔離実行の-api-と-cli)で、[列別の変更と検索結果・実行計画の比較](#m29963-列別の変更と検索結果実行計画の比較)ができます。[容量と実行時間の上限・回収条件](#m29964-容量と実行時間の上限隔離領域の回収)も確認してください。通常の SQL は v5 です。[権限・中断・復旧・互換性の検証](#m2997-権限中断復旧互換性)には通常と隔離での判定の違いを記載しています。

## 起動する

macOS arm64 の naxus-dbms 直下で、固定 SDK、Python 3.12、Xcode コマンドラインツール、Homebrew の json-c 0.19 を使用しました。JSON_C_PREFIX の既定値は /opt/homebrew/opt/json-c です。PostgreSQL は比較試験でのみ使用します。

```sh
py=.work/layout312/bin/python
"$py" -B -m tools.build.sql .work/sdk
umask 077
base=$(mktemp -d)
dir="$base/db"
bin=out/release/naxus-dbms
openssl rand 32 > "$base/read"
openssl rand 32 > "$base/write"
openssl rand 32 > "$base/admin"
"$bin" init -d "$dir"
"$bin" serve -d "$dir" --write-key-fd 3 --admin-key-fd 4 \
  < "$base/read" 3< "$base/write" 4< "$base/admin" &
server=$!
```

`-d` は DB と接続先を兼ねます。所有者専用の新規または空のディレクトリを指定します。鍵は DB の外で管理してください。すでに初期化した DB は同じディレクトリで serve だけを実行します。途中停止した初期化の残存物、旧記事形式、未知の形式は自動再初期化しません。起動中の別プロセスや終了処理中の子が所有している場合は BUSY です。

| サーバーに渡す鍵 | 許可する操作 |
|---|---|
| 標準入力または --key-fd | SELECT、EXPLAIN SELECT、表・索引一覧、定義と依存関係の参照、読取取引 |
| --write-key-fd | 読取・INSERT・UPDATE・DELETE と変更取引 |
| --admin-key-fd | 読取・変更と表・索引・制約の DDL |

読取鍵だけでも起動できます。各鍵は別の32バイトのバイナリです。クライアントは使いたい役割の鍵を1個だけ渡します。役割は接続単位です。同じ OS ユーザーはファイルに直接アクセスできるため、信頼できる所有者のローカル環境を対象とします。

## 表を作り、再起動後に読む

同じシェルで待ち受け開始後に順に実行します。最初の一覧は空で、未作成表は UNKNOWN_TABLE です。記事用の表も必要に応じて明示的に作成します。

```sh
"$bin" -d "$dir" --json -c '\dt' < "$base/read"
"$bin" -d "$dir" -c 'CREATE TABLE bins (id INTEGER PRIMARY KEY, qty INTEGER NOT NULL);' < "$base/admin"
"$bin" -d "$dir" --json -c 'SELECT * FROM bins;' < "$base/read"
"$bin" -d "$dir" -c 'INSERT INTO bins VALUES (1, 7);' < "$base/write"
"$bin" -d "$dir" -c 'INSERT INTO bins VALUES (2, 0);' < "$base/write"
"$bin" -d "$dir" -c 'CREATE TABLE rates (id INTEGER PRIMARY KEY, points INTEGER NOT NULL);' < "$base/admin"
"$bin" -d "$dir" -c 'INSERT INTO rates VALUES (1, -3);' < "$base/write"
"$bin" -d "$dir" -c 'SELECT id, qty FROM bins;' < "$base/read"
"$bin" -d "$dir" -c 'SELECT * FROM rates;' < "$base/read"
kill "$server"
wait "$server" || true
"$bin" serve -d "$dir" < "$base/read" &
server=$!
```

再度待ち受けを開始したら、以下のコマンドで定義と行を読みます。

```sh
"$bin" -d "$dir" -c '\d bins' < "$base/read"
"$bin" -d "$dir" -c 'SELECT id, qty FROM bins;' < "$base/read"
"$bin" -d "$dir" -c 'SELECT * FROM rates;' < "$base/read"
"$bin" -d "$dir" --key-fd 3 3< "$base/read"
```

bins に (1, 7) と (2, 0)、rates に (1, -3) が残ります。対話時はセミコロンで文を実行します。入力の先頭で `\dt` はユーザー表一覧、`\d bins` は定義、`\q` は終了です。終了後は同じシェルで `kill "$server"` を実行します。

## SQL の範囲と上限

- 引用なしの ASCII 識別子は英字か下線で始め、以降に数字も使用できます。最大63バイトで小文字に正規化します。予約語は識別子に使えません。
- CREATE TABLE は1〜128列、符号付き32ビットの INTEGER を扱います。任意位置の1列に PRIMARY KEY が必要です。主キーは非 NULL、他列は NOT NULL がなければ NULL 可です。
- INSERT INTO 表名 VALUES は定義順の1行以上に整数リテラル、NULL、v4 以降では DEFAULT も指定できます。v5 の SELECT は下記の結合・集約・副問い合わせに対応します。v4 の SELECT は任意の1列と整数の等値条件、v2・v3 では主キー等値に限ります。結果の順序は保証しません。
- FROM のない SELECT は従来の整数式、括弧、単項正負、乗除、加減、複数の式と AS に対応します。除算は0方向に丸めます。行コメントと入れ子のないブロックコメントを使えます。
- 1要求1文、明示取引の外では1文ごとの自動確定です。SQL は8,192バイト、要求 ID は1〜64バイト、式の再帰深度は64、JSON 本体は65,536バイトまでです。結果超過は LIMIT_EXCEEDED で、部分行は返しません。サーバーの受信待ちは60秒、接続ワーカーは最大8です。
- サーバーの v5 で表を読む自動確定の SELECT が続く場合は、接続ごとに[読取用の子プロセス](sql-read-worker.md)を最大1個保持します。文末に読取ロックを解放し、次の取得時は子が保持する記述子で[保存先の再検査](sql-storage-checks.md)を行います。管理ファイル、ノード、WAL のいずれかに変化があれば通常の世代選択・復旧に戻ります。別接続の確定を次の文から参照でき、BEGIN からの明示取引では同じ世代を参照します。
- サーバーSQLの v5 で書き込み権限がある接続では、変更文や BEGIN から[保存処理を担当する子](sql-current-steps.md)を再利用できます。読取専用の子と合わせて同時に最大1個です。取引の終了時に世代の固定を解き、再開時と変更の確定前に公開ファイルと両方の WAL を照合します。競合時は変更を自動再実行しません。WAL 同期と世代解放を確認してから成功を返します。下記の連続書き込み以外では、本体同期、管理ファイルの置換、ログ回収も成功応答までに行います。隔離実行はこの再利用の対象外です。
- 通常の確定では、WAL 同期後に空の管理ファイルの作成を本体への書き戻しと並行して進めます。管理ファイルの置換後に記述子を引き継ぎます。行・索引データだけを変更した後は、同じ子が最新世代を再検査して固定した後、BEGIN と INSERT・UPDATE・DELETE で取得済みの定義を再利用できます。権限と制約は文ごとに検査します。[確定時の検査と無効化条件](../../adr/dbms/0029-sql.md#サーバーsqlの確定処理と新世代の準備)
- 同じ子で自動確定の INSERT・UPDATE・DELETE が続く場合と、[行と索引のデータだけを変更する明示取引](sql-explicit-batch.md)が続く場合は、それぞれ取引ごとに WAL を同期して別接続に最新の確定値を公開し、[最大128取引の書き戻し](../../adr/dbms/0029-sql.md#サーバーsqlの連続書き込み)をまとめます。変更が1 MiB・256区間のいずれかを超えた場合、共有できない場合、待機時、正常切断時にも書き戻します。明示取引の先頭と定義変更は個別に反映します。取引中は元の世代を保ちます。隔離実行は元 DB を複製・修復・更新しません。正常終了後の NXSQL002 は組み込み SQL と双方向に読み書きできます。異常終了で NWS6 が残った場合はサーバー SQL で復旧してから切り替えます。
- 同じ読取用の子で同じ世代を再確認できた場合は、[カタログの応答](sql-catalog-read.md)を接続側で最大8件、合計16 KiB まで再利用します。解析と権限検査、表・列名の解決、実行計画の作成、行取得は文ごとに行います。
- サーバー v5 の自動確定 SELECT では、[世代確認と最初の範囲取得](sql-view-range.md)を1往復にまとめます。保持した定義から仮に取得範囲を決め、公開用の排他下で世代を固定してから読みます。再利用できない場合は仮の計画を破棄します。取得不要の集計結果や列の解決エラーも世代の確認後に返します。
- サーバーでの[行処理中の切断確認](sql-row-read.md)は、次の要求を消費しない非ブロッキング受信で行います。先行する入力があれば切断やエラーも確認します。確認する間隔と取引の期限は変わりません。
- 文字列列、パラメーター、列指定 INSERT、変更文の一般の WHERE、ORDER BY、主キー変更、SAVEPOINT、型変更、複合索引は後続です。

## 形式1から別の DB への移行

形式1（NXSQL001）は現行バイナリでも従来の SQL と最大 API v3 で利用できます。新規 init は形式2（NXSQL002）です。旧 DB を停止してから、まだ存在しない移行先を指定してください。移行先を元 DB の下には作成できません。

~~~sh
bin=out/release/naxus-dbms
"$bin" migrate -d "$base/old" --to "$base/new"
"$bin" serve -d "$base/new" --write-key-fd 3 --admin-key-fd 4 \
  < "$base/read" 3< "$base/write" 4< "$base/admin" &
~~~

元 DB の形式・ログ・データを残し、複製で復旧後、別の token と世代0で作成します。旧版は移行先を開けません。元の DB と移行先の確定履歴は別々です。照合後に接続先を切り替えてください。コピー、初期データ、一時的な木を作る空き容量が必要です。異常停止後、SQL_FORMAT のない作業ディレクトリを serve は受け付けません。再度移行する際は未使用の出力先を選びます。

## 表変更・二次索引・制約

起動例の新しい形式2の DB で実行します。次のファイルは既存行に列を追加してから索引と制約を作り、行を変更します。

~~~sh
cat > "$base/schema.sql" <<'SQL'
CREATE TABLE zones (id INTEGER PRIMARY KEY);
CREATE TABLE stock (id INTEGER PRIMARY KEY, qty INTEGER);
INSERT INTO zones VALUES (1), (2);
INSERT INTO stock VALUES (10, 3), (20, NULL);
ALTER TABLE stock ADD COLUMN zone INTEGER DEFAULT 1 NOT NULL;
ALTER TABLE stock RENAME COLUMN qty TO units;
ALTER TABLE stock ALTER COLUMN zone SET DEFAULT 2;
CREATE INDEX by_zone ON stock(zone);
ALTER TABLE stock ADD CONSTRAINT available CHECK (units >= 0);
ALTER TABLE stock ADD CONSTRAINT distinct_units UNIQUE (units);
ALTER TABLE stock ADD CONSTRAINT in_zone FOREIGN KEY (zone) REFERENCES zones(id) ON DELETE RESTRICT;
INSERT INTO stock VALUES (30, 6, DEFAULT);
UPDATE stock SET units = units + 1 WHERE id = 10;
SQL
"$bin" -d "$dir" --single-transaction -f "$base/schema.sql" < "$base/admin"
"$bin" -d "$dir" -c '\di' < "$base/read"
"$bin" -d "$dir" --json -c '\d stock' < "$base/read"
"$bin" -d "$dir" --json -c 'SELECT * FROM stock WHERE zone=1' < "$base/read"
~~~

最後の検索は (10, 4, 1) と (20, NULL, 1) を返します。後から挿入した行は (30, 6, 2) です。列を追加した時点の既定値が既存行に残ります。

| 操作 | 範囲と失敗条件 |
|---|---|
| ALTER TABLE | RENAME TO、RENAME COLUMN、ADD COLUMN、DROP COLUMN、ALTER COLUMN の SET / DROP DEFAULT と SET / DROP NOT NULL に対応します。1文1変更です。型変更、主キー列の削除、主キー値の更新には対応しません。 |
| 既定値 | INTEGER リテラルと NULL を指定できます。INSERT は列順に全値を並べ、DEFAULT で列の既定値を使います。既定値がなければ NULL です。非空の表への NOT NULL 列追加には非 NULL の既定値が必要です。 |
| ADD / DROP CONSTRAINT | 上例のように ALTER TABLE で名前を付けて追加し、既存行も検査します。削除は DROP CONSTRAINT 名前です。NOT NULL は ALTER COLUMN で扱います。 |
| CHECK | 行内の整数式同士の比較（=、<>、!=、<、<=、>、>=）または IS NULL・IS NOT NULL の1条件です。偽は CHECK_FAILED、不明は許可します。 |
| UNIQUE | 単一列で、複数 NULL を許可します。重複は DUPLICATE_KEY です。文末の値で判定し、同一 UPDATE での値の交換を許可します。PostgreSQL との共通 SQL の照合には、この交換を含めていません。 |
| 外部キー | 単一列から INTEGER 主キーを参照します。子の NULL は許可し、文末に参照先がなければ FOREIGN_KEY です。親の削除は RESTRICT です。COMMIT まで検査を延期する機能はありません。 |
| 索引 | CREATE INDEX 名前 ON 表(列) と DROP INDEX 名前に対応します。列値と主キーの組で重複値や NULL を区別します。単表の SELECT で非主キー等値条件に索引を使う場合は応答に indexId が付きます。該当索引がなければ全行を走査します。 |
| 依存関係 | 列削除前にその列の索引と名前付き制約を外します。UNIQUE の専用索引は制約と一緒に削除します。外部キーで参照されている表を削除する場合は先に参照元の制約を外します。違反は DEPENDENT_OBJECTS です。表自身が所有する索引・制約は DROP TABLE で削除します。CASCADE は未対応です。 |

列追加・削除は全行を一括変換します。索引の構築・削除、行の変更と付随する索引更新、表削除も符号化後の上限を超える場合は LIMIT_EXCEEDED です。小さな取引を繰り返して大きくした表や索引では、一度の削除も上限を超えることがあります。内部で変更を分割確定しません。

## 結合・集約・副問い合わせを使う

形式2 の DB と API v5 を使います。「表変更・二次索引・制約」の stock と zones を作成した後、同じシェルで実行できます。

~~~sh
query='SELECT z.id AS zone, COUNT(s.id) AS items, SUM(s.units) AS total, AVG(s.units) AS mean
FROM zones AS z LEFT JOIN stock AS s ON s.zone = z.id
WHERE z.id IN (SELECT zone FROM stock WHERE units IS NOT NULL)
GROUP BY z.id HAVING COUNT(s.id) > 0'
"$bin" -d "$dir" --json -c "$query" < "$base/read"
"$bin" -d "$dir" --json -c "EXPLAIN $query" < "$base/read"
~~~

結果は zone 1 が2件で合計4・平均4、zone 2 が1件で合計6・平均6です。最初の COUNT は units が NULL の行も数えます。SUM と AVG はその値を除外します。通常の CLI では表と計画を表示し、--json では行の値と型、または構造化した計画を返します。

| 項目 | v5 の範囲 |
|---|---|
| FROM と列 | 各 SELECT は最大2表です。表の別名は AS を使用できます。出力列の別名には AS を付けます。表別名を付けたらその別名で修飾します。列名、`別名.列名`、`*`、`別名.*`、同じ列の繰り返しと自己結合を扱います。出力名は入力列の解決には使いません。 |
| 式 | INTEGER と NULL、整数の単項正負・四則演算、括弧、=・<>・!=・<・<=・>・>=、IS NULL・IS NOT NULL、NOT・AND・OR に対応します。整数リテラルと四則演算は符号付き32ビットです。条件式を出力すると BOOLEAN または NULL になります。 |
| 結合 | JOIN または INNER JOIN、LEFT JOIN または LEFT OUTER JOIN に ON が必要です。一致する組を重複も含めて返します。ON で一致した組が WHERE ですべて消えても、未一致行を作り直しません。 |
| グループ | GROUP BY は入力列を列挙します。NULL 同士は同一グループです。集約の外で使う列はグループ列に限ります。HAVING は集約後に真だけを通します。集約の入れ子、ON・WHERE 内の集約を拒否します。 |
| 集約 | COUNT(*) は行数、COUNT(式) は非 NULL 件数です。SUM・MIN・MAX・AVG は NULL を除外します。空入力にグループ列がなければ COUNT は0、他の集約は NULL の1行を作り、HAVING を適用します。グループ列があれば0行です。 |
| 副問い合わせ | IN・NOT IN は1列、EXISTS・NOT EXISTS は行の有無を調べます。非相関の1階層までです。IN は一致で真、空集合で偽、空でなく左辺が NULL または一致せず右辺に NULL がある場合は不明です。NOT IN は真偽を反転し、不明は不明です。 |
| 型と JSON | INTEGER は数値、BOOLEAN は真偽値、NULL は null です。COUNT と SUM の BIGINT、AVG の NUMERIC は10進文字列です。MIN と MAX は INTEGER です。BIGINT・NUMERIC は集約結果と比較で使用します。保存列の型は INTEGER のままです。 |

曖昧な列は AMBIGUOUS_COLUMN、未知の列は UNKNOWN_COLUMN、表別名の重複は DUPLICATE_ALIAS、型不一致は TYPE_ERROR、集約規則違反は GROUPING_ERROR です。整数の桁あふれは NUMERIC_OUT_OF_RANGE、ゼロ除算は DIVISION_BY_ZERO です。未対応の構文は実行前に拒否します。

### 計画を読む

EXPLAIN SELECT は execute に SQL として渡します。読取・書込・管理の各鍵で利用できます。対象は SELECT に限ります。EXPLAIN ANALYZE と変更文の EXPLAIN は未対応です。

~~~json
{"v":5,"id":"q1","op":"execute","sql":"EXPLAIN SELECT z.id, s.units FROM zones z LEFT JOIN stock s ON s.zone=z.id"}
~~~

応答の command は EXPLAIN です。plan.queries の先頭が外側の SELECT、続く各項目は IN または EXISTS です。各項目の sources は FROM の順に並び、alias と tableId により自己結合でも左右を分けられます。node は TableScan、PrimaryKeyLookup、IndexLookup のいずれかです。検索には columnId、二次索引には indexId、結合の右側の検索には outerColumnId が付きます。join は INNER または LEFT、filter と having は各条件の有無、groupKeys と aggregates はグループ列数と集約式の出現数です。上の問い合わせでは zones を全行走査し、stock の by_zone を使います。副問い合わせのない単表検索では従来どおり使用した二次索引の indexId が応答に付きます。

| 制限 | 上限と超過時の動作 |
|---|---|
| 式と列 | 構文木は最大8,192ノードです。式の再帰・木の深さは64、出力は `*` の展開後で128列です。 |
| 途中で保持するデータ | 左側の保持行、IN の非 NULL の異なる値、二次索引から取得する主キーの同時保持は合計65,536件までです。グループは各 SELECT で16,384個までです。集約の入力行をすべて保持する必要はありません。 |
| 作業領域 | 1文16 MiB の予算で、うち表定義の控え・保持行・グループ・集合を格納する領域は13 MiB です。列や集約が多いと件数上限に達する前に容量を超えます。 |
| 応答と期限 | JSON 本体全体で65,536バイトです。容量超過は LIMIT_EXCEEDED で部分行を返しません。自動確定の v5 読み取りは1文5分、明示取引では BEGIN から5分です。CLI のソケット待ちは10秒です。 |

単表の TableScan には[主キーの範囲を限定する走査](sql-primary-range.md)も含みます。例えば `WHERE id >= 10 AND id < 20` は整数主キーの10〜19だけを読みます。等値検索を優先し、範囲は WHERE の先頭から AND で続く主キーと整数の比較だけを使います。EXPLAIN の応答に上下限は含めません。

大きな結合では左右の組み合わせの数だけ比較が必要になる場合があります。結果の順序は保証しません。3表以上の結合、DISTINCT、ORDER BY、LIMIT / OFFSET、二次索引の範囲検索、相関副問い合わせ、CTE は未対応です。

## 行の変更と明示取引

次の例は起動例の直後、表がまだない DB で実行します。すでに上の例を試した場合は別の空 DB を使用してください。

```sh
cat > "$base/change.sql" <<'SQL'
BEGIN;
CREATE TABLE bins (id INTEGER PRIMARY KEY, qty INTEGER NOT NULL);
CREATE TABLE rates (id INTEGER PRIMARY KEY, points INTEGER NOT NULL);
INSERT INTO bins VALUES (1, 7), (2, 0);
UPDATE bins SET qty = qty - 3 WHERE id = 1 RETURNING id, qty;
DELETE FROM bins WHERE id = 2 RETURNING *;
INSERT INTO rates VALUES (1, -3);
SELECT * FROM bins;
SELECT * FROM rates;
COMMIT;
SQL
"$bin" -d "$dir" --json -f "$base/change.sql" < "$base/admin"
"$bin" -d "$dir" -c 'SELECT * FROM bins' < "$base/read"
"$bin" -d "$dir" -c 'SELECT * FROM rates' < "$base/read"
```

新しい空 DB の世代番号は0です。この例では表定義と行をまとめて世代1に確定します。bins に (1, 4)、rates に (1, -3) が残ります。対話または直接 API で COMMIT の直前に止めると、同じ接続からはこの2表と変更後の行が見え、別接続の表一覧は空です。ROLLBACK に替えると両方の表作成を取り消します。

- UPDATE・DELETE は WHERE 主キー = 整数、または WHERE なしの全行操作に対応します。UPDATE の複数の代入は同じ更新前の行を参照します。右辺には整数、NULL、列、括弧、単項正負、四則演算を使えます。NULL を含む算術結果は NULL です。整数範囲外、ゼロ除算、同一列への複数代入を拒否します。
- INSERT・UPDATE・DELETE の RETURNING は * または列名の列挙です。INSERT・UPDATE は変更後、DELETE は削除前の値を返します。対象0件でも指定した列情報と空の配列を返します。影響件数には同値更新も含みます。
- 取引内で CREATE TABLE と inspect（対話の `\dt` と `\d` を含む）を使えます。BEGIN 時点の定義と行に自分の変更を重ねます。別接続が確定しても、すでに固定した取引の読み取り世代は変わりません。
- 1取引の上限は符号化した変更列128 KiB、内部操作64です。表作成は3操作です。対象行を持つ DML は本体1操作に加え、二次索引キーの削除・追加があればそれぞれ1操作を使います。同じ主キーへの複数文も入力順で数えます。変更列と RETURNING を含む応答全体を確定前に検査し、超過時は LIMIT_EXCEEDED で拒否します。分割確定はしません。

| tx | 受け付ける操作と遷移 |
|---|---|
| idle | 通常の SQL を自動確定で実行します。BEGIN で active に移ります。取引外の COMMIT・ROLLBACK は NO_TRANSACTION です。 |
| active | 読取・変更を同じ接続で行います。COMMIT の成功または ROLLBACK で idle に戻ります。入れ子の BEGIN は TRANSACTION_ACTIVE です。 |
| failed | 明示取引中の文の失敗・権限拒否・競合が起きた状態です。保持資源と変更は破棄済みです。ROLLBACK で idle に戻ります。COMMIT・読取・変更は TRANSACTION_ABORTED です。 |

受信待ちは60秒、取引の期限は BEGIN から5分です。時間切れの待機接続は終了します。処理中に期限を検出した場合は TRANSACTION_TIMEOUT です。ログ書き込みの開始通知後は切断されても確定処理を続けます。単独の -c で BEGIN は使えません。対話中のプロンプトは sql>、tx>、failed> で状態を区別します。

### ファイルから実行する

```sh
printf '%s\n' 'UPDATE bins SET qty = qty + 1 RETURNING *;' 'SELECT * FROM bins;' > "$base/add.sql"
"$bin" -d "$dir" --json --single-transaction -f "$base/add.sql" < "$base/write"
echo 'SELECT * FROM bins;' > "$base/add-read.sql"
"$bin" -d "$dir" --key-fd 3 -f - 3< "$base/read" < "$base/add-read.sql"
```

-f は CLI の起動ディレクトリからファイルを読み、1接続で文を順に送ります。標準入力から SQL を読む -f - には 0 以外の --key-fd が必要です。NUL を含むファイル、-c との併用、ファイル内の対話用コマンドは拒否します。ファイル全体をメモリに読み込み、引用・コメント内のセミコロンを除いて分割します。最後のセミコロンは省略できます。

- 既定は明示取引の外で1文ごとに確定します。初回エラーで停止し、未確定分は接続終了により破棄します。ファイル末尾に未完了の取引があれば UNFINISHED_TRANSACTION で失敗します。先に確定した文は残ります。
- --single-transaction はファイル全体を1取引で実行します。明示的な BEGIN・COMMIT・ROLLBACK との混在は送信前に EXPLICIT_TRANSACTION で拒否します。
- --json は1文1行です。ファイルの各応答に1始まりの statement、確認できた変更確定回数 confirmedCommits を付けます。自動で挿入した BEGIN は0、COMMIT は最終文の次の番号で、implicit が true です。結果不明の確定は回数に含めません。

## API と変更結果

sql.sock に接続して最初に鍵の32バイトだけを送ります。以降は4バイトのビッグエンディアン長と UTF-8 JSON の組です。形式2 の認証成功時は `{"v":1,"ok":true,"maxVersion":5,"previewVersion":6,"previewDetails":true,"previewLimits":true}` を受け取ってから要求を直列に送ります。失敗時は AUTH_FAILED を返して切断します。API v1 は従来の整数式だけを実行します。v2 は M29.9.2 の自動確定（単一行 INSERT、CREATE TABLE、SELECT、inspect）です。v3 は明示取引と行変更、v4 は表変更・索引・制約・詳細メタデータを扱います。v5 は拡張した SELECT と EXPLAIN SELECT を扱います。CLI は共通の最大版を選びます。M29.9.4 サーバーでは v4、形式1では v3、M29.9.2 サーバーでは v2 を使います。-f には v3 以上が必要です。明示取引中に API 版を変更すると取引が失敗します。以下はそれぞれ独立した要求です。

```json
{"v":3,"id":"1","op":"inspect"}
{"v":3,"id":"2","op":"inspect","table":"bins"}
{"v":3,"id":"3","op":"execute","sql":"SELECT qty FROM bins WHERE id=1"}
```

- 空表も columns に列名と型を含み、rows は [] です。inspect は一覧で表 ID と名前、単表では表 ID、列 ID、列名、型、NULL 可否、主キーの有無を返します。
- 表の読取は generation を返します。変更は command、行変更は affected を返します。token と seq は10進文字列です。明示取引の開始と取引中の generation は固定世代です。outcome が pending の変更は未確定です。
- 自動確定変更と COMMIT は before と generation を返します。outcome が committed なら token が一致し、seq が1増えます。空の取引、読取取引、対象0件の文は unchanged で世代を進めません。この場合の世代は読み取った世代です。--json は1文1行です。
- 認証後の権限不足は PERMISSION_DENIED、未作成表・未知列は UNKNOWN_TABLE・UNKNOWN_COLUMN、重複定義は DUPLICATE_TABLE・DUPLICATE_COLUMN、主キー重複は DUPLICATE_KEY、非 NULL 制約違反は NOT_NULL です。世代競合は GENERATION_CONFLICT、ロック競合は BUSY です。別表での確定でも競合します。明示取引で競合した場合は ROLLBACK 後に新しい世代で条件を再評価します。byteOffset は SQL 先頭を0としたバイト位置です。
- CLI は成功0、確定した失敗1、結果不明2です。自動確定変更または COMMIT の送信後に応答消失・破損・要求 ID 不一致・世代矛盾があれば OUTCOME_UNKNOWN、retryable=false で停止します。対話の先行エラーより結果不明を優先します。未確定変更の応答消失は接続を閉じ、TRANSPORT_ERROR、retryable=false で終了します。変更は自動再送しません。
- 新しい接続で `\d bins` と `SELECT * FROM bins WHERE id=1` などを実行し、世代・定義・対象行を照合してください。世代の前進だけで成功と断定できません。他の書き手と区別できなければ不明のままです。要求 ID は重複排除を保証しません。

### API v4 のメタデータ

~~~json
{"v":4,"id":"1","op":"inspect"}
{"v":4,"id":"2","op":"inspect","include":["indexes"]}
{"v":4,"id":"3","op":"inspect","table":"stock","include":["columns","constraints","indexes","dependencies"]}
~~~

表一覧は `\dt`、索引一覧は `\di`、単表の定義は `\d stock` と同じ内容です。表名指定時は従来の列一覧に metadata が加わります。include を省くと4項目すべてを取得します。指定した項目が0件の場合は空配列、未対応の項目は UNSUPPORTED、不正な要求は INVALID_INPUT です。識別子は名前変更後も同じ ID を維持します。削除後に同名で再作成した場合は新しい ID が付きます。

- columns は列の ID・名前・型・NULL 可否を持ちます。default の欠落と明示的な null を区別します。
- constraints は制約 ID、種別、対象列、指定した名前を持ちます。CHECK の postfix は列 ID を参照する後置記法で、最後の要素が比較です。外部キーは参照先の表・列 ID を持ちます。
- indexes は索引 ID、名前、列 ID、一意性、所有制約がある場合はその ID を持ちます。UNIQUE の索引名は制約名を使います。主キーは共有木の行キーです。
- dependencies は依存元の kind・id・tableId と参照先の targetTableId・targetColumnId を返します。外部キーの参照は双方の表で確認できます。

## 検証手順と結果

固定 SDK（naxus-compiler の SHA-256 は 1e0e0cbc3f612e62cb8db9d968bb434bacd01e2181bb219be97f89a7a78779fe）と Python 3.12.16 を用意し、pg_config が PostgreSQL 19.0 を参照する状態で実行しました。試験は一時 DB と専用ソケットを使用します。障害注入は一時ビルドだけに含めます。専用コピーでも旧サーバー・索引・取引試験は `.work/sdk` を直接参照するため、そこに固定 SDK を配置します。check_sql_catalog は不整合のある木を試験用に生成するため、既存の kv-bulk を先にビルドします。

```sh
set -e
py=.work/layout312/bin/python
"$py" -B -m tests.concurrency.check_sql_tree .work/sdk
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.server.check_sql
"$py" -B -m tests.server.check_sql_tables
"$py" -B -m tests.server.check_sql_transactions
"$py" -B -m tests.server.check_sql_alter
"$py" -B -m tests.server.check_sql_indexes
"$py" -B -m tests.server.check_sql_schema
"$py" -B -m tests.server.check_sql_queries
"$py" -B -m tests.server.check_sql_plans .work/sdk
"$py" -B -m tests.server.check_sql_query_sessions
"$py" -B -m tests.server.check_sql_query_limits
"$py" -B -m tests.server.check_sql_standalone .work/sdk
"$py" -B -m tests.recovery.check_sql_wal .work/sdk
"$py" -B -m tools.build.build .work/sdk
"$py" -B -m tests.recovery.check_sql_catalog
"$py" -B -m tests.integration.check_articles
"$py" -B -m tests.integration.check_article_api
"$py" -B -m tests.server.check_server
"$py" -B -m tests.regression.check_article_index
"$py" -B -m tests.concurrency.check_transactions
"$py" -B -m tests.recovery.check_tree_wal .work/sdk
```

旧版との相互接続と形式1の移行を確認するには、同じ SDK で M29.9.2・M29.9.3・M29.9.4 の Release 版を一時ディレクトリに作成します。現在の作業ツリーや DB は切り替えません。

```sh
old=$(mktemp -d)
git archive 6bf834acfa54cfbfd845264bc5961dc70e231c7c | tar -xf - -C "$old"
sdk="$PWD/.work/sdk"
python="$PWD/.work/layout312/bin/python"
(cd "$old" && "$python" -B -m tools.build.sql "$sdk")
"$python" -B -m tests.server.check_sql_standalone "$sdk" "$old/out/release/naxus-dbms"
legacy=$(mktemp -d)
git archive dac8c242c5c492bfc727873bfc44571cd5de8485 | tar -xf - -C "$legacy"
(cd "$legacy" && "$python" -B -m tools.build.sql "$sdk")
"$python" -B -m tests.server.check_sql_migrate "$legacy/out/release/naxus-dbms" "$sdk"
v4=$(mktemp -d)
git archive e442e96834c6e4d184c6b401a1ebe7a422c03b5a | tar -xf - -C "$v4"
(cd "$v4" && "$python" -B -m tools.build.sql "$sdk")
"$python" -B -m tests.server.check_sql_query_sessions "$v4/out/release/naxus-dbms"
```

M29.9.5 では macOS arm64 で既存18モジュールと追加4モジュールが成功しました。従来のサーバー、記事 API・索引、共有木の取引と WAL も回帰試験に含めました。以下の件数は SQL の Debug・Release それぞれの結果です。

| 試験 | 確認したこと |
|---|---|
| check_sql_queries | 空 DB から任意の3表を作り、PostgreSQL 19.0 と54本の共通 SQL を二次索引の作成前後で比較しました。COPY で NULL を明記し、各行の列順を保持して重複数を含む多重集合で比較します。単独の NULL と0行、三値論理、自己結合、ON と WHERE の違い、空集合、整数両端、循環小数を含む AVG の10進表記が一致しました。型とエラーも別に検査しました。 |
| check_sql_plans | 索引の作成前・作成後・行更新後・行削除後・索引削除後・再作成後で各4本、計24件の計画、実際に送ったキー範囲と独立に作った期待値、全行走査を強制した結果が一致しました。EXPLAIN 中は行と索引の範囲要求がなく、世代、全 DB ファイルの内容が一致しました。別接続による列の改名・索引作成・全行削除を2表の名前解決の途中に入れ、先に固定した世代を保ちました。期限、途中切断、集約の桁あふれも検査しました。 |
| check_sql_query_sessions | 取引内の列追加・改名、索引、INSERT・UPDATE・DELETE を同じ接続の結合と集約から読みました。EXPLAIN 前後の未確定状態、旧読者、ROLLBACK、失敗後の拒否、別表での競合、切断・再起動、3権限での直接 API と CLI、異常応答後の再送・後続文の不在、旧 v4 との双方向接続を確認しました。 |
| check_sql_query_limits | SQL 本文8,192バイト、深さ64、保持65,536件、16,384グループ、応答全体65,536バイトの各上限と1超過を確認しました。16,000グループで SUM 32個と64個の作業容量の違い、超過時の取引破棄、65,537行を保持せずに集約できることも確認しました。 |
| check_sql_tree | システム情報と2表各203行を混在させ、主キー最小・最大、負数・0、同一主キーを分離しました。定義と2表を同一内部取引で変更し、10か所で停止しました。旧読者、全行、世代、空き領域の独立検査が一致しました。 |
| check_sql・check_sql_tables | PostgreSQL と4本の整数式および2表の行を照合しました。実ソケット、対話と疑似端末、-c、--json、v1、v2 の構文制限、v3、空表、再起動、3権限、拒否後の不変性、主キー位置、NULL、128列、結果上限と超過後の点検索を確認しました。 |
| check_sql_transactions | 2接続で固定世代と未確定の定義・行、複数表の確定、ROLLBACK、失敗後の拒否、同一行・別表の世代競合、切断、3権限を確認しました。300行の変更、64操作と65操作、128 KiB 超過、応答全体が上限を超える RETURNING、ファイルの先行確定と一括実行を検査しました。PostgreSQL 19.0 と6文の RETURNING の値、NULL、重複数、影響件数が一致しました。 |
| check_sql_wal | 初期化中断2か所、同時作成・更新、WAL 前の切断、異常応答と再送なしを検査しました。CREATE、INSERT、複数表取引、表変更と索引・制約を含む取引を各12か所、計48ケースで停止し、各2回の再起動で部分反映・二重確定がないことを確認しました。取引の期限は障害注入版だけ500 ms に短縮し、待機読者の切断と WAL 前の期限切れを確認しました。 |
| check_sql_alter | 表・列の改名、列追加・削除、既定値、NOT NULL、欠番、同名再作成、別接続の旧定義、ROLLBACK と再起動を確認しました。 |
| check_sql_indexes | UNIQUE の値の交換と複数 NULL、旧 API の制約検査、CHECK、外部キー、自己参照、依存先削除の拒否、所有索引の削除を検査しました。 |
| check_sql_schema | v4 の各権限、inspect、CLI、DDL と DML の世代競合・切断、PostgreSQL 19.0 との共通 SQL を確認しました。主キーの両端、重複値、NULL を含む363行で、構築・更新・削除・索引除去の各段階の全キーと値、使用・空き領域を独立に照合しました。5,454行の索引作成で変更列131,072バイトは成功、131,073バイトは全体拒否でした。列追加、表削除、索引拡大後の削除でも超過時に世代が進まないことを確認しました。 |
| check_sql_catalog | 最大表 ID が 4,294,967,295 で現存1表の正常な木と、名前・定義の欠落、採番・件数・依存先の矛盾を区別しました。 |
| check_sql_migrate | M29.9.3 との双方向接続、旧形式への従来操作、新形式の旧版起動拒否、元 DB の全ファイル内容の保持、複製での WAL 復旧、移行中断2か所と起動拒否を確認しました。 |
| check_sql_standalone | SQL、共通エンジン、プラットフォーム層と SQL ビルドスクリプトだけを複製しました。記事例、旧実行ファイル、記事用の行判定なしで空の一覧から2表を一括変更し、再起動後も世代1で一致しました。別試験で旧 CLI と新サーバー、新 CLI と旧サーバーの v2 互換性も確認しました。 |

追加試験の固定データと比較 SQL は tests/server/check_sql_queries.py にあります。check_sql_plans は一時ビルドに限り、読み取り先の記録、全行走査の強制、最初の表を解決した直後の待機、集約状態の初期値の注入を有効にします。64ビットの桁あふれは COUNT・SUM・AVG の境界直前の状態から検査しました。実際にその件数の行を投入した試験ではありません。check_sql_standalone でも再起動後に結合、集約、副問い合わせ、EXPLAIN を実行しました。

tests/recovery/sql_schema.py は独立した期待値から表・列 ID、既定値、制約命令、参照先、主キーと全二次索引のバイト列を構築します。索引と表の削除、既存行への列追加、改名、索引と3制約の追加、DELETE・UPDATE・INSERT を1取引にまとめて停止させます。DDL のコマンド名が応答と一致しない場合の終了値2と後続文・再送の不在、WAL 開始前の切断も確認しました。上の13文の実行例は Release で世代1に確定し、再起動後の結合と集約で zone 1 は2件・合計4、zone 2 は1件・合計6となり、計画で by_zone の利用を確認しました。

複数表の停止試験では既存表の更新・削除、新規表作成、複数行挿入を1回の COMMIT にまとめます。tests/recovery/sql_transactions.py が期待する保存キーと値を作り、復旧後に SQL の定義・全行・世代、両ログの空き、索引と値の検査値、使用領域と空き領域の重複・欠落を照合します。停止点は tx-staged、wal-half、wal-sync、wal-written、wal-data、head、ready、renamed、published、wal-reset、reply-before、reply-part です。

停止試験では tx-staged と wal-half が旧世代、wal-sync 以降および応答前・途中が新世代でした。tx-staged では SQL セッションがログ開始前の終了を確認でき、失敗1でした。wal-half 以降の応答欠落は結果不明2でした。プロセス停止の試験です。電源断、Linux での SQL 実行、長期運転、長時間の世代保持による容量増加、SQL の性能は未検証です。

DBMS-0001〜0003 は未解決です。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。操作別に PostgreSQL 同等以上という正式採用条件を維持します。

## M29.9.6.1 隔離ストレージの検証

2026年12月26日、macOS arm64 で [ADR 0029](../../adr/dbms/0029-sql.md) の一時分岐を試験しました。この段階では通常版は API v5 で、分岐の入口は障害注入用ビルドでのみ有効でした。通常版の `-f` は指定した DB に適用するため、隔離試験には以下のモジュールを使います。

### 再現手順

naxus-dbms 直下で、前節と同じ固定 SDK、Python 3.12.16、json-c 0.19、PostgreSQL 19.0 を使います。比較用サーバーは一時 DB と専用ソケットを使用します。次の手順では通常版のビルドも行い、M29.9.5 公開版との相互接続を追加します。最後の引数を省くと分岐試験だけを実行できます。

```sh
set -eu
sdk="$PWD/.work/sdk"
py="$PWD/.work/layout312/bin/python"
"$py" -B -m tools.build.sql "$sdk"
v5=$(mktemp -d)
git archive 3f74f004c43896406c6972f68c2c0affe5e4f552 | tar -xf - -C "$v5"
(cd "$v5" && "$py" -B -m tools.build.sql "$sdk")
"$py" -B -m tests.concurrency.check_sql_branch "$sdk" "$v5/out/release/naxus-dbms"
```

### 分岐開始時の入出力

`tests/concurrency/check_sql_branch.py` で整数主キーと二次索引を持つ表を作り、既存行がある場合は更新後に値を戻して再利用可能な領域を残しました。Debug・Release で次の値が一致しました。単位はバイトです。

| 表の行数 | 親のノードファイル長 | 世代固定時の公開情報読取 | 世代固定時のノード読取 | 子の初期ノードファイル長 |
|---:|---:|---:|---:|---:|
| 0 | 1,173 | 124 | 0 | 0 |
| 512 | 65,689 | 220 | 0 | 0 |
| 8,192 | 932,505 | 732 | 0 | 0 |

世代固定中の位置指定読み取りを試験ビルドで数え、分岐直後のファイル長を外から確認しました。接続時の確認、固定前のヘッダー検査、初回 SQL、試験側の独立検査は計数外です。子の公開情報は初期84バイトで、所有記録も別途あります。親の空き一覧を含む公開情報は読み込むため、分岐の時間・メモリが一定とは判定していません。

8,192行で索引対象の1行を更新したとき、子のノードファイルは23,567バイト増えました。親で別の1行を並行更新すると親は20,239バイト増えました。どちらも分岐時点の末尾から始まります。これは当該入力のファイル長の差で、装置の書込量や速度の測定ではありません。

### 判定と限界

- Python の試験側で公開情報とノード、各値の検査値を読み、全キーを復号しました。隔離側は固定時の親の内容と子の追記を試験側で組み合わせ、通常適用した独立 DB と比較しました。改名、列追加・削除、既定値、表削除、制約、削除後の再挿入、複数の確定、失敗後の ROLLBACK を通し、採番、全定義、全行、索引キー・値が一致しました。共通の4検索は PostgreSQL と NULL・重複数を含めて照合し、計画は通常の Naxus と照合しました。
- 他の書き手がないときは親の SQL_FORMAT、公開情報、ノードと両 WAL の全バイトが一致しました。並行時は親の世代が1だけ進み、他の書き手の変更だけが残りました。子からは親の変更前の行と索引が見えました。空 DB からの別試験で同期後の NWR5 を観察し、固定中の両者が種別11、解放後の親が種別10に戻ることを確認しました。
- 復旧待ちの両 WAL と未公開末尾、公開ロック競合、二重起動、追記上限、親の増加、期限、切断、実行側と読み手の強制終了、再起動時の回収、所有不明の領域とシンボリックリンクの保護を検査しました。確定処理の停止点は tx-staged、wal-sync、renamed です。開始前の失敗と結果不明を区別しました。
- 試験用の設定値は子のノード追記64 MiB、親の増加64 MiB、最長5分、専用作業領域ごとに1件です。上限試験では小さい値に変更しました。子の追記上限は WAL・公開情報・メモリを含む総使用量の保証ではありません。
- 旧形式の明示移行を含む既存22モジュール、新規の分岐試験、v2・v4・v5 の新旧双方向接続を確認しました。通常版では試験用の操作を拒否し、v5 のデータを相互に開けました。字句の追加はなく、DBMS-0004 の対応は残ります。
- この段階の試験は隔離ストレージまでです。Linux の SQL、電源断、長期の領域増加、操作別性能は未検証です。正式採用の条件は変更していません。

## M29.9.6.2 隔離実行の API と CLI

2026年12月26日、通常版の NXSQL002 に `preview` を追加しました。開始時に全件を複製しない[一時分岐](#m29961-隔離ストレージの検証)を使います。元 DB に変更を移す操作はありません。`--sandbox` を付けない通常の `-f` は接続先の DB に適用します。

### 試してみる

[起動手順](#起動する)の直後に、同じシェルで空の DB を使います。次の例は表を作り、3行を追加して1行を変更します。

```sh
cat > "$base/trial.sql" <<'SQL'
CREATE TABLE parts(id INTEGER PRIMARY KEY, qty INTEGER);
INSERT INTO parts VALUES(1, 7), (2, NULL), (3, 7);
UPDATE parts SET qty=9 WHERE id=1;
SELECT qty FROM parts;
EXPLAIN SELECT qty FROM parts WHERE id=1;
SQL
"$bin" -d "$dir" --sandbox --diff -f "$base/trial.sql" < "$base/admin"
"$bin" -d "$dir" --sandbox --diff --single-transaction --json \
  -f "$base/trial.sql" < "$base/admin"
"$bin" -d "$dir" -c '\dt' < "$base/read"
```

1回目は隔離側で3回確定し、2回目は1回確定します。両方とも開始時からの行の差分は追加3、更新0、削除0です。検索は 9、NULL、7 の各1件です。最後の `\dt` は0件のままです。

- CLI は相対パスを呼び出した場所で解決し、UTF-8 のファイルを1回読み取ります。標準入力なら `--key-fd 3 -f - 3< "$base/admin"` のように鍵を別の記述子から渡します。NUL、壊れた UTF-8、`--diff` 単独、`--sandbox` と `-c` の組み合わせは拒否します。
- 読取鍵は SELECT・EXPLAIN SELECT と読取取引、変更鍵はそれに加えて INSERT・UPDATE・DELETE、管理鍵はさらに DDL を実行できます。ファイル内のバックスラッシュコマンドは使えません。
- 既定では明示的な BEGIN・COMMIT・ROLLBACK と自動確定を使えます。`--single-transaction` では明示取引の混在を全体の事前走査で拒否します。追加する BEGIN は文番号0、COMMIT は末尾の次の番号で、`implicit` が true です。取引を閉じないまま末尾に達した場合は末尾の次の文で UNFINISHED_TRANSACTION とします。
- `--json` はファイル全体について JSON オブジェクトを1個返します。通常の `-f --json` は従来どおり1文ずつ返します。終了値は成功0、拒否・文の失敗1、結果不明2です。送信完了後に応答を失った場合、または応答と送った文や取引状態が一致しない場合も、隔離側の結果不明として停止します。自動再送は行いません。

### 直接 API

`sql.sock` の認証応答の `previewVersion` が6で、通常操作の `maxVersion` が5以上であることを確認します。CLI は未対応サーバーへファイルを送信しません。形式1の DB は明示移行が必要です。認証時の鍵、各 JSON フレームの長さと文字コードは通常の API と共通です。

```json
{"v":6,"id":"p1","op":"preview","sql":"SELECT 7;","singleTransaction":false,"diff":true}
```

`id` は1〜64バイトの文字列です。`singleTransaction` と `diff` は省略時 false です。パス、適用、昇格を含めて未知の項目を拒否します。取引中に要求した場合は TRANSACTION_ACTIVE とし、通常の接続で ROLLBACK が必要です。取引外で受け付けた要求はその接続の最後の処理です。

1フレームに入りきらないときは最初の要求に `"more":true` を付けます。以後は同一の版と ID で `previewPart` を送ります。`offset` は今までの SQL 本文の UTF-8 バイト数です。最後は `more` を省くか false にします。続きの途中に応答はありません。次の2フレームは合わせて `SELECT 7;` です。

```json
{"v":6,"id":"p1","op":"preview","sql":"SELECT ","more":true}
{"v":6,"id":"p1","op":"previewPart","offset":7,"sql":"7;"}
```

| 応答 | 意味 |
|---|---|
| `sandbox` | 隔離要求の応答では true です。 |
| `sourceGeneration` | 世代固定に成功した元 DB の token と seq です。どちらも10進文字列です。 |
| `currentGeneration` | 固定を解放した後に元 DB を再観測した値です。競合などで観測できないときは null です。 |
| `sandboxGeneration` | 成功時の一時分岐の最後の token と seq です。この分岐は既に破棄されています。 |
| `completedStatements` | 完了したファイル内の文数です。自動追加した BEGIN と COMMIT を含みません。 |
| `confirmedCommits` | 変更を伴う確定を隔離側で確認した回数です。変更なし、保留、ロールバック、結果不明を加算しません。 |
| `results` | 成功時だけ返す実行順の v5 応答配列です。各要素に文番号 `statement` を付けます。外側の ID と独立に各文を内部 ID `"1"` で実行します。 |
| `diff` | 要求して成功した場合だけ、開始時と終了時の格納キーを比較した件数を返します。 |
| `error` | 最初の失敗で停止します。文に関する失敗では `statement`、`line`、`column` を1始まり、`byteOffset` をファイル先頭から0始まりで返します。行は LF、列は UTF-8 の文字単位です。個別の診断位置がなければ文頭を使います。 |

例えば上の例で INSERT の直後に同じ主キーを挿入すると、3文目で DUPLICATE_KEY になります。自動確定の `confirmedCommits` は2、一括取引では0です。どちらも途中の結果や差分を成功扱いで返さず、元 DB に残る変更はありません。

### 差分の単位と上限

`diff.rows` は表 ID と主キー、`diff.indexEntries` は索引項目、`diff.catalogKeys` は表名・表定義・索引定義・制約の格納キー、`diff.allocator` は採番と現存数を保持する管理キーを数えます。それぞれ `inserted`、`updated`、`deleted` の3件数です。表の改名には旧名の削除と新名の追加も含まれます。列変更で保存値の変わる行も更新に含まれます。同値に戻したキー、追加して削除したキー、ROLLBACK した変更は数えません。SQL の `affected` や DDL の文数とは異なります。

| 項目 | 条件 |
|---|---|
| 入力 | SQL 本文の合計1 MiB、最大256フレーム、空文を除き最大1,024文、各文8,192バイト。各 JSON は65,536バイト以内です。 |
| 結果 | 応答全体で1フレームです。文別結果には配列の区切り分を含めて63,488バイトを割り当てます。文数上限より先に達することがあります。 |
| 差分の保持 | 最大32,768種類のキーと、初回のキー・値の合計8 MiB です。管理構造やメモリ全体の上限ではありません。 |
| 取引 | 変更列128 KiB・内部64操作です。列追加・削除も全行を一括変換します。分割確定しません。 |
| 固定と容量 | 1 DB で同時1件です。先頭の要求を受け取ってから最大5分です。M29.9.6.4 から隔離側の通常ファイルの合計と親のノード増分を各64 MiB で検査します。[短縮の指定と回収条件](#m29964-容量と実行時間の上限隔離領域の回収)を参照してください。 |

上限超過時は LIMIT_EXCEEDED、同時利用などは BUSY、親が WAL や未公開末尾の復旧待ちなら RECOVERY_REQUIRED です。期限切れは PREVIEW_TIMEOUT、切断時は取消や接続終了があり得ます。WAL の結果が不明な場合は OUTCOME_UNKNOWN が優先します。SQL の途中で送信を分割して確定することはありません。

サーバーが `/tmp/naxus-sql-<実効 UID>-<元 token の16桁16進表記>` を所有者専用で確保します。通常終了は回収を確認してから成功を返し、異常終了時は起動時と次回の分岐作成時に所有記録を検査します。使用中、所有不明、シンボリックリンクは自動削除しません。作成直後に所有記録を残せず停止した場合は管理者による確認が必要です。

### 試験を再現する

`naxus-dbms` で前節と同じ環境を使います。`mise run test-sql` に通常版と障害注入版の preview 試験を追加しました。以下は旧版も含めた個別実行です。比較対象の2引数は順に v5、v3 です。省略時も模擬サーバーで旧版拒否と応答喪失を確認します。

```sh
set -eu
py="$PWD/.work/layout312/bin/python"
sdk="$PWD/.work/sdk"
"$py" -B -m tools.build.sql "$sdk"
v5=$(mktemp -d)
v3=$(mktemp -d)
git archive 3f74f004c43896406c6972f68c2c0affe5e4f552 | tar -xf - -C "$v5"
git archive dac8c242c5c492bfc727873bfc44571cd5de8485 | tar -xf - -C "$v3"
(cd "$v5" && "$py" -B -m tools.build.sql "$sdk")
(cd "$v3" && "$py" -B -m tools.build.sql "$sdk")
"$py" -B -m tests.server.check_sql_preview "$sdk" \
  "$v5/out/release/naxus-dbms" "$v3/out/release/naxus-dbms"
```

### 結果と未確認事項

DBMS e8ef7cc を基点とする開発版を macOS arm64 の Debug・Release で確認しました。

- `tests/server/check_sql_preview.py` で新規 DB のユーザー表が実行前後とも0件であることを確認しました。別の試験では3表を用意し、11件の変更文、5検索とその5計画を通常適用した独立 DB と比較しました。自動確定11回、一括取引1回で最終差分が一致しました。PostgreSQL 19.0 と比較した5検索は重複数と NULL を含めて一致しました。ORDER BY は通常版と同じく拒否します。
- 隔離中に停止点を置き、試験側で親のノードと子の追記から木を読み、採番・定義・全行・索引を期待値と照合しました。追加・更新・削除の順で、行は 2・2・2、定義キーは 4・1・3、索引項目は 8・0・3、管理キーは 0・1・0 でした。元 DB の SQL_FORMAT、公開情報、ノード、両 WAL は全バイト一致しました。
- 同じ行の値2を隔離側で7、元 DB の別接続で9に変更しました。隔離側で7を読み、元 DB の seq は1だけ進み、全キーは別接続の更新だけを行った対照 DB と一致しました。再観測だけが競合する場合は null を確認しました。
- 読取・変更・管理の3権限で直接 API と CLI を照合しました。文位置、明示取引、未完了、入力と結果の上限、64操作と128 KiB、差分と追記の縮小予算、復旧待ちの拒否、切断、短縮した期限、WAL 同期前後の停止、実行側と読取担当の強制終了、再起動、旧版に本文を送らないこと、応答喪失後の再送がないことを検査しました。
- [既存の22モジュール](#検証手順と結果)、分岐と preview の2モジュール、記事のバックグラウンド復旧と読取の3モジュールが成功しました。合計27モジュールです。記事の試験補助 `research/cache/article_read.py` の差込位置を M29.9.2 以降の RowPolicy に合わせ、`tests.recovery.check_article_background` に加えて `tests.regression.check_article_demand` と `tests.regression.check_article_read` も実行しました。各モジュールは上記と同じ `"$py" -B -m` に続けて指定します。通常版 SQL の記事依存はありません。
- 本節は M29.9.6.2 時点での集計までの試験です。Linux、電源断、長時間運転、実容量を使い切る条件、操作別の速度は未検証です。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。正式採用には操作別に PostgreSQL 同等以上を求めます。

## M29.9.6.3 列別の変更と検索結果・実行計画の比較

`--sandbox --diff -f` は、変更された定義と行を列単位で表示します。さらに `--compare` に SELECT を渡すと、同じ文をファイル実行の直前と正常終了後にそれぞれ1回実行し、結果と計画を比較します。`--compare` は最大16回まで指定できます。比較のための読み取りは隔離側で行います。

### 実行例

[起動手順](#起動する)の直後に**試験用の空の DB** を使います。最初の `setup.sql` だけは通常実行で試験データを登録します。`change.sql` は隔離側で実行します。

```sh
cat > "$base/setup.sql" <<'SQL'
CREATE TABLE bins(id INTEGER PRIMARY KEY, qty INTEGER);
INSERT INTO bins VALUES(1,7),(2,7),(3,NULL);
SQL
"$bin" -d "$dir" -f "$base/setup.sql" < "$base/admin"

cat > "$base/change.sql" <<'SQL'
ALTER TABLE bins ADD COLUMN available INTEGER DEFAULT 1;
UPDATE bins SET qty=8 WHERE id=1;
CREATE INDEX qty_ix ON bins(qty);
SQL
"$bin" -d "$dir" --sandbox --diff -f "$base/change.sql" \
  --compare 'SELECT qty FROM bins' \
  --compare 'SELECT id FROM bins WHERE qty=7' \
  --compare 'SELECT id FROM bins WHERE qty=99' < "$base/admin"
"$bin" -d "$dir" -c 'SELECT * FROM bins' < "$base/read"
```

変更された3行のうち、id=1 は qty が7から8になり、全行に available が1で追加されます。合計4セルが変わります。最後に元 DB で参照できる列は id と qty のままです。

| 比較 | 検索結果の変化 | 計画の変化 |
|---|---|---|
| 1　qty の一覧 | 7 が2件から1件、8 が0件から1件。NULL は1件のまま | TableScan のまま |
| 2　qty=7 の主キー | 1 が消え、2 が残ります | TableScan から IndexLookup |
| 3　qty=99 の主キー | 変更前後とも0件 | TableScan から IndexLookup |

### v6 の要求と応答

認証応答の `previewVersion` が6で `previewDetails` が true の場合は次のように要求できます。`details` と `compare` はどちらも `diff:true` が必要です。旧クライアント向けに省略時は従来の件数だけを返します。分割時は最初のフレームだけに指定します。

```json
{"v":6,"op":"preview","id":"p1","sql":"UPDATE bins SET qty=8 WHERE id=1;","diff":true,"details":true,"compare":["SELECT qty FROM bins"]}
```

`--json` で同じ形式の応答を取得できます。`diff` の格納キーの件数、ファイルの `results`、確定回数は従来どおりです。比較用 SELECT と最終状態を読むための内部取引は、ファイルの文数や確定回数に含みません。

#### 列ごとの変更

- `details.schema` は表、列、索引、制約の追加・変更・削除です。`tableId` と `kind` と `id` で識別します。表は名前、列は名前・型・NULL 許可・既定値、索引と制約は列 ID、参照先、依存関係や CHECK 式を持ちます。名前が同じでも再作成すると別の ID です。
- `details.rows` は表 ID と主キーで照合した行の最終差分です。`columns` の各要素に `columnId`、前後の列名、値、変更の由来と文番号を記録します。`before`・`after` のキーが欠けている側にはその行または列が存在しません。存在して値が SQL NULL の場合はキーがあり値が `null` です。通常表示では `<absent>` と `NULL` を使い分けます。
- `source` は `insert`、`default`（INSERT の DEFAULT）、`update`、`backfill`（追加列の既定値）、`implicitNull`（既定値なしの追加列）、`dropColumn`、`delete`、`dropTable` のいずれかです。`statement` は対応するファイル内の文番号です。既定値と同じ値を明示的に代入した場合も、最後の代入を記録します。
- `details.changedCells` は増減を含む全変更セル数です。追加行と削除行では主キーも含めます。改名だけなら定義に現れます。列を追加してから削除し、最終的な各値が元と等しければ、格納形式の世代が変わっても変更セルは0です。途中経過やロールバックした変更は表示しません。

例えば id=1 の qty については次の要素が返ります。文番号は上の `change.sql` のものです。

```json
{"columnId":2,"statement":2,"source":"update","beforeName":"qty","before":7,"afterName":"qty","after":8}
```

#### 検索結果と計画

`comparisons` は指定順で、`comparison` は1から始まります。成功した側の `before`・`after` には `columns`、`rowCount`、`plan` があります。両側が成功すると列名・型・位置の変化が `columnsChanged`、計画全体の変化が `planChanged` に入ります。`planChanges` は差のある項目ごとに、問い合わせブロックの番号 `queryId`、参照先の位置 `source`（ブロック全体の変更では省略）、項目名、前後の値を返します。いずれの番号も0始まりで、EXPLAIN の順序に対応します。例えば上の比較2では次の3項目が変わります。

```json
[
  {"queryId":0,"source":0,"field":"node","before":"TableScan","after":"IndexLookup"},
  {"queryId":0,"source":0,"field":"columnId","after":2},
  {"queryId":0,"source":0,"field":"indexId","after":1}
]
```

| `status` | 解釈 |
|---|---|
| `compared` | 列数と各位置の型が一致しました。列名だけが変わっても値を比較します。`rowsChanged` は値か重複数が変わったかを表します。`addedRows` と `removedRows` は重複分も含む増減数です。 |
| `incompatible` | 列数または型が異なります。列と計画は示し、行の一致・不一致は判定しません。 |
| `unavailable` | 片側以上で表や列が見つからない、列が曖昧、型や集約が不適合、ゼロ除算、数値範囲外などが発生しました。該当側に `error` を残します。0行や差分なしとして扱いません。 |

`changes.items` は行の全列と、変更前後の出現回数です。例えば `{"row":[7],"before":2,"after":1}` は7が1件減ったことを表します。NULL、真偽値、整数、BIGINT と NUMERIC の10進文字列を列の型に従って比較します。ORDER BY は引き続き未対応です。計画は実行時のプランナーが選んだ内容です。計画が変わったことだけでは速度の改善を判定できません。

#### 上限と失敗の扱い

- 比較用 SQL は1件につき SELECT 1文、8,192バイトまでです。空配列、変更文、複数文、明示取引、バックスラッシュコマンドは拒否します。`compare` 配列全体は JSON の空白を詰めた表現で32,768バイト以内です。
- 各比較の片側の結果と計画、最終応答にはそれぞれ既存の65,536バイトのフレーム上限があります。最終応答の `details.schema`、`details.rows`、各 `changes` は `count` が総数、`items` が表示例、`omitted` が省略数です。`changes.count` は出現回数の変わった異なる行の数です。例は定義・行・比較値の単位で省略します。総数の確定に必要な検索結果や必須の計画が上限を超える場合は LIMIT_EXCEEDED で終了します。
- 列の変更元の記録は524,288件までです。変更キー数、保持する変更前の値、取引、期限、回収の条件は[隔離実行の上限](#差分の単位と上限)を維持します。上限超過で取引を分割しません。
- 比較中に構文・容量等で要求全体が失敗すると `error.comparison` と `error.phase`（`before` または `after`）を返します。ファイル自体のエラーは従来の文番号と位置で返します。失敗時は途中の差分を返しません。結果不明の場合は自動再送しません。
- M29.9.6.2 のサーバーでは `--diff` は従来の集計のみです。`--compare` を指定した場合は SQL を送る前に UNSUPPORTED として終了します。旧サーバーで通常実行に切り替える処理はありません。

### 比較試験の再現と結果

`naxus-dbms` の開発版（基点 e8ef7cc）で、2026年12月26日に macOS arm64 の Debug・Release を確認しました。試験は専用の一時 DB を使います。

```sh
py=.work/layout312/bin/python
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.server.check_sql_compare .work/sdk
```

M29.9.6.2 の実行ファイルを保存している場合は、上記試験の末尾にそのパスを加えると、旧 CLI と新サーバー、新 CLI と旧サーバーを検査できます。今回の検査では変更前に保存した Release 版を使いました。`mise run test-sql` にも比較試験を追加しました。旧版実行ファイルを用いる検査は個別実行です。

- 読取・変更・管理の鍵を使い、直接 API と CLI の成功、拒否、文番号、応答内容を比較しました。通常適用した別 DB で8本の SELECT と EXPLAIN を変更前後に実行し、列・全行の出現回数・計画全体が一致しました。同じ8本を PostgreSQL 19.0 とも比較しました。NULL、重複、集約、真偽値、LEFT JOIN、IN を含みます。
- 結合の右側と IN の副問い合わせでそれぞれ参照先と問い合わせブロックの変更位置を確認しました。試験用ビルドでストレージに渡すキー範囲も照合しました。qty=7 が2件ある表で索引だけを作った場合、検索結果は同じで、全表の範囲走査から索引の等値範囲と主キー2件の参照に変わりました。上記の CLI 例も空の試験 DB から実行しました。開始時と終了時の元 DB の世代はともに2で、元の3行と2列が残りました。
- 改名、同名再作成、既定値と明示代入、NOT NULL・主キー・UNIQUE・CHECK・外部キー、列の一括変換、主キーが先頭以外の表、符号付き整数の両端、ROLLBACK、同値復帰を確認しました。800行の追加では1,600セルの総数を保持したまま表示例を省略しました。比較用 SELECT 自体の結果が上限を超えた場合には失敗を確認しました。
- 並行更新の試験では隔離側が7を8に変更し、別の書き手が同じ行を9にしました。比較は7から8の変化だけを返しました。元 DB の世代が1だけ進み、全キーが9への更新だけを行った対照 DB と一致しました。他の書き手がいない試験では SQL_FORMAT、公開情報、ノード、両 WAL の全バイトが一致しました。
- 切断・再起動・WAL 同期中の停止・変更元の縮小予算・不整合な応答・旧版互換も確認しました。既存27モジュールと比較試験の計28モジュールが合格しました。既存の `check_sql_preview` で模擬サーバーに接続する CLI が一度15秒でタイムアウトしました。モジュールの再実行と、その模擬サーバー試験を Debug・Release で各5回繰り返した際には再現しませんでした。原因は未特定です。
- Linux、電源断、長期運転、操作別の性能は未検証です。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。正式採用には操作別に PostgreSQL 同等以上を求めます。

## M29.9.6.4 容量と実行時間の上限・隔離領域の回収

### 上限を下げて実行する

上限は隔離実行1件に対して働きます。既定は64 MiB と5分です。[前節の bins の例](#実行例)で、次のように8 MiB と10秒に短縮できます。

```sh
"$bin" -d "$dir" --sandbox --diff -f "$base/change.sql" \
  --compare 'SELECT qty FROM bins' --max-bytes 8388608 --timeout-ms 10000 \
  --json < "$base/admin"
```

直接 API は認証応答で `previewVersion:6` と `previewLimits:true` を確認し、最初の要求に指定します。

```json
{"v":6,"id":"p1","op":"preview","sql":"UPDATE bins SET qty=8 WHERE id=1;","maxBytes":8388608,"timeoutMs":10000}
```

| CLI | v6 の項目 | 省略時の値・最大値 | 数える範囲 |
|---|---|---:|---|
| `--max-bytes` | `maxBytes` | 67,108,864 バイト | 所有記録、追記ファイル全体、新旧の公開情報、WAL が共存する時点の通常ファイルの論理長 |
| `--timeout-ms` | `timeoutMs` | 300,000 ms | 先頭要求の受理から継続受信、前比較、全 SQL、後比較、差分作成までの経過時間 |

どちらも1以上の整数です。範囲外や継続フレームでの指定は INVALID_INPUT です。CLI では `--sandbox` と組み合わせ、同じ項目は1回だけ指定できます。制限を指定して未対応サーバーに接続した場合は本文を送信せず UNSUPPORTED を返します。指定を省くと従来の v6 とも接続できます。通常の SQL v5 と旧 DB の明示移行には変更がありません。

- 初期の所有記録は64バイト、初期の公開情報は84バイトです。合計148バイト未満の指定は領域を作る前に拒否します。ノードの追記量は取引ごとに累積します。途中で確定しても上限はリセットされません。元 DB と共有する既存ノード、物理ブロックの丸め、ディレクトリ、プロセスのメモリは含みません。入力、差分の保持量、検索作業領域、応答、変更列と内部操作数にはそれぞれの既存上限が適用されます。
- 元 DB のノード増分が64 MiB を超えるか、元 DB または一時領域を置くファイルシステムの空きが64 MiB を下回る場合は隔離処理を中止します。作成・書込前には今回必要な新規ファイル分も見込みます。確認は予約を伴わず、並行する更新によって検査間隔内にも容量は変動します。元 DB の更新を拒否したり、親のファイルを縮めたりしません。
- 期限は単調時計で管理し、文が進んでも延長しません。先頭フレームを受信し終える前の待ち時間と CLI でのファイル読み込みは含みません。読取担当が期限の残り時間と50 ms のうち短い方を使って待機します。切断、実行担当の終了と容量を定期確認し、非同期の停止でも対象の隔離実行だけを終了させます。OS の入出力や終了待ち、領域回収、応答の送信に要する時間までを保証するものではありません。応答送信の待ち時間は別に最長1秒です。

### 失敗時の扱いと回収

容量超過は LIMIT_EXCEEDED、期限切れは PREVIEW_TIMEOUT です。WAL の書き込み開始を通知し得る段階から確定確認までの中断は OUTCOME_UNKNOWN を優先し、CLI の終了値は2です。応答消失時も自動再送しません。途中の結果や差分は返さず、`completedStatements` と `confirmedCommits` に隔離側で確認済みの件数だけを返します。実行中の文は文番号と開始位置、比較中は比較番号と `before` または `after` で識別できます。継続受信中や文の間など、対象の文がない場合は文位置を付けません。

通常終了では領域回収を確認してから成功を返します。クライアントを中断するには CLI で Ctrl+C、直接 API では接続を閉じます。強制終了で所有記録が残った場合は次回の起動または隔離実行で回収します。稼働中の領域は BUSY です。所有記録の不整合、未知のファイル、シンボリックリンク、複数のハードリンク、権限の不一致がある場合は領域を残し、次の隔離実行を STORAGE_ERROR で拒否します。通常の SQL は引き続き利用できます。所有記録がない空ディレクトリも管理者の確認が必要です。[設計理由](../../adr/dbms/0029-sql.md#m29964隔離領域の容量実行期限回収)を参照してください。

### 上限と回収の再現手順

`naxus-dbms` 直下で専用の SDK と一時 DB を使います。`mise run test-sql` にも追加しました。

```sh
py=.work/layout312/bin/python
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.server.check_sql_preview_limits .work/sdk
```

M29.9.6.3 の Release 実行ファイルを保存してある場合は最後のコマンドの末尾にそのパスを加えると旧版との双方向接続も確認します。今回は変更前に保存した `.work/step3/naxus-dbms` を使いました。障害注入は試験モジュールが別途ビルドする試験版だけで動きます。

2026年12月26日、macOS arm64、DBMS e8ef7cc を基点とする Debug・Release で以下を確認しました。

| 検査 | 観測した結果 |
|---|---|
| 容量の境界 | `shelves(k,qty)` の3行と二次索引を用意し、主キー4の数量を7から8へ変更しました。公開直前の全ファイルを試験側で集計すると、所有記録64、追記1,039、旧公開情報84、新公開情報156、両 WAL 合計204で計1,547バイトでした。読取時の148、更新時の1,547は成功し、各1バイト減で拒否されました。 |
| 書き込み前の拒否 | WAL 同期時の強制終了を設定しても、容量超過時は LIMIT_EXCEEDED で確認済み確定は0でした。初期の空き不足、確定時の空き不足、2文目の累積超過、単一取引、3権限の API・CLI、上限値と不正な指定を確認しました。 |
| 期限 | 継続受信を150 ms で中止し、領域が未作成であることを確認しました。550 ms の期限で前後の SELECT、ファイル2文目、確定後の実行担当、公開直前のエンジンを停止しました。後二つは SIGSTOP を使い、前者は確定1件の PREVIEW_TIMEOUT、後者は確定確認0件の OUTCOME_UNKNOWN でした。CLI では350 ms で同じ区別を確認しました。 |
| 切断と強制終了 | 20秒の期限を待たず、接続切断、CLI の SIGINT、実行担当の SIGKILL で停止中の子を含めて回収しました。元 DB のロックを別途取得し、SQL_FORMAT、公開情報、全ノードと両 WAL が全バイト一致しました。 |
| 回収の中断 | 所有記録作成後、記録移動後、分岐先削除後の各停止点で2回ずつ再起動しました。両担当を強制終了した後もエンジンが保持するロックで領域が保護され、使用終了後は回収できました。所有記録の切り詰めや識別子の改変、異物、リンク、権限不一致では既知のファイルも残りました。 |
| 親の増分と互換性 | 親の増分の許容値を試験版だけ0に下げ、実行担当を停止したまま親を更新しました。隔離側の7から8への変更は残らず、親は世代が1だけ進み、7から9への更新だけを行った対照 DB の全キーと一致しました。旧版と新旧両方向で通信し、旧所有記録の回収も確認しました。 |

既存28モジュールに `tests.server.check_sql_preview_limits` を加え、計29モジュールを直列で実行してすべて合格しました。比較対象の8検索は変更前後とも通常実行と PostgreSQL 19.0 に対して NULL と重複数を含めて一致し、計画は通常の EXPLAIN と一致しました。旧版接続、明示移行、共有木と WAL、記事の既存回帰も含みます。上記の CLI 例を Release で実行すると隔離側の確定は3件、変更は4セルで、元 DB は世代2のまま全ファイルが一致し、一時領域は残りませんでした。

試験中に、停止中の子を終了済みと判定する経路と、切断が POLLHUP だけでは分からない経路を確認しました。前者は終了理由を検査し、後者はソケットの終端を直接確かめるように修正しました。修正前の切断試験で試験用の元 DB が先に片付けられた1件は、排他取得後に所有記録と全ファイルの inode を照合して個別に回収しました。修正後は停止中の子がいる切断試験でも自動回収を確認しました。

空き不足には障害注入を使い、実ディスクの使い切り、電源断、Linux、長期運転、性能は未検証です。GPU 追加検証と M29.5 の性能測定は行っていません。正式採用には操作別に PostgreSQL 同等以上を求めます。

## M29.9.7 権限・中断・復旧・互換性

DBMS の公開版 7855b6e を基準に、macOS arm64 で確認しました。ユーザー表が0件の DB から開始し、試験用の SQL と独立した期待値は naxus-dbms の tests/ に置きます。[判定の根拠](../../adr/dbms/0029-sql.md#m2997-中断時の結果判定と復旧)も参照してください。

### M29.9.7.1 権限と取引失敗

`tests.server.check_sql_access` は通常 v5 の直接 API と対話 CLI に同じ文と要求 ID を渡し、応答全体を照合します。隔離 v6 の直接 API と `--sandbox -f` では、専用の世代と外側の応答形式が異なるため、文の結果・計画・取引状態・失敗位置・確定回数を検査します。

| 操作 | 読取 | 変更 | 管理 |
|---|---|---|---|
| SELECT、EXPLAIN SELECT | 許可 | 許可 | 許可 |
| INSERT、UPDATE、DELETE | 拒否 | 許可 | 許可 |
| CREATE・ALTER・DROP TABLE、CREATE・DROP INDEX | 拒否 | 拒否 | 許可 |
| 通常 API の inspect と CLI の一覧・定義・索引参照 | 許可 | 許可 | 許可 |

- 3権限×10操作と通常のメタデータ参照を確認しました。権限不足なら、存在しない表への DELETE と DROP TABLE も PERMISSION_DENIED です。不正な32バイト鍵は AUTH_FAILED で切断し、31バイトで送信を終えた直接接続は応答せず閉じました。CLI はどちらも認証失敗です。認証失敗の応答に定義が含まれず、検査した出力に鍵が出ないことを確認しました。
- 取引途中での権限拒否・制約違反・構文エラー・要求項目不正・版変更で failed になり、COMMIT は TRANSACTION_ABORTED、元の版の ROLLBACK で idle に戻りました。同じ接続で変更前の値を再読込できました。
- 変更鍵で UPDATE、DROP TABLE、DELETE を順に実行すると2文目で停止します。通常の `-f` では最初の変更だけが残り、`--single-transaction` では全体を破棄します。隔離実行では確認済みの確定はそれぞれ1件と0件で、元 DB は変化しません。
- `tests.unit.check_sql_tokens` は Statement.execute（旧 App.execute）の比較演算子と比較値を読み、対応する C の列挙名との一致を一時ビルドで検査します。実際の字句走査も通し、ROLLBACK 直前の列挙子追加によるずれを検出しました。判定順や記法を変更したときは検査も見直します。[DBMS-0004](../../issues/active/dbms/0004-sql-token-contract.md) の定義一元化は別工程です。

### M29.9.7.2 通常の確定と中断

`tests.recovery.check_sql_interrupt` は3表から始め、索引・表の削除、列追加と改名、索引・制約追加、行変更の11文を1回の COMMIT にまとめます。既存の [12停止点](#検証手順と結果)に加え、試験ビルドで次の2か所に待機点を置きました。

| 待機点 | 直接 API 切断・ファイル CLI の SIGINT・セッションの SIGKILL 後の復旧結果 |
|---|---|
| NX_SQL_BARRIER。確定処理をエンジンに渡す前 | 3ケースとも旧世代。変更なし |
| NX_SQL_PEAK。WAL とデータの同期後、公開情報の置換前 | 3ケースとも新世代。全変更を一度だけ反映 |

各ケースで2度再起動し、token・seq、全定義・行・二次索引、両 WAL の空き、検査値と使用・空き領域を照合しました。セッションの強制終了時は両地点で CLI が OUTCOME_UNKNOWN、終了値2、確認済み確定0件を返しました。CLI 自体の SIGINT はシグナル終了でした。

応答が欠けた UPDATE について、次の2通りを再現しました。

1. WAL の途中で停止し、復旧後に別の書き手が値を6、9と変更しました。
2. 値7への変更が確定して応答途中で停止し、復旧後に別の書き手が値を9に変更しました。

どちらも最初の CLI は終了値2で後続の DELETE を送りませんでした。独立した DB ごとに元の token を維持し、最終的な seq の増分は2、定義・全行・索引の全キーと値は一致しました。照合だけで当初の要求の確定を特定できない例です。

### M29.9.7.3 隔離側の確定と元 DB

`tests.recovery.check_sql_preview_interrupt` では同じ行を7、8に変更して隔離側で2回確定し、続く11文の取引の COMMIT で停止しました。`NX_PREVIEW_PEAK` と `NX_SQL_PEAK_SEQ=3` を組み合わせ、3回目の公開直前だけ待機させます。

- 直接接続の切断、CLI の SIGINT、直接 API と CLI それぞれのエンジン強制終了、実行担当の強制終了による応答喪失、期限切れの6ケースを、通常の並行更新の有無で計12ケース実行しました。
- エンジン強制終了と期限切れの応答は隔離側の OUTCOME_UNKNOWN でした。完了14文・確定確認2回、15文目の COMMIT を示し、途中の結果・差分・比較はありません。応答自体を失った CLI は回数を付けず、終了値2でした。
- 並行更新なしでは元 DB の保存ファイルが全バイト一致しました。並行時は同じ行を9にした通常更新だけで世代が1進み、別の対照 DB の全キー・値と一致しました。領域回収と固定の解放を確認し、2度の再起動後も再び隔離実行できました。

### M29.9.7.4 旧版・明示移行

`tests.server.check_sql_compat` で v1 の定数式と表操作の拒否、v2〜5 の権限拒否、v3〜5 の取引中の異なる版での ROLLBACK 拒否を確認しました。v2〜5 と隔離実行の中間版2本で、旧 CLI と新サーバー、新 CLI と旧サーバーを照合しました。模擬サーバーでは隔離未対応4版、比較未対応1件、上限未対応2件の計7件で、認証後に SQL 本文を送信せずに終了しました。

`tests.server.check_sql_migrate` では形式1から別 DB の形式2へ明示移行し、列と索引を追加しました。旧 v3 CLI で値9を書いた後、一括取引の2文目の主キー重複で全体を拒否し、再起動後も元の世代と索引を保持しました。修正した2文を1回で確定し、再起動後に索引で値11の2行を取得し、値9は0件でした。移行元の保存ファイルは全バイト一致しました。

### 全回帰の再現手順

現在は DBMS 直下の [`mise run test` で全機能回帰](sql-regression.md)を実行できます。以下の SQL の検査に加え、記事取引、ストレージ、組み込み KV・SQL、公開版との互換性、障害時の復旧、Ubuntu での復元も含みます。[現行版の処理時間と前回の PostgreSQL 比較](sql-current-steps.md)も記録しています。

[固定 SDK と比較環境](#検証手順と結果)を使用します。既存の DB に接続する必要はありません。旧版 v2〜5 は各コミットの `git archive` を下記の対応する空ディレクトリに展開し、各ルートで同じ固定 SDK の絶対パスを引数に `tools.build.sql` を実行します。M29.9.6.2 と .3 は一括コミット前の保存済み Release を使用しました。

| 保存先 | SHA-256 |
|---|---|
| .work/step2/naxus-dbms | `3aeffa27c688d10867fd19751fffadb0bb54e5cd2bf282db0e3fe86090a98843` |
| .work/step3/naxus-dbms | `6ebf0c65b87f795e250ad38ac6df6d59c1464bf78be059004b7e529cbf5d604c` |

中間版を用意できない場合、check_sql_preview_limits と check_sql_compare の最後の引数、check_sql_compat の末尾2引数を省略できます。その場合、中間版との通信は未検証です。`mise run test-sql` は旧版を必要としない SQL の試験を実行します。以下は naxus-dbms 直下で実行する全回帰です。他の高負荷試験と時間を分けます。

```sh
set -eu
py=.work/layout312/bin/python
v2=.work/6bf834a/out/release/naxus-dbms
v3=.work/dac8c24/out/release/naxus-dbms
v4=.work/e442e96/out/release/naxus-dbms
v5=.work/3f74f00/out/release/naxus-dbms
p2=.work/step2/naxus-dbms
p3=.work/step3/naxus-dbms
"$py" -B -m tools.build.build .work/sdk
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.server.check_sql_preview_limits .work/sdk "$p3"
"$py" -B -m tests.server.check_sql_compare .work/sdk "$p2"
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.concurrency.check_sql_branch .work/sdk "$v5"
"$py" -B -m tests.server.check_sql
"$py" -B -m tests.server.check_sql_tables
"$py" -B -m tests.server.check_sql_transactions
"$py" -B -m tests.server.check_sql_alter
"$py" -B -m tests.server.check_sql_indexes
"$py" -B -m tests.server.check_sql_schema
"$py" -B -m tests.server.check_sql_queries
"$py" -B -m tests.server.check_sql_plans .work/sdk
"$py" -B -m tests.server.check_sql_query_sessions "$v4"
"$py" -B -m tests.server.check_sql_query_limits
"$py" -B -m tests.server.check_sql_standalone .work/sdk "$v2"
"$py" -B -m tests.recovery.check_sql_wal .work/sdk
"$py" -B -m tests.recovery.check_sql_catalog
"$py" -B -m tests.server.check_sql_migrate "$v3" .work/sdk
"$py" -B -m tests.concurrency.check_sql_tree .work/sdk
"$py" -B -m tests.integration.check_articles
"$py" -B -m tests.integration.check_article_api
"$py" -B -m tests.server.check_server
"$py" -B -m tests.regression.check_article_index
"$py" -B -m tests.concurrency.check_transactions
"$py" -B -m tests.recovery.check_tree_wal .work/sdk
"$py" -B -m tests.server.check_sql_preview .work/sdk "$v5" "$v3"
"$py" -B -m tests.recovery.check_article_background
"$py" -B -m tests.regression.check_article_demand
"$py" -B -m tests.regression.check_article_read
"$py" -B -m tests.unit.check_sql_tokens
"$py" -B -m tests.server.check_sql_access
"$py" -B -m tests.server.check_sql_compat "$v2" "$v3" "$v4" "$v5" "$p2" "$p3"
"$py" -B -m tests.recovery.check_sql_interrupt .work/sdk
"$py" -B -m tests.recovery.check_sql_preview_interrupt .work/sdk
```

### 結果と未検証範囲

2026年12月26日、Python 3.12.16、json-c 0.19、PostgreSQL 19.0 と固定 SDK で上記の2ビルド、既存29モジュールと追加5モジュールを直列実行し、全34モジュールが合格しました。追加した4本の実行試験は Debug・Release の両方で、字句の照合は一時 C プログラムで確認しました。通常版の両実行ファイルに試験用の待機点名が含まれないことも確認しました。

- 分岐元が0・512・8,192行の各条件で、分岐開始時のノード読取と子の追記はどちらも0バイトでした。元の世代のメタデータ読取はそれぞれ124・220・732バイトです。
- 通常の共通54検索、隔離実行前後の8検索は PostgreSQL と一致しました。順序を指定しない検索は NULL と重複数を含む多重集合で比較し、計画は通常実行の EXPLAIN と実際の走査先で照合しました。M29.9.6.3 で一度発生した模擬サーバーのタイムアウトは今回の全回帰では発生していません。原因は未特定です。
- SQL 単独ビルド、既存の共有木・WAL、記事サーバーと記事の回帰も合格しました。プロセス停止試験の範囲は macOS arm64 です。M29.9.7 時点では Linux、電源断、実ディスクの使い切り、長期運転、操作別の性能は未検証でした。DBMS-0001〜0003 は継続します。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。正式採用には操作別に PostgreSQL 同等以上を求めます。
