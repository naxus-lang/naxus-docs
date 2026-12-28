# M29.10.2.5　組み込み SQL API と操作別の採用判断

[設計判断](../../adr/dbms/0029-sql.md#m29102組み込み-sql-とサーバー-sql-の互換性)・[サーバー版 SQL](sql.md)・[組み込み KV](embedded.md)・[操作別の性能測定](embedded-sql-performance.md)

Naxus アプリのプロセス内で、表や索引の作成・変更・削除、行の追加・更新・削除、結合・集約・副問い合わせ、EXPLAIN SELECT とカタログ照会を実行できます。DB サーバー、CLI、IDE、記事の例は不要です。**永続 DB は、正常終了後の双方向互換性を保証します。** サーバー SQL で作成して正常に閉じた DB を組み込み SQL で開いて更新できます。組み込み SQL で作成した DB からも同じ手順でサーバー SQL に切り替えられます。どちらも同じ NXSQL002 の保存先を使います。移行・書き出し・再取込・全件複製は不要です。

## 独立アプリ

naxus-dbms の examples/embedded-sql/main.nx は表の作成と3行の追加を世代1にまとめて確定します。その後、権限を読取に制限し、在庫数が NULL と 0 の行を取得して DB を閉じます。

```nx
import { SqlParameter } from '../embedded-sql/sql-parameter.nx';
import { SqlDatabase } from '../embedded-sql/sql-database.nx';

class App {
  constructor(private sql: SqlDatabase) {}

  prepare(id: u64): int {
    let begin = this.sql.execute(id, "BEGIN");
    if (begin.code != 0) { return begin.code; }
    let create = this.sql.execute(id, "CREATE TABLE stock (sku INTEGER PRIMARY KEY, qty INTEGER)");
    if (create.code != 0) { return create.code; }
    let params = new List<SqlParameter> {};
    params.add(this.sql.integer(7));
    params.add(this.sql.nullInteger());
    let insert = this.sql.executeBound(id, "INSERT INTO stock VALUES (1, $1), (2, $2), (3, 0)", params);
    if (insert.code != 0) { return insert.code; }
    let commit = this.sql.execute(id, "COMMIT");
    return commit.code;
  }

  run(): double {
    let id = this.sql.openMemory();
    if (id == u64(0)) { return double(this.sql.openError()); }
    let code = this.prepare(id);
    if (code == 0) { code = this.sql.restrictAccess(id, 1); }
    // Closing discards pending changes. Never resubmit a failed COMMIT.
    if (code != 0) { this.sql.close(id); return double(code); }
    let result = this.sql.execute(id, "SELECT sku, qty FROM stock WHERE sku >= 2");
    let status = this.sql.close(id);
    console.log(result.json);
    if (result.code != 0) { return double(result.code); }
    return double(status);
  }
}
```

1. `openMemory()` は非ゼロの u64 を返します。失敗した場合は 0 を返し、直後に同じスレッドで `openError()` を呼びます。プロセス内で組み込み SQL を同時に開けるのは1個です。二重オープンや処理中の再入は BUSY（8）です。
2. `execute(id, sql)` の戻り値は SqlResult です。code は成功時に 0、失敗時に非ゼロです。json は呼び出し元が所有する文字列で、サーバーの v5 と同じ列名、型、行、変更件数、取引状態、エラー情報を返します。通信の要求 ID はありません。メモリ・一時方式の世代番号は開いている間だけ比較します。永続方式では再オープン後も同じ token の seq を比較できます。例の結果は [2, null] と [3, 0] の2行です。行順は保証しません。
3. `close(id)` は成功時に 0 を返し、保存先の所有権を解放します。取得済みの結果は close 後も有効です。古い ID での実行や二重 close は INVALID_HANDLE（35）です。

## 保存方式を選ぶ

| 入口 | データの扱い | 終了後 |
|---|---|---|
| `openMemory()` | ページをメモリに保持し、DB ファイルを作りません。 | 次回は空です。 |
| `openTemporary()` | TMPDIR に所有者専用のファイルを作成し、名前を削除してから FD 経由で書き込みます。 | 正常終了・プロセス停止とも最後の FD が閉じると消えます。 |
| `openPersistent(path)` | 未作成パスに新規作成するか、指定したルートの NXSQL002 を復旧します。 | 確定済みの定義・行・索引・世代が残ります。未確定の変更は引き継ぎません。 |

各入口には `openMemoryAs(access)`、`openTemporaryAs(access)`、`openPersistentAs(path, access)` があります。既定は管理権限です。永続 DB の新規作成は管理だけに許可します。既存 DB の読取権限でも起動時の WAL 復旧にはファイルへの書込権限が必要です。

- 永続方式の path はサーバーの `-d` と同じルートです。親ディレクトリを用意し、新規作成時はまだ存在しない名前を渡します。既存の空ディレクトリやマーカーのない初期化途中の領域は変更せずに拒否します。旧形式 NXSQL001 の場合は[サーバー版の移行手順](sql.md#形式1から別の-db-への移行)を参照してください。
- ルートと data/ に排他を取り、所有者とアクセス権、SQL_FORMAT、tree.nxb の識別子、ノード、wal.d/a・b を検査します。ルート末尾や DB 内部のシンボリックリンク、通常ファイルへのハードリンク、KV_FORMAT との混在を拒否します。他方がルートを使用中なら BUSY（8）です。両者を同時に書き手として動かせません。
- 一時・永続方式は macOS の拡張属性を使える保存先で試験しました。一時ファイルの作成直後に停止した場合、次回の同じ TMPDIR で所有情報とロックを確認できる空の作業ファイルだけを回収します。所有情報が付く前の停止で残ったものは自動削除しません。作成失敗時にメモリ方式へ自動で切り替えません。

## 権限とカタログ

永続方式の自動確定 SELECT では、同一ハンドル、同一 DB 識別子、同一世代で取得した表定義などの応答を最大8ページ、要求と応答の合計16 KiBまで保持します。文ごとに先頭のメタ情報を木から読み、保存先とファイルを検査してから、上下の検索キーが一致するページだけを再利用します。世代が変わった場合は古い応答を使いません。ハンドルを閉じると破棄します。

行、索引データ、計画、権限の判定は再利用しません。明示取引中、隔離実行中、一時方式とメモリ方式ではこの再利用を行いません。

| 権限 | 利用できる操作 |
|---|---|
| 1 読取 | SELECT、EXPLAIN SELECT、カタログ照会と取引制御 |
| 2 書込 | 読取に加え INSERT、UPDATE、DELETE と RETURNING |
| 3 管理 | 書込に加え CREATE・ALTER・DROP TABLE、CREATE・DROP INDEX と制約の変更 |

空の DB に表を用意してから `restrictAccess(id, access)` で権限を下げられます。成功は0です。引上げは PERMISSION_DENIED（16）、取引中の変更は TRANSACTION_ACTIVE（21）または TRANSACTION_ABORTED（22）、範囲外は INVALID_INPUT（36）です。SQL の操作権限は表名の解決前に確認します。アプリの所有者を信頼し、同一プロセス内のコードを鍵で認証する機能は持ちません。

- `tables(id)`、`indexes(id)` は表と索引の一覧をそれぞれ返します。`describe(id, table)` は列の行データに加えて列・制約・索引・依存関係を metadata に返します。表名は引用なしの識別子1個で、前後の空白や追加の SQL は拒否します。
- `describeSections(id, table, mask)` は列1、制約2、索引4、依存関係8から必要な項目を選びます。例えば6で制約と索引、15で全項目です。0や未知のビットは拒否します。すべての照会は同じ取引内の未確定の変更を反映します。
- `execute(id, "EXPLAIN SELECT …")` の plan には表走査・主キー検索・二次索引検索などの計画を返します。[通常 SQL の範囲](sql.md#sql-の範囲と上限)と同じく、文字列列、ORDER BY、主キー更新、SAVEPOINT などは未対応です。

## 値を SQL 本文から分けて渡す

`executeBound(id, sql, params)` の params は `List<SqlParameter>` です。例の `$1` は整数7、`$2` は NULL を指します。SQL 文字列への展開や引用処理は行いません。呼び出しごとに値を受け取り、次の文には引き継ぎません。

- `integer(n)` は符号付き32ビットの INTEGER、`nullInteger()` は SQL の NULL を表します。範囲外の整数を渡すと実行前に NUMERIC_OUT_OF_RANGE（4）を返します。文字列からの暗黙変換はありません。
- 番号は1始まり、最大1,024個です。順序の入替えと同じ番号の反復を認めます。欠番、過不足、先頭の0、不正な番号は INVALID_INPUT、個数超過は LIMIT_EXCEEDED（3）です。コメントや引用部の番号は数えません。引用文字列自体は使えません。
- SELECT と EXPLAIN SELECT の式、INSERT の VALUES、UPDATE の代入式、UPDATE・DELETE の主キー等値条件で使えます。NULL との等値比較では行に一致しません。表名・列名・演算子・DDL・取引制御には使用できません。
- パラメータを受け取るのは組み込み API です。サーバー v5 の通信仕様は維持しています。試験では別に用意した同じ値のリテラルを含む SQL と照合します。

## 取引と失敗時の処理

SQL 本文は UTF-8 で8,192バイトまで、応答は65,536バイトまでです。内部 NUL と複文を拒否します。取引は1グループにつき最大64内部操作、符号化後128 KiB です。表作成は3操作、索引の追加や削除も内部操作を使います。超過時に変更を分割したり、結果の一部を返したりしません。

| 状況 | 呼び出し側の扱い |
|---|---|
| 自動確定 | 取引外では1文単位で確定します。変更文では確定時の outcome が committed、対象がなければ unchanged です。 |
| BEGIN 後 | 同じ ID を使います。tx は active で、pending の変更は次の文から参照できます。COMMIT でまとめて1世代進み、読取だけなら世代は進みません。ROLLBACK で未確定分を取り消します。 |
| 文や値の失敗 | 実行中の取引を failed にし、未確定分を破棄します。パラメータの個数や範囲が不正な場合は文の実行前に拒否し、outcome は付きません。ROLLBACK を実行して idle に戻します。再入時の BUSY や古い ID の拒否は進行中の別の呼び出しに影響しません。 |
| 期限・終了 | 明示取引の期限は BEGIN から300秒です。文の開始・処理中や確定前に期限を確認します。期限切れは TRANSACTION_TIMEOUT（23）です。close で未確定の変更は破棄します。 |
| 結果不明 | WAL 書込開始後に確定を確認できなければ OUTCOME_UNKNOWN（9）で outcome は unknown です。その ID での後続操作も拒否します。**再送せず**、close してからどちらか一方で DB を開き、世代・定義・行を照合します。 |

## 元 DB の世代を固定して試す

メモリ・一時・永続のどの方式でも、開いた ID に対して隔離実行を1回ずつ呼べます。1回の中で先行する文の変更が後続の文から見えます。最後に変更を全て捨て、通常の SQL に戻ります。元 DB の複製、一時 DB、別プロセス、変更の昇格はありません。

```nx
let steps = new List<string> {};
steps.add("UPDATE stock SET qty=qty+$1 WHERE sku=1 RETURNING *");
steps.add("SELECT sku, qty FROM stock WHERE qty >= $2");
let params = new List<SqlParameter> {};
params.add(this.sql.integer(3));
params.add(this.sql.integer(10));
let trial = this.sql.previewBound(id, steps, params);
let original = this.sql.execute(id, "SELECT sku, qty FROM stock WHERE sku=1");
```

初期値が7の場合、trial の results は2文とも `[[1,10]]`、original は `[[1,7]]` です。両方の generation が一致します。差分には表と列の ID、主キー1、変更前7、変更後10、変更元の文番号1が入ります。アプリでは各呼び出しの code を確認してから結果を使います。

| 入口 | 契約 |
|---|---|
| `preview(id, steps)` | 1要素1文の `List<string>` を渡します。1〜64文です。BEGIN、COMMIT、ROLLBACK と1要素内の複文は拒否します。文ごとに通常 SQL と同じ権限を検査します。 |
| `previewBound(id, steps, params)` | INTEGER と NULL のリストを全ステップで共有します。同じ番号は常に同じ値です。範囲外の参照は該当文で拒否し、未使用の値があれば全体を失敗として返します。 |
| `previewFor(id, steps, params, milliseconds)` | 呼び出し全体の期限を1〜300,000ミリ秒で指定します。既定は300,000です。超過は TRANSACTION_TIMEOUT（23）です。 |
| `activePreview(id)` と `cancelPreview(id, ticket)` | アプリの別スレッドから実行中の番号を取得します。対象がなければ0です。ID と非ゼロの実行番号が両方一致する間だけ取消を受理し、0を返します。古い番号は INVALID_HANDLE（35）です。受理した呼び出しは CANCELLED（19）で終了します。 |

- 開始前に BUSY、無効な ID、無効な上限、既存の active・failed 取引を拒否します。その取引を破棄しません。確定結果不明の ID は OUTCOME_UNKNOWN のままです。再送を避け、閉じて復旧・照合します。
- 開始後は成功・失敗とも `mode=preview`、`outcome=discarded`、`tx=idle` と元の generation を返します。失敗時は途中の成功結果や不完全な差分を返しません。文に起因するエラーには1始まりの statement と、判明した場合はその文の UTF-8 byteOffset が付きます。
- 成功時の results は文順です。diff はカタログ、行、索引項目、採番情報の追加・更新・削除件数です。同一キーの途中経過は数えず、元の値に戻ったキーの差分は0です。details は定義、変更行、変更セル数と変更元を示します。項目が多い場合も件数は全体を数え、例だけを項目単位で省き、omitted に省略数を返します。
- 文あたり8,192バイト、全体で64内部操作・変更128 KiB、応答65,536バイトが上限です。文の結果には合計で最大64,512バイトを使い、少なくとも1,024バイトを要約用に確保します。差分の比較元は最大32,768キー・8 MiB、変更元の記録は最大524,288件です。上限超過は LIMIT_EXCEEDED（3）で処理を終えます。
- 期限と取消は文・読取ページ・検索処理・差分処理・応答確定時に確認します。実行中のシステムコールを強制中断する機能はありません。通常実行や WAL に入った COMMIT を取り消す API には使えません。

## 実装の境界

- SQL の文の振り分けを src/sql/main.nx から statement.nx の Statement.execute に移動しました。サーバーと組み込みの両方が同じ操作別の構文解析・名前解決・計画・実行を通ります。C の state.h、statement.h、storage/records.h で文の初期化・後始末、応答の判定、形式2の初期カタログ、変更の符号化を共有します。字句番号の二重管理は [DBMS-0004](../../issues/active/dbms/0004-sql-token-contract.md) で継続します。
- src/embedded-sql/session.c で1回の呼び出しを排他し、NativeHandle の解放時に結果と作業状態を解放します。SQL の静的な変数は残っています。サーバー版の Store は子プロセスを起動し、組み込み版の Store は同じアプリに静的リンクした Naxus の host エントリーを呼びます。エンジンの失敗は各 C 呼び出し内の回復点で受けます。
- 組み込み KV のメモリページと作業領域を使用します。空の SQL カタログを作るときも一時ファイルを使いません。SQL の木を KV のハンドル一覧に登録しません。変更前に応答の大きさを検査し、変更列を同じ順序のまま最大64内部操作・128 KiB の1グループで渡します。メモリへの反映に失敗した場合は変更前の根を残します。
- カタログ検索と表走査は既存の TreeReader を使います。最大長のキーと値でも内部 COPY が 1 MiB 以内に収まるよう、1回に最大15組を取り出します。次の範囲は最後のキーの直後から始めます。これは SELECT 全体の件数制限ではありません。集約・結合・結果の各上限は [SQL の仕様](sql.md) に従います。

### 永続方式の確定と復旧

正常終了後は同じ NXSQL002 を双方から開けます。未反映の WAL があるときは書き込んだ方式で開き直し、復旧後に正常終了してから切り替えます。組み込み SQL は NWE6、[サーバー SQL](sql-batch-checkpoint.md)は NWS6 を使用します。別方式のログは拒否します。旧版で未復旧の DB を直接開くと、拒否前に本体の未公開部分を切り詰める場合があります。[旧版での再現結果](sql-regression.md#初回の失敗と確認)を参照してください。手作業でログを削除しないでください。

1. src/sql/storage/layout.h の検査と SQL_FORMAT の公開処理を共有します。組み込み側は src/embedded-sql/storage.h でディレクトリの FD を保持し、作業ディレクトリを変更しません。既存 DB は WAL を復旧し、カタログの検査を通してから ID を返します。新規 DB は初期カタログを検査後、最後に SQL_FORMAT を公開します。
2. 取引の変更を全件検査し、WAL 直前にも期限と保存先を確認します。組み込み SQL 用の NWE6 1件に全操作を入れて同期し、変更ページを同期して管理情報を初期の NXH2 から NXH3 へ、以降は次世代の NXH3 へ更新します。ディレクトリの同期と当該 WAL のリセットまでを呼び出し中に完了します。組み込み KV の複数取引用 NXK6・NXK1 は使用しません。
3. 復旧時は不完全な末尾を破棄し、整合する未反映の WAL だけを再生します。公開済みの世代を二重適用しません。完全長で検査に失敗した WAL は開くのを拒否して残します。close は結果不明の変更を再実行しません。

## 再現手順

macOS arm64、固定 SDK（naxus 0.1.0-alpha.2）、Xcode コマンドラインツール、Python 3.12.16、json-c 0.19 を使用しました。naxus-dbms の専用 worktree で .work/sdk と .work/layout312 を用意します。JSON_C_PREFIX の既定値は /opt/homebrew/opt/json-c です。

```sh
set -eu
py=.work/layout312/bin/python
(cd .work/sdk && shasum -a 256 -c SHA256SUMS)
"$py" -B -m tools.build.embedded_sql .work/sdk examples/embedded-sql .work/sql-app
.work/sql-app
"$py" -B -m tests.embedded_sql.check_memory .work/sdk
```

隔離実行だけを試す場合もサーバーは不要です。

```sh
"$py" -B -m tools.build.embedded_sql .work/sdk examples/embedded-sql-preview .work/sql-preview
.work/sql-preview
"$py" -B -m tests.embedded_sql.check_preview .work/sdk
```

次の独立アプリでは、第1引数が保存先、残りが1引数1文の SQL です。最初のプロセスで世代1を確定し、別プロセスで同じ token・世代と `[[1,7]]` を確認します。

```sh
"$py" -B -m tools.build.embedded_sql .work/sdk examples/embedded-sql-store .work/sql-store
base=$(mktemp -d .work/store.XXXXXX)
.work/sql-store "$base/db" "BEGIN" "CREATE TABLE stock(k INTEGER PRIMARY KEY, qty INTEGER)" "INSERT INTO stock VALUES(1,7)" "COMMIT"
.work/sql-store "$base/db" "SELECT * FROM stock"
.work/sql-store :temporary: "SELECT 7"
.work/sql-store :memory: "SELECT 7"
"$py" -B -m tests.embedded_sql.check_storage .work/sdk
```

例の引数の解釈はアプリの責務です。固定 SDK の Process.args は不正な UTF-8 の引数で DB を開く前にプロセスを終了するため、この引数付きの例には exit の参照があります。ライブラリのオブジェクトはビルド時に exit、子プロセス、標準 FD の付替え、ソケット、シグナル変更等への参照がないことを検査します。

次の照合では試験専用の UNIX ソケットを使います。通常の切替時は片方を閉じてから他方を開き、排他試験時だけ双方のオープンを試みます。下記4コマンドは `mise run test-embedded-sql` でも実行できます。

```sh
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.embedded_sql.check_memory .work/sdk out/debug/naxus-dbms out/release/naxus-dbms
"$py" -B -m tests.embedded_sql.check_storage .work/sdk out/debug/naxus-dbms out/release/naxus-dbms
"$py" -B -m tests.embedded_sql.check_preview .work/sdk out/debug/naxus-dbms out/release/naxus-dbms
```

比較用に公開済み DBMS 738c834 のソースを取り出し、同じ SDK で通常版と停止試験版を構築します。作業中のサーバーと共通の変更があることだけで比較が通るのを防ぎます。

```sh
ref=$(mktemp -d .work/reference.XXXXXX)
git archive 738c834 -- src tools/build tools/__init__.py | tar -xf - -C "$ref"
sdk="$PWD/.work/sdk"
python="$PWD/$py"
(
  cd "$ref"
  "$python" -B - "$sdk" <<'PYTHON'
from pathlib import Path
import sys
from tools.build.sql import build
sdk = Path(sys.argv[1])
build(sdk)
build(sdk, Path("faults"), faults=True)
PYTHON
)
"$py" -B -m tests.embedded_sql.check_storage .work/sdk --reference "$ref"
"$py" -B -m tests.embedded_sql.check_preview .work/sdk "$ref/out/debug/naxus-dbms" "$ref/out/release/naxus-dbms"
```

既存の回帰は [SQL の全回帰](sql.md#全回帰の再現手順) と `mise run test-embedded` の各モジュールを直列で実行します。測定用コードの単体試験は `(cd benchmarks && ../.work/layout312/bin/python -B -m unittest discover -s tests)` です。性能測定と重ねません。

## M29.10.2.1 の検証結果

2026年12月27日、DBMS 13e3fba を基準に専用 worktree で確認しました。

| 試験 | 結果 |
|---|---|
| 独立アプリ | 通常版と障害注入版で、元ファイル・作業ディレクトリ・標準入出力・FD 数・シグナルのハンドラー・マスク・保留状態を確認しました。無効な TMPDIR でも成功し、実行先に DB ファイルは残りませんでした。例の実行ファイルで子起動、ソケット、プロセス終了等の禁止シンボルへの依存がないことも確認しました。 |
| エラーと継続 | 複数行 INSERT の重複、複文、構文違反、既存表、未対応操作、古い ID、再入を拒否しました。反映途中に失敗させた2行を、その後まとめて登録できました。読取失敗後も同じハンドルで両方の行を読み出せました。 |
| 分割読取 | 14、15、16、30、31行の境界と12,130行の表で照合しました。応答超過後の主キー検索と範囲条件の集約に成功しました。内部 COPY の全量が 1 MiB を超える50,000行でも COUNT は50,000、SUM は1,249,975,000でした。 |
| 永続方式の先読み | 15行単位での再開時に連続する値の先読みを原則8 KiB に抑え、1件がそれより大きい場合は必要な長さを読みます。128列の31行で境界をまたぐ更新、再開後の全行・16件範囲・二次索引・主キー検索を確認しました。[先読み量と操作別の時間](sql-cursor.md) |
| v5 の比較 | 54検索を含む78文で Debug・Release の両方と一致しました。要求 ID、DB 固有の token、順序未指定の行順を除き、世代番号、列名と型、NULL、重複数、エラーと取引状態を照合しました。初回に SQL 本文の上限超過時の tx 欠落を検出し、修正後に再検証しました。 |
| 記録内容 | メモリから取り出した形式2のキー・値と、停止後のサーバー版の木を試験側で復号したキー・値を比較しました。管理情報1組、4表の名前・定義8組、利用者の行16組の全25組が両ビルドでバイト単位で一致しました。 |
| 回帰 | SQL・共有エンジン・記事など34モジュール、組み込み KV 9モジュール、測定用の単体試験26件が合格しました。旧版6本との通信を含みます。既存 SQL の比較に PostgreSQL 19.0 を使用しました。 |

## M29.10.2.2 の検証結果

2026年12月27日、DBMS 13e3fba に M29.10.2.1 と今回の変更を加えた専用 worktree で実行しました。上記の独立試験は tests/embedded_sql/main.nx から公開 API を呼び、check_memory.py と sessions.py で検査します。通常版と障害注入版の両方で確認しました。

| 試験 | 結果 |
|---|---|
| 独立アプリ | 例の CREATE TABLE とパラメータ付き INSERT を1世代で確定しました。読取に制限した後の SELECT の結果は `[[2,null],[3,0]]` でした。close 後も利用できました。前工程のホスト状態・ページ境界・5万行集約も再確認しました。 |
| サーバー v5 | 既存78件に、定義・取引67件、権限26件、値を使う一連の操作16件を加えた187件が Debug・Release それぞれと一致しました。要求 ID、DB 固有の token、順序未指定の行順を除き、エラー、世代、tx、outcome、計画、メタデータも比較しました。従来のサーバーが未束縛の `$1` を拒否し、表と世代が変わらないことも確認しました。 |
| 変更と復元 | 表・列・索引の変更、外部キー・CHECK・UNIQUE、行変更を取引中に照会し、ROLLBACK で元の定義と行に戻りました。同じ変更を別取引で確定すると世代1から2に進みました。形式2の管理情報・定義・制約等9組、行6組、索引8組が、独立に作成した期待値と組み込み・両サーバーでバイト単位で一致しました。前工程の別 DB の25組も一致しました。 |
| 権限と失敗 | 3権限、引上げ・取引中の変更の拒否、存在しない表への権限不足、制約違反後の COMMIT 拒否と ROLLBACK、未確定のままの close を確認しました。変更反映中の失敗と時計を進めた期限切れでは、COMMIT は not_committed と failed を返し、変更前の2行と世代2が残りました。 |
| 値と上限 | 符号付き整数の両端、範囲外、NULL、番号の反復・順序・欠番、コメント、識別子への使用を検査しました。1,024個の値は登録でき、1,025個は拒否しました。64操作は一括確定し、65操作目と128 KiB 超過は取引全体を破棄しました。4,000行の UPDATE RETURNING が応答上限を超えたときも、合計値0と世代が変わらないことを確認しました。 |
| 回帰 | SQL・復旧等27モジュール、記事・構成等7モジュール、組み込み KV 9モジュールの計43モジュールが合格しました。旧版6本との通信を含みます。測定用の単体試験26件も合格しました。最初の check_sql_branch はデータ作成中の INSERT で10秒の受信期限を超えました。試験用 DB を新しくし、制限を変えずに同モジュールと旧版を指定した試験を完走しました。初回の原因は未特定です。 |

## M29.10.2.3 の検証結果

双方向互換性の判定対象は、正常終了後の切替です。以下の停止試験は WAL を区別する前の旧版での観測結果です。[現行の停止試験](sql-regression.md)は書き込んだ方式で復旧します。

2026年12月27日、macOS arm64 で確認しました。DBMS 13e3fba に M29.10.2.1〜3 を加えた作業版と、公開済み 738c834 のソースから構築した比較版を使いました。両版とも通常起動には通常版を使い、停止点を指定するときだけ障害注入版を使いました。Naxus アプリの通常操作はサーバーなしで実行しました。

| サーバー | 双方向の作成・更新・再読込と排他 | 組み込み停止後にサーバーで復旧 | サーバー停止後に組み込みで復旧 | 復旧中に再度停止 |
|---|---|---|---|---|
| 作業版 Debug | 合格 | 11/11 | 12/12 | 両方向合格 |
| 作業版 Release | 合格 | 11/11 | 12/12 | 両方向合格 |
| 738c834 Debug | 合格 | 11/11 | 12/12 | 両方向合格 |
| 738c834 Release | 合格 | 11/11 | 12/12 | 両方向合格 |

### 同一保存先で照合した内容

- tests/embedded_sql/check_storage.py は、組み込み作成 → サーバー更新 → 組み込み再読込と逆向きの両方で、同じ保存先を直接開きました。表・列の追加や削除、改名、外部キー・CHECK・UNIQUE、二次索引、行変更を一括確定し、token を保持したまま世代1から2へ進みました。失敗と未確定のままの close では進みませんでした。
- storage_fixture.py は表・索引一覧、列・制約・依存関係、全行、索引検索と EXPLAIN を比較しました。さらに tree.nxb、ノード、行を試験側で復号して検査し、確定前後の全キー・値を tests/recovery/sql_schema.py の独立した期待値と照合しました。復旧後に WAL 2本が空であることも確認しました。
- 相手側が所有中のオープン、別の組み込みプロセス、data/ のロック競合を拒否しました。プロセス停止後にロックが解放されました。KV と SQL の取り違え、未識別・旧形式、所有者以外にも開いた権限、リンク、管理情報の差替えを検査しました。空の既存ディレクトリと初期化を中断した保存先は変更せずに残しました。
- 1回のオープンで300行と索引を用意し、130回の連続更新後にもう1件の WAL 同期直後で確定応答を失わせました。サーバーで世代132、300行、合計132を確認し、索引を使って対象行を照合しました。サーバーで更新後、組み込み側で世代133、合計135を確認しました。

### 停止点と失敗の判定

tests/embedded_sql/recovery.py では各回とも新しい DB を使い、停止後の最初のオープンを必ず相手側が行いました。再送は行わず、同じ側で再起動した後、元の側でも再確認しました。サーバー側では記録処理の子プロセスまたは応答を返すワーカーを停止し、試験用リスナーを終了してから引き渡しました。

| 停止点 | 復旧後 |
|---|---|
| WAL 開始前 tx-staged、途中 wal-half | 変更前の世代1です。途中までの書込は、呼び出し時には結果不明として扱います。 |
| wal-sync、wal-written、wal-data、head、ready、renamed、published、wal-reset、reply-before | 取引全体が1回だけ反映された世代2です。 |
| サーバーだけの reply-part | 応答が一部しか届かなくても世代2です。 |
| 復旧中の再停止 | サーバー停止後に組み込み側を head で、逆向きではサーバー側を renamed で再停止しました。どちらも元の書き手で世代2に復旧しました。 |

- WAL 直前の期限切れは not_committed で、保存内容は変わりませんでした。同期直後の失敗と管理情報の公開失敗は unknown で、後続の SELECT、DDL、ROLLBACK も拒否しました。close 後はサーバー版で全変更を1回だけ復旧できました。完全な WAL の検査値破損と非対応の識別子は両者とも拒否し、ファイルを保持しました。
- 3方式で型付きパラメータ、明示取引、索引、カタログ、計画、ROLLBACK 後の照会結果を比較しました。一時方式は使用中にファイル名が残らず、強制停止後も空でした。名前の削除前に停止して残した空ファイルは次回に回収しました。同一プロセスで32回開き直し、FD 数、標準入出力、作業ディレクトリ、シグナル状態、古い ID の拒否を確認しました。
- 前工程の187応答と論理レコードの比較、既存43モジュール、旧版6本との通信、測定用の単体試験26件を再実行して合格しました。前工程で1度発生した check_sql_branch のタイムアウトは今回は再現しませんでした。

## M29.10.2.4 の検証結果

macOS arm64 で固定 SDK の393ファイルを照合しました。独立アプリ、通常ビルド、障害注入ビルドを使いました。試験の入口は tests/embedded_sql/check_preview.py、SQL の期待値と上限の確認は preview_cases.py です。

### 元 DB の読取と保護

オープンと準備を終えた後、索引を追加していない整数2列の表に対し、組み込み側が木に要求した読取ページを数えました。1回で最大15組を受け取ります。各行数で同じ主キー0を更新しました。

| 保存方式 | 元の行数 | SELECT 1 | 1行 UPDATE | 差分用の点検索 | 変更例の作成 |
|---|---|---:|---:|---:|---:|
| メモリ | 1、512、8,192 | 各0回 | 各5回 | 各1回 | 各3回 |
| 一時 | 1、512、8,192 | 各0回 | 各5回 | 各1回 | 各3回 |
| 永続 | 1、512、8,192 | 各0回 | 各5回 | 各1回 | 各3回 |

- src/embedded-sql/preview/run.h は開始時に token と seq を読み、変更バッファを空にします。src/sql/transaction/view.h は元の範囲に変更分を重ねます。定数検索は全工程で木への読取要求が0回、点更新は計9回でした。この数はカーソルの要求回数です。物理 I/O 数や所要時間、起動時のカタログ・整合性検査は別に扱います。
- 永続方式では、定義・行・索引の変更後、差分の明細作成中にアプリを止め、別プロセスからのオープンが BUSY になることを確認しました。試験側で全ファイルのバイト列、inode、長さ、更新時刻、モードを処理前・処理中・終了後で照合しました。SQL_FORMAT、tree.nxb、ノード、WAL とディレクトリに差異はありません。読取によるアクセス時刻は判定に含めていません。
- 開始直後、文の実行後、差分作成前、明細作成前、応答直前の5か所で、各方式の試験アプリを SIGKILL で停止しました。永続方式の元 DB は世代1のままで全キー・値とファイルが一致しました。メモリ・一時方式では再オープン時は空で、一時ファイル名も残りませんでした。
- 当初は処理のない再オープンでも同じ長さへの ftruncate で nodes の更新時刻が変わりました。組み込み SQL では実ファイルの長さを検査し、短ければ拒否し、余分な末尾だけを切り詰めます。試験で正常な DB に未確定の末尾を追加し、再オープンで元のバイト列に戻ることも確認しました。

### 変更内容、失敗と後始末

- 表・列・索引・外部キー・CHECK・UNIQUE・行を変更する11文で12セルの差分を検出しました。元と変更後の独立した全キー・値の期待値から4種の差分件数を照合しました。後続の索引検索、EXPLAIN、結合と集約、RETURNING、INTEGER・NULL の共有、同値への復元、作成後の削除を確認しました。
- 3方式とも、読取・書込・管理の権限、既存の active・failed 取引、古い ID、再入、取引制御文、型・件数・制約の違反を検査しました。文数64と65、内部操作数、128 KiB、1文の長さ、単一および合計の応答上限も検査しました。4,000行の変更例を省略しても件数と変更セル数は4,000でした。失敗後も合計値は0で、続く通常更新1回だけが1世代進みました。
- 試験アプリの別スレッドから、文の実行後、走査中、比較元の読取中、明細作成中、応答直前に取り消しました。古い番号、別 ID、同時 close の拒否、期限切れ、メモリ・一時方式の読取障害も確認しました。成功と取消を1個の ID で60回繰り返し、前回の変更や取消が後の処理に影響せず、終了後に FD 数とホストの状態が戻ることを確認しました。
- この環境の json-c 0.19 では、要素入りオブジェクトの解放後にヒープ使用量が増え続けました。DBMS を使わず、整数1個を持つオブジェクトの作成と json_object_put を1,000回繰り返すと768,000バイト増加しました。src/embedded-sql/reply.h で自分が生成した配列・オブジェクトに最終参照の解放時に子要素を外す処理を登録しました。隔離 SELECT 1 を3回実行した試験アプリで、macOS の leaks の検出は修正前247件、修正後0件でした。独立例も0件でした。反復試験ではウォームアップ後の使用量の増加を64 KiB 以内に制限して検査します。

開発機で独立例の未解放メモリを確認する場合は、上記のビルド後に次を実行します。macOS で試験プロセスの検査権限が必要です。

```sh
MallocStackLogging=1 leaks -quiet -atExit -- .work/sql-preview
```

### 双方向互換性と回帰

- 作業版と公開済み 738c834 の各 Debug・Release で、サーバー作成 DB に対する v6 singleTransaction と組み込みの diff・details が一致しました。組み込みの応答直前に強制終了してからサーバーで元の全データを確認し、続く通常の組み込み取引でのみ世代2へ進みました。
- M29.10.2.3 の双方向切替、組み込み11停止点・サーバー12停止点、復旧中の再停止を4構成で再検査しました。通常取引の WAL 同期後の結果不明は preview でも拒否し、再送せずに復旧できました。既存43モジュール、旧版6本との互換性、測定用の単体試験26件も通過しました。
- 初回の tests.server.check_sql_preview の Release で、既存の複数確定を含む隔離要求が1回、実行文数0で STORAGE_ERROR になりました。同じモジュールを2回再試験し、旧版との互換性試験でも通過しました。さらに同モジュールの cases 内で6件の確定後に差分が0になる SQL を direct で4構成各25回実行し、100回とも成功し元のファイル内容が一致しました。初回の原因は未特定です。

### 未達と適用範囲

組み込みの隔離実行は1取引で、同じ ID の別処理は待たずに BUSY を返します。隔離中の複数確定、通常 SQL の外部取消、Linux、実機の電源断、長期運転、複数ハンドルでの並行利用は今回の検証範囲外です。プロセス停止と OS の電源断は別に判定します。

## M29.10.2.5　操作別の採用判断

**正式採用は保留です。** [操作別の性能測定と再現手順](embedded-sql-performance.md)に、独立アプリを使った3方式の17操作と PostgreSQL 19.0 の結果を記録しました。正式採用には操作別に PostgreSQL 同等以上が必要です。

- 永続方式の16操作は初期256行・4,096行の両方で成功件数/秒、p50・p95・p99 の4指標がすべて未達でした。メモリ・一時方式と、差分を返す隔離実行は参考値です。
- 成功応答後の停止と再起動は各規模・各製品8回とも全行が一致しました。復旧対象や資源計測の範囲が異なるため、復旧時間・ピークメモリ・書込量・容量の同等性は未確定です。
