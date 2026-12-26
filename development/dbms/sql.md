# M29.9.4　表変更・二次索引・制約と依存関係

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
| 標準入力または --key-fd | SELECT、表・索引一覧、定義と依存関係の参照、読取取引 |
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
- INSERT INTO 表名 VALUES は定義順の1行以上に整数リテラル、NULL、v4 では DEFAULT も指定できます。SELECT は全列か指定列を返します。v4 では任意の1列と整数の等値条件を扱います。v2・v3 では主キー等値に限ります。結果の順序は保証しません。
- FROM のない SELECT は従来の整数式、括弧、単項正負、乗除、加減、複数の式と AS に対応します。除算は0方向に丸めます。行コメントと入れ子のないブロックコメントを使えます。
- 1要求1文、明示取引の外では1文ごとの自動確定です。SQL は8,192バイト、要求 ID は1〜64バイト、式の再帰深度は64、JSON 本体は65,536バイトまでです。結果超過は LIMIT_EXCEEDED で、部分行は返しません。サーバーの受信待ちは60秒、接続ワーカーは最大8です。
- 文字列列、パラメーター、列指定 INSERT、一般の WHERE、ORDER BY、主キー変更、SAVEPOINT、型変更、複合索引、EXPLAIN、隔離差分は後続です。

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
| 索引 | CREATE INDEX 名前 ON 表(列) と DROP INDEX 名前に対応します。列値と主キーの組で重複値や NULL を区別します。SELECT の非主キー等値条件で索引を使う場合は応答に indexId が付きます。該当索引がなければ全行を走査します。 |
| 依存関係 | 列削除前にその列の索引と名前付き制約を外します。UNIQUE の専用索引は制約と一緒に削除します。外部キーで参照されている表を削除する場合は先に参照元の制約を外します。違反は DEPENDENT_OBJECTS です。表自身が所有する索引・制約は DROP TABLE で削除します。CASCADE は未対応です。 |

列追加・削除は全行を一括変換します。索引の構築・削除、行の変更と付随する索引更新、表削除も符号化後の上限を超える場合は LIMIT_EXCEEDED です。小さな取引を繰り返して大きくした表や索引では、一度の削除も上限を超えることがあります。内部で変更を分割確定しません。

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

sql.sock に接続して最初に鍵の32バイトだけを送ります。以降は4バイトのビッグエンディアン長と UTF-8 JSON の組です。認証成功時は `{"v":1,"ok":true,"maxVersion":4}` を受け取ってから要求を直列に送ります。失敗時は AUTH_FAILED を返して切断します。API v1 は従来の整数式だけを実行します。v2 は M29.9.2 の自動確定（単一行 INSERT、CREATE TABLE、SELECT、inspect）です。v3 は明示取引と行変更、v4 は表変更・索引・制約・詳細メタデータを扱います。CLI は v4 を優先し、形式1では v3、M29.9.2 サーバーでは v2 を使います。-f には v3 以上が必要です。明示取引中に API 版を変更すると取引が失敗します。以下はそれぞれ独立した要求です。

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

旧版との相互接続と形式1の移行を確認するには、同じ SDK で M29.9.2 と M29.9.3 の Release 版を一時ディレクトリに作成します。現在の作業ツリーや DB は切り替えません。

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
```

macOS arm64 で既存13モジュールと追加5モジュールが成功しました。従来のサーバー、記事 API・索引、共有木の取引と WAL も回帰試験に含めました。以下の件数は SQL の Debug・Release それぞれの結果です。

| 試験 | 確認したこと |
|---|---|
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

tests/recovery/sql_schema.py は独立した期待値から表・列 ID、既定値、制約命令、参照先、主キーと全二次索引のバイト列を構築します。索引と表の削除、既存行への列追加、改名、索引と3制約の追加、DELETE・UPDATE・INSERT を1取引にまとめて停止させます。DDL のコマンド名が応答と一致しない場合の終了値2と後続文・再送の不在、WAL 開始前の切断も確認しました。上の13文の実行例は Release で世代1に確定し、再起動後の両方の zone の検索が一致しました。

複数表の停止試験では既存表の更新・削除、新規表作成、複数行挿入を1回の COMMIT にまとめます。tests/recovery/sql_transactions.py が期待する保存キーと値を作り、復旧後に SQL の定義・全行・世代、両ログの空き、索引と値の検査値、使用領域と空き領域の重複・欠落を照合します。停止点は tx-staged、wal-half、wal-sync、wal-written、wal-data、head、ready、renamed、published、wal-reset、reply-before、reply-part です。

停止試験では tx-staged と wal-half が旧世代、wal-sync 以降および応答前・途中が新世代でした。tx-staged では SQL セッションがログ開始前の終了を確認でき、失敗1でした。wal-half 以降の応答欠落は結果不明2でした。プロセス停止の試験です。電源断、Linux での SQL 実行、長期運転、長時間の世代保持による容量増加、SQL の性能は未検証です。

DBMS-0001〜0003 は未解決です。GPU の追加検証は実運用開始後、M29.5 の追加性能測定は休止中です。操作別に PostgreSQL 同等以上という正式採用条件を維持します。
