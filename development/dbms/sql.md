# M29.9.2　空の SQL DB・永続カタログ・ユーザー定義表

[設計判断](../../adr/dbms/0029-sql.md)・[ストレージの統合試験](integration.md)・[既存の記事サーバー](server.md)・[正式採用の条件](architecture.md#正式採用の判定方法)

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
| 標準入力または --key-fd | SELECT、表一覧、定義参照 |
| --write-key-fd | 読取と INSERT |
| --admin-key-fd | 読取・INSERT と CREATE TABLE |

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
- INSERT INTO 表名 VALUES は定義順の1行に整数リテラルまたは NULL を指定します。SELECT では全列か指定列を返し、WHERE は主キーと整数の等値条件に限ります。結果の順序は保証しません。
- FROM のない SELECT は従来の整数式、括弧、単項正負、乗除、加減、複数の式と AS に対応します。除算は0方向に丸めます。行コメントと入れ子のないブロックコメントを使えます。
- 1要求1文、1文ごとの自動確定です。SQL は8,192バイト、要求 ID は1〜64バイト、式の再帰深度は64、JSON 本体は65,536バイトまでです。結果超過は LIMIT_EXCEEDED で、部分行は返しません。サーバーの受信待ちは60秒、接続ワーカーは最大8です。
- 文字列列、パラメーター、列指定・複数行 INSERT、一般の WHERE、ORDER BY、UPDATE、DELETE、明示取引、ALTER、DROP、任意索引、EXPLAIN、隔離差分は後続です。

## API と変更結果

sql.sock に接続して最初に鍵の32バイトだけを送ります。以降は4バイトのビッグエンディアン長と UTF-8 JSON の組です。認証成功時は `{"v":1,"ok":true,"maxVersion":2}` を受け取ってから要求を直列に送ります。失敗時は AUTH_FAILED を返して切断します。API v1 は従来の整数式だけを実行します。新しい CLI は v2 を使います。以下はそれぞれ独立した要求です。

```json
{"v":2,"id":"1","op":"inspect"}
{"v":2,"id":"2","op":"inspect","table":"bins"}
{"v":2,"id":"3","op":"execute","sql":"SELECT qty FROM bins WHERE id=1"}
```

- 空表も columns に列名と型を含み、rows は [] です。inspect は一覧で表 ID と名前、単表では表 ID、列 ID、列名、型、NULL 可否、主キーの有無を返します。
- 表の読取は generation を返します。変更成功は command、開始世代 before と確定世代 generation、INSERT では affected も返します。token と seq は10進文字列です。変更成功時は token が一致し、seq が1増えます。--json は1文1行です。
- 認証後の権限不足は PERMISSION_DENIED、未作成表・未知列は UNKNOWN_TABLE・UNKNOWN_COLUMN、重複定義は DUPLICATE_TABLE・DUPLICATE_COLUMN、主キー重複は DUPLICATE_KEY、非 NULL 制約違反は NOT_NULL です。世代競合は GENERATION_CONFLICT、ロック競合は BUSY です。競合後は新しい世代で条件を再評価します。byteOffset は SQL 先頭を0としたバイト位置です。
- CLI は成功0、確定した失敗1、結果不明2です。変更送信後に応答消失・破損・要求 ID 不一致・世代矛盾があれば OUTCOME_UNKNOWN、retryable=false で停止します。対話の先行エラーより結果不明を優先します。変更は自動再送しません。
- 新しい接続で `\d bins` と `SELECT * FROM bins WHERE id=1` などを実行し、世代・定義・対象行を照合してください。世代の前進だけで成功と断定できません。他の書き手と区別できなければ不明のままです。要求 ID は重複排除を保証しません。

## 検証手順と結果

固定 SDK と Python 環境を用意し、pg_config が PostgreSQL 19.0 を参照する状態で実行しました。試験は一時 DB と専用ソケットを使用します。障害注入は一時ビルドだけに含めます。

```sh
set -e
py=.work/layout312/bin/python
"$py" -B -m tests.concurrency.check_sql_tree .work/sdk
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.server.check_sql
"$py" -B -m tests.server.check_sql_tables
"$py" -B -m tests.recovery.check_sql_wal .work/sdk
"$py" -B -m tools.build.build .work/sdk
"$py" -B -m tests.integration.check_articles
"$py" -B -m tests.integration.check_article_api
"$py" -B -m tests.server.check_server
"$py" -B -m tests.regression.check_article_index
"$py" -B -m tests.concurrency.check_transactions
"$py" -B -m tests.recovery.check_tree_wal .work/sdk
```

macOS arm64 で上記の試験が成功しました。以下の件数は SQL の Debug・Release それぞれの結果です。

| 試験 | 確認したこと |
|---|---|
| check_sql_tree | システム情報と2表各203行を混在させ、主キー最小・最大、負数・0、同一主キーを分離しました。定義と2表を同一内部取引で変更し、10か所で停止しました。旧読者、全行、世代、空き領域の独立検査が一致しました。 |
| check_sql・check_sql_tables | PostgreSQL と4本の整数式および2表の行を照合しました。実ソケット、対話と疑似端末、-c、--json、v1、v2、空表、再起動、3権限、拒否後の不変性、主キー位置、NULL、128列、結果上限と超過後の点検索を確認しました。 |
| check_sql_wal | 初期化中断2か所、同時作成、同一キーと別表での世代競合、WAL 前の切断、不正応答と自動再送なしを確認しました。CREATE と INSERT を各12か所で停止し、2回の再起動で部分反映・二重確定がないことを検査しました。 |
| 独立ビルド | examples/ と kv-bulk を置かずに SQL 版をビルドし、空の一覧から2表を作成して再読取しました。 |

停止時は tx-staged と wal-half が旧世代、wal-sync 以降および応答前・途中が新世代でした。tx-staged では SQL セッションがログ開始前の終了を確認でき、失敗1でした。wal-half 以降の応答欠落は結果不明2でした。プロセス停止の試験です。電源断、Linux での SQL 実行、長期運転、性能は未検証です。

DBMS-0001〜0003 は未解決です。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。操作別に PostgreSQL 同等以上という正式採用条件を維持します。
