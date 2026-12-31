# PostgreSQL

同期 Pg と QueryDb に加えて[非同期プール](../adr/dbms/0005-async-pool.md)を利用できます。トランザクション中は同じ接続を保持し、終了時に返却します。[ORM の行型](orm.md)も参照してください。

## Naxus 製コンパイラの依存関係

標準パッケージで[生成した問い合わせ](orm.md#共通スキーマから問い合わせを作る) は、同期では `PgSync`、HTTP では `PgAsync` で実行します。行検査と読み取り権限の判定は両者で共通です。新経路は libpq を直接呼び、HTTP では汎用の待機・取消・資源保管を使います。SQL の生成だけを行うプログラムやドライバーを import するだけのプログラムには libpq のリンクが不要です。[SDK の検査](../tooling/sdk.md#postgresql-の依存を確認する)も参照してください。

### 従来の経路との互換性

`examples/pg`、`examples/pg-http`、`examples/cqrs-strict`、`examples/web-pg` は従来の API を使います。パッケージの `QueryDb` は識別子を `PQescapeIdentifier` で引用します。Naxus 製コンパイラでのアプリケーション実行では条件付き SELECT を意味解析で組み立て、件数取得は `runtime/naxus_service_pg.c` で引用して組み立てます。読み取り接続の権限検査も public が対象です。新経路はスキーマと表を別々に引用し、[指定したスキーマの権限](#同期と-http-で同じ行を読む)を確認します。

Rust 版のコンパイラからも既存の同期 API を利用できます。[要求中の所有権移転](../adr/compiler/0067-c-abi.md)を伴う `@TakeOrOpen` と `@Store` は Naxus 製コンパイラ用です。Rust 版は同じファイルにある通常の C 関数を読み込み、所有権移転を伴う関数の import は拒否します。

同じ引用名のビューで、旧パッケージと新ドライバーはいずれも件数と条件検索が成功し、列に UPDATE 権限を与えると読み取り接続を拒否しました。スキーマに CREATE 権限だけを追加したときは旧パッケージが許可し、新ドライバーが拒否しました。この差は既存のロールを移行するときに確認してください。

従来の HTTP の `queryBound` は `packages/@naxus/orm/async/pool.c` とランタイムの位置による行変換を使います。PostgreSQL 19.0 で同じ SQL と値を使い、先行する INSERT の確定まで比較しました。

| 戻り列 | 従来の HTTP 投影 | PgSync と PgAsync |
|---|---|---|
| nullable な文字列の値あり、NULL、TEXT[] | 3例とも取得時に失敗し、取り消します。 | 値、欠損、配列を区別して確定します。 |
| 列名の相違、整数を期待した列の数値文字列、列名と型の違う0行 | 3例とも受理して確定します。 | いずれも `column` を返し、取り消します。 |

旧 API を置き換えるには、既存の呼び出し元について戻り型、失敗の通知時点、権限の違いと接続の返却を確認する必要があります。移行後に、SQL 生成・読み取り判定・投影を重複している箇所から順に撤去します。進捗は [PACKAGES-0005](../issues/active/packages/0005-postgres-boundary.md) に記録しています。

## libpq を直接呼ぶ例

Native の通常のメソッドでは `@naxus/orm/pg-ffi` の宣言を使って値を SQL から分離できます。次は接続済みで NULL 判定済みの `db` と、実行時に受け取った文字列 `value` を使う例です。戻り値は例示用の終了コードです。

~~~nx
let rows = PQexecParams(db, "SELECT $1::text", CInt(1), null,
  cStrings(value), null, null, CInt(0));
if (rows == null) { return 1.0; }
if (int(PQresultStatus(rows)) != 2) { return 2.0; }
let length = PQgetlength(rows, CInt(0), CInt(0));
let data = PQgetvalue(rows, CInt(0), CInt(0));
unsafe { console.log(cCopyBytes(data, int(length))); }
~~~

第3引数がパラメーター数です。最後の `CInt(0)` は結果のテキスト形式を指定します。長さはバイト列を借りる前に取得します。NULL を返し得る列では先に `PQgetisnull` で空文字列と区別してください。[C の借用規則と変換](../compiler/self-hosting.md#native-の通常の式から-c-関数を呼ぶ)を参照してください。

開発版では `@naxus/orm` の [Native のリンク設定](../tooling/package-manager.md#native-のリンク設定)に `"pg-ffi.nx" = "pq"` があります。通常のメソッドからこの宣言を呼び出す場合は、SDK が参照できる場所に libpq を用意し、アプリで `naxus build` を実行します。アプリ側でのリンク指定は不要です。この経路では `naxus_service_pg.c` と非同期プールを使いません。

## HTTP からの呼び出し

[通常メソッドの呼び出し](http.md#通常メソッドの呼び出し)を使うと、要求本文を通常クラスへ渡し、`PQexecParams` のパラメーターとして扱えます。取得結果は接続と結果ハンドルを解放する前に所有文字列へ複製します。同期の libpq 呼び出し中はワーカーを占有します。隔離試験は呼び出しと解放の確認用です。既存の非同期プールの待機や取り消しはこの方法では利用できません。

## 要求間で接続を再利用する

開発版の `@naxus/orm/async/pg-request` は、HTTP から通常メソッドで非同期の libpq を呼ぶ経路です。libpq 17 以降が必要です。検証したのは一つの文字列をバインドする更新文です。既存の Pg、Transactional、型付きの行取得は従来の経路を使います。

~~~mermaid
flowchart TD
  start[要求を受け付ける] --> gate[空き枠を先着順に取得]
  gate --> check{初期化済みの接続があるか}
  check -->|ある| reuse[その接続を借りる]
  check -->|ない| open[接続を新しく開く]
  open --> run[BEGIN → 更新文 → COMMIT]
  reuse --> run
  run -->|確定を確認| reset[DISCARD ALL で設定を初期化]
  reset -->|成功して取引外| save[接続をプールに戻す]
  reset -->|失敗| drop[接続を閉じる]
  run -->|失敗・取り消し・結果不明| drop
  save --> endgate[枠を戻す]
  drop --> endgate
~~~

`PgRequest.execute(info, limit, pending, acquireMs, timeoutMs, sql, value)` は、接続設定、同時接続上限、待機数上限、取得期限までのミリ秒数、取引期限までのミリ秒数、信頼できる単一の SQL 文、バインド値の順で受け取ります。アプリは入力を SQL に連結せず、`$1` に渡します。設定はサーバー内で統一します。接続先や認証情報を含む設定文字列が異なると、既存の接続を渡しません。ホスト名の解決など libpq 内部で同期処理が発生する場合があります。

|結果|呼び出し側で分かること|
|---|---|
|committed|確定を確認しました。その後の初期化に失敗した場合は接続を捨て、確定済みの結果を維持します。|
|unknown|COMMIT を試みた後に確定を確認できません。書き込み済みの可能性があり、自動で再送しません。|
|failed、cancelled|更新失敗または確定前の取り消しです。接続を捨て、開いた取引を終了します。実行中の SQL への取り消し通知は到達を保証しません。|
|busy、connect、invalid|枠の取得失敗、接続準備の失敗、上限や期限の指定不備です。|

SQL の送受信、取引、初期化と再利用の判断は Naxus 側で行います。接続中と SQL 実行中は[共通の入出力待機](http.md#要求中の入出力と資源の保管)を使います。確定前には要求の切断も検査し、確定後は最大 2 秒で初期化します。接続をプールに移した後、元の要求ではその接続を使えません。

## 同期と HTTP で同じ行を読む

開発版の内部ドライバーは、通常メソッドのローカル変数に取引ごとの `PgData` を作ります。次の例では、値を渡した順に PostgreSQL が型を決定し、戻り列は指定した順に検査します。接続情報は信頼できる設定から取得します。

`PgSync` と `PgAsync` は接続と結果を所有し、共通の `PgProtocol` に[同期呼び出しの間だけ貸し出します](../adr/compiler/0068-record-fields.md#ハンドル引数)。接続設定の確認、バインド、結果の読み出し、取引状態の確認を共有します。HTTP の待機、期限、取消、接続の保管は `PgAsync` が担当します。

取引の開始時だけ、固定した `BEGIN` または `BEGIN READ ONLY` と2つの `SET LOCAL` をまとめて送ります。日付の形式を ISO・年月日順に、タイムゾーンを UTC に揃えます。3件の完了タグと取引状態を照合してから処理を続けます。アプリケーションの SQL は引き続き1文ずつ送信し、複数文を含む入力は拒否します。

~~~nx
import { PgData } from '@naxus/orm/pg-data';
import { PgColumn } from '@naxus/orm/pg-column';
import { PgCell } from '@naxus/orm/pg-cell';
import { PgStatement } from '@naxus/orm/pg-statement';
import { PgSync } from '@naxus/orm/pg-sync';

class Lookup {
  find(info: string, key: string, other: string): string {
    let d = new PgData { steps: new List<PgStatement> {}, columns: new List<PgColumn> {}, cells: new List<PgCell> {}, elements: new List<PgCell> {}, state: "", constraintName: "", outcome: "" };
    d.pair("SELECT label FROM lib.books WHERE id=$1::int AND code=$2", key, false, other, false);
    d.expect("label", 25, false);
    let db = new PgSync { info: info };
    let status = db.run(d, "lib", false);
    if (status != "committed") { return status; }
    if (d.rows() == 0) { return "absent"; }
    return d.cell(0, 0).text;
  }
}
~~~

HTTP の通常メソッドでは `@naxus/orm/async/pg-async` の `PgAsync` を使い、`db.run(d, "lib", false, 2, 2, 2000, 2000)` のように同時接続数、待機数、取得期限、取引期限を追加します。同期版は呼び出しごとに接続を閉じます。HTTP 版は上記の再利用手順を使います。従来の `PgRequest.execute` は更新1文用の入口で、同じ非同期処理を呼びます。

異なる権限の接続設定を分ける場合、`PgAsync.runInPool` に `run` と同じ7引数と最後にプール番号を渡します。0 は `run` と同じ更新枠0・読取枠1、1 は更新枠2・読取枠3です。その他の番号は接続前に `invalid` を返します。[HTTP サーバーの4枠](http.md#要求中の入出力と資源の保管)は同じサーバー内で共有されます。各枠の接続設定、上限、待機数を固定し、番号はアプリ側で指定します。異なる設定に対して既存の接続を貸し出しません。

- `command`、`single`、`singleNull`、`pair` が1文に渡せる値は0〜2個です。`pair` の各値の直後の真偽値が true なら SQL NULL を渡します。SQL の型は列の文脈か明示キャストで決めます。既存の `cStrings` は個数がコンパイル時に固定されます。
- SQL は標準側で管理する定型文だけを渡します。大文字の SELECT、INSERT、UPDATE、DELETE、WITH と明示的な SAVEPOINT、ROLLBACK TO SAVEPOINT、RELEASE SAVEPOINT に対応します。先頭語の確認は取引の重複開始などを防ぐ補助です。HTTP 入力から SQL や権限の設定を受け付けてはいけません。
- 第2引数が空文字列なら更新用です。スキーマ名を指定すると READ ONLY で開始し、管理者、スキーマの不在、USAGE 不足、CREATE 権限、指定スキーマ内の表・列への書き込み権限を検査します。参照先はスキーマ修飾し、SELECT は DB 側の権限にも従います。読取と更新は別の接続枠を使い、各枠の接続設定はサーバー内で固定です。
- 第3引数が true なら最後に ROLLBACK を送り、確認後に `rolled-back` を返します。通常は COMMIT を確認してから行を公開します。途中の失敗では接続を閉じ、未確定の変更を破棄します。確定結果が不明な場合は `unknown` を返し、自動再送しません。
- 行を返す文ごとに、その文の直後で `expect` に列名、OID、NULL 可否を列順に指定します。0行でも列数、名前、順序、OID を照合します。NULL 可否は値ごとに検査します。行・列・配列要素の添字は0始まりです。
- 1回の実行で複数の SELECT を同じ接続・取引で実行できます。確定後に `rows()` と `cell(row, col)` で最後の結果を読めます。`result(0)` で最初の結果に切り替えます。空の結果も1件と数えます。範囲外の指定は false を返し、選択中の結果を維持します。取消や後続の文の失敗では最初の結果も読めません。
- `PgCell` の `missing` は SQL NULL を表します。`text` は結果の解放前に複製します。整数は `integer`、真偽値は `flag`、有限の浮動小数は `number` でも取得できます。numeric は十進文字列を保持します。必要に応じて呼び出し側で `decimal` に変換します。日時は ISO、UTC の設定で取得した文字列です。
- TEXT[] は1次元の標準表記に対応し、`cell(row, col).count` と `element(row, col, index)` で順序、重複、空文字、要素 NULL を取得できます。配列自体の NULL と空配列も区別できます。多次元と明示的な下限を含む表記は拒否します。
- `sqlState()` と `constraint()` にサーバーが返した SQLSTATE と制約名を保持します。23505 は `duplicate`、23503 は `foreign-key`、40001 と 40P01 は `retryable` です。再試行の判断は呼び出し側に残します。

## 同期の取引と式スコープ

開発 SDK の Native 向けに、複数回の問い合わせで同じ接続を使う経路があります。以下は `compiler/scripts/bootstrap/fixtures/pg-lease/reader.nx` の固定2列の例です。

~~~nx
let users = Tables.users;
let first = this.pg.from(users).select(users.id, users.name).many();
let second: List<UserRow> = this.pg.from(users).select(users.id, users.name).many();
~~~

`Pg` は `Factory<PgQuery>` で子を作ります。`PgQuery` は親と同じ取引の `PgSession` を注入されます。列名、順序、型、NULL を検査して所有する行に変換し、式の終了時に子を破棄します。最初の式で返した行も、取引も、次の式で有効です。例の `Pg` と `PgQuery` は試験用の具象型です。任意の投影を生成する公開 API や HTTP の既存経路の移行は別途扱います。

### 貸出から返却まで

1. アプリケーションの入口で上限を指定したプールを開き、取引の入口で1枠を予約します。プールと予約の所有者はローカル変数です。接続情報と取得・解放関数の組が違う資源は同じプールで再利用できません。上限到達時の同期予約は待たずに失敗します。
2. 取引スコープの `PgSession` は、接続設定と状態、貸出を識別する値を持ちます。クラスに接続のアドレスや `NativeHandle` を保存しません。取引境界が `begin` と `finish` に予約を一時的に渡します。問い合わせ側には予約もハンドルも渡しません。
3. 各操作は有効な貸出からだけ接続を取り出し、使用後は同じ貸出に戻します。接続の所有移動には [C ABI の資源保管](../adr/compiler/0067-c-abi.md)を使います。二重使用と返却後の取得を拒否します。貸出中に接続を失った場合は、別の接続を開いて処理を続行しません。
4. 失敗した操作の後は同じ接続でロールバックを試みます。確定の応答が失われた場合は結果を不明として扱い、書き込みを再送しません。`COMMIT` または `ROLLBACK` とアイドル状態を確認し、`DISCARD ALL` が成功したときだけ再利用します。例外で完了処理に到達しない場合は、予約の解放時に接続を破棄します。

`PgSession.execute` に渡す `PgData` はその操作の結果を保持します。取引内で結果を読めることと、変更の確定を区別します。従来の `PgSync.run` と `PgAsync.run` に渡す一括処理の結果は、従来どおり確定後に読み出せます。

汎用の貸出処理は `compiler/standard/resource` の Naxus で実装します。低水準の接続部分はメモリ、排他制御、乱数、外部関数の呼び出しと ABI 変換を担当します。SQL、行変換、再利用の可否は ORM が決めます。資源の保管先は開発 SDK の独立したアーカイブメンバーであり、使わないアプリにはリンクされません。

`compiler` から `python3 -B scripts/bootstrap/test-resource-pool.py "$sdk"` で資源の移動と失効を、`python3 -B scripts/bootstrap/test-pg-lease.py "$sdk"` で隔離した PostgreSQL 上の取引を検証できます。後者は一時ディレクトリ内の Unix ソケットを使い、TCP で待ち受けません。

## 準備済み問い合わせ

[共通スキーマから生成した問い合わせ](orm.md#共通スキーマから問い合わせを作る)は `PgData.prepared(sql, values)` を使います。`values` は0〜10個のテキスト値を順番に保持する `List<string>` です。送信前に値を複製します。生成される SQL では型をキャストで明示し、NULL には `NULL::text` などの固定式を使います。直接 SQL の場合は SQL 側で各プレースホルダーの型を確定してください。従来の `pair` などの個数と NULL の扱いは変わりません。

`PQsendPrepare` で無名の文を準備し、`PQsendQueryPrepared` で実行します。同じ取引内で同一の SQL が連続した場合、2回目以降は準備を省きます。別の文が入った後や接続返却後まで準備状態を引き継ぎません。送信・待機・失敗・確定の扱いは同期版と HTTP 版の既存のドライバーに従います。アプリの問い合わせ1文には準備や取引制御、権限検査の通信が別に発生します。

`expectStrings(name, nullable)` は `text[]` を `List<string>` として取得する列を登録します。要素の NULL は取引中に `element` として拒否します。`expect(name, 1009, nullable)` を使うと従来どおり要素ごとに NULL を調べられます。

## 隔離試験

macOS で、対応する SDK と `pg_config` がある環境を使います。`naxus/compiler` で次を実行します。試験用の PostgreSQL は一時ディレクトリ内の Unix ソケットだけで待ち受けます。HTTP 試験はループバックを使います。

~~~sh
python3 -B scripts/bootstrap/test-pg-queries.py "$NAXUS_SDK"
python3 -B scripts/bootstrap/test-pg-queries.py "$NAXUS_SDK" --release
python3 -B scripts/bootstrap/test-applications.py "$NAXUS_SDK/bin/naxus-compiler" --installed
python3 -B scripts/bootstrap/test-applications.py "$NAXUS_SDK/bin/naxus-compiler" --installed --release
python3 -B scripts/bootstrap/test-pg-driver.py "$NAXUS_SDK"
python3 -B scripts/bootstrap/test-pg-driver.py "$NAXUS_SDK" --release
python3 -B scripts/bootstrap/measure-pg-boundary.py "$NAXUS_SDK"
python3 -B scripts/bootstrap/measure-pg-boundary.py "$NAXUS_SDK" --release
~~~

`test-pg-queries.py` は生成 SQL と行型、実 DB、無効な定義と呼び出し、接続前の拒否を調べます。`test-pg-driver.py` は内部ドライバーを調べます。どちらも同期・HTTP 1ワーカー・4ワーカーで照合します。`test-applications.py` は従来の QueryDb の引用識別子、件数、条件検索と権限も検査します。`measure-pg-boundary.py` の投影6件の LIMIT は従来の `queryBound` 側の制約です。

`IR only` は中間表現の生成まで、`LIMIT` は現行の制約を示します。試験の正常終了には制約の再現も含みます。直接 FFI の試験は標準パッケージの宣言でパラメーターを渡し、引用符を含む文字列、NULL、空文字列、タグ配列、ロールバックとコミットを検査します。配列は PostgreSQL のテキスト表現で照合します。CLI とコンパイラの両方で libpq が一度だけリンクされることを確認します。自動リンクに失敗すると試験も失敗します。

HTTP 試験では引用符を含む UTF-8 文字列を要求から渡します。INSERT 後に C 整数への変換とゼロ除算でそれぞれ失敗させ、未確定の書き込みが残らず、接続終了後の要求も成功することを確認します。

`HTTP native` の試験は 1・4 ワーカー、同時 2 接続、待機 2 件で実行します。接続番号、前の要求による設定変更、満員時の拒否と順序、切断、HTTP と SQL の期限、確定応答の遅延、停止後に残る接続を検査します。従来の経路も同じ一時 DB 環境で別途確認します。

[ADR 0024](../adr/compiler/0024-pg-datasource-lifecycle.md)

## Migration の差分を生成する

開発版 Native SDK の `@naxus/migration/pg-migration` は、[共通スキーマ](orm.md#共通スキーマから行型を作る)とレビュー済みの SQL を入力に取ります。宣言の読み取りには通常の Naxus プログラムを使います。アプリケーションの起動や行型の生成は不要です。検証環境は PostgreSQL 19.0、UTF8 です。

|比較の向き|報告|用途|
|---|---|---|
|履歴を再生した DB → 実 DB|drift missing / extra / changed|履歴から再現できない変更を特定します。|
|履歴を再生した DB → 宣言|candidate|次の移行で必要な DDL を示します。|
|認識外の定義|preserve|式、部分索引、未対応の制約などを残します。変更先との衝突や削除による巻き込みの可能性があれば manual で止めます。|

### 入力と接続

- `info` は調査先の読取用設定です。REPEATABLE READ READ ONLY の同じ取引内でカタログと事前検査の両方を読みます。既存の名前空間には[ドライバーの読取条件](#同期と-http-で同じ行を読む)を適用し、DB の CREATE も拒否します。名前空間が存在しない初回も扱います。事前検査に必要な表には SELECT が必要です。行セキュリティで一部の行だけを検査することを避けるため、取引内で row_security を off にします。
- `shadow` には、あらかじめ用意した使い捨ての別 DB と専用ロールを指定します。DB 名は `naxus_shadow_` で始めます。実接続で取得した DB 名やロール名のいずれかが調査先と同じ場合は拒否します。別クラスタでも同名を拒否します。再生側には DB の CREATE が必要です。既存の利用者スキーマや public 内のリレーション・関数・型があれば停止します。空の public は両側に存在する状態で比較できます。両ロールとも管理者・CREATEDB・CREATEROLE・REPLICATION・BYPASSRLS を避けます。
- `versions` はレビュー時に確定した順序、版、親版、UTF-8 SQL 本文の SHA-256（小文字の16進表記）を持つ一覧です。先頭の親版は空文字列です。`files` は別途読み込んだ版と SQL 本文です。両者を同じ作業ファイルから毎回作り直すと改変を検出できません。件数、版の順序と重複、直前の親版、**全版**のハッシュを再生前に照合します。
- 履歴には信頼できる、取引内で実行可能な SQL ファイルだけを使います。複数文を版ごとに libpq に渡し、全版を通して1取引で再生します。初期 search_path は pg_catalog です。名前空間を修飾するか、履歴内で明示します。ファイル中の取引制御や外部への副作用は禁止です。各版の後で取引状態を検査し、カタログ取得後に ROLLBACK します。任意 SQL の安全性やファイル中の個別の文は検証しません。再生専用 DB とその権限の分離を維持してください。

### 呼び出し例

次の例では履歴が空の状態から始めます。`info` と `shadow` は信頼できる接続設定で、認証情報はソースに保存しません。戻り値が ok のときだけ、呼び出し元の空の `sql` に文末のセミコロンを含む SQL が順に入ります。報告と SQL には別々の空リストを指定します。

~~~nx
import { PgMigration } from '@naxus/migration/pg-migration';
import { MigrationVersion } from '@naxus/migration/migration-version';
import { MigrationFile } from '@naxus/migration/migration-file';
import { PgSchema } from '@naxus/schema/pg-schema';
import { SchemaColumn } from '@naxus/schema/schema-column';
import { SchemaKey } from '@naxus/schema/schema-key';

class Library {
  constructor(private schema: PgSchema, private migration: PgMigration) {}

  inspect(info: string, shadow: string, report: List<string>, sql: List<string>): string {
    let columns = new List<SchemaColumn> {};
    let keys = new List<SchemaKey> {};
    columns.add(this.schema.column("Book", "id", "integer", false, "serial"));
    columns.add(this.schema.column("Book", "title", "text", false, ""));
    keys.add(this.schema.key("Book", "Book_pkey", "primary", "id", ""));
    let versions = new List<MigrationVersion> {};
    let files = new List<MigrationFile> {};
    let approvals = new List<string> {};
    return this.migration.diff(info, shadow, "library", columns, keys, versions, files, approvals, report, sql);
  }
}
~~~

既存の履歴は `new MigrationVersion { version: "001", parent: "", sha256: pin }` と `new MigrationFile { version: "001", sql: source }` を各一覧に加えて渡します。版の並びは親版の連鎖で指定します。関連名は ORM だけで使うため、DB の差分に含めません。列の物理位置の違いも移行対象外です。複合キーの列順は比較します。

### 結果と手動判断

|戻り値|扱い|
|---|---|
|ok|SQL が空なら対応範囲の再差分はゼロです。preserve があれば残る定義を別途確認します。|
|drift|調査先の差を報告します。独立して作れた candidate も表示します。実データ検査と SQL の引き渡しは停止します。|
|manual|改名の可能性、未対応の変換、既存の自動採番の切替、未対応定義との衝突などがあります。移行を手書きして再比較します。|
|unsafe|事前検査で既存データが失われる、または制約に違反する可能性を検出しました。承認しても SQL は返しません。|
|review|事前検査を通過した要確認の文があります。計画を確認し、承認する文の全文をセミコロン込みで approvals に入れて再検査します。|
|その他|宣言不正、denied、shadow-denied、history-parent、history-checksum、history-replay、catalog、preflight などです。途中結果は使わず原因を解消します。|

- 表や列などで同じ範囲に削除と追加の両方があれば自動改名を避け、手書きの移行を求めます。通常の削除では外部キー、索引、主キー、列、表の順に依存を外します。DROP に CASCADE を付けません。表をすべて作成してから列、主キー、一意索引、通常索引、外部キーを作成するため、循環参照も扱えます。
- [整数の既定値](orm.md#共通スキーマから行型を作る)を持つ必須列は、既存行のある表にも `ADD COLUMN "edition" integer DEFAULT 1 NOT NULL` のように1文で追加します。既存行と、値を省略した新規行に同じ定数が適用されます。既存列への既定値の設定・変更は既存行の値を変更しません。整数の範囲外、計算式、任意の SQL は宣言に指定できません。未対応の既定値を含むカタログはそのまま保持し、自動取込を止めます。
- 主キー・一意索引・通常索引を3列まで照合します。既存列を一意化する際は全列が非 NULL の行を列の組全体で比較します。降順、式、部分索引、既定以外の NULL 順などは3列目でも自動移行しません。
- 残る行や非 NULL 値、必須化時の NULL、既定値のない新規必須列への埋め戻しの要否、一意化時の重複、既存列への外部キー追加時の参照先を調べます。既存表に新しい列を含むキーを追加する場合、行が残っていれば手動で段階を分けます。型変換は integer と text の往復、bigint から integer の範囲、timestamp のミリ秒への縮小を検査します。これらの要確認操作では、検査後に文ごとの承認が必要です。
- 事前検査は観測時点の結果です。適用までに別の更新が入り得ます。SQL をレビューし、別の一時 DB に適用して、履歴に加えた状態で再比較してください。出力には DB 上の式が含まれるため取り扱いに注意します。実 DB への自動適用、管理表、配備ロック、障害復旧、CLI はこの API の範囲外です。

`naxus/compiler` で `python3 -B scripts/bootstrap/test-pg-migration.py "$NAXUS_SDK"` を実行すると、専用 Unix ソケットの一時クラスタで Debug・Release の SQL と実 DB の結果を照合できます。[設計判断](../adr/dbms/0003-schema-catalog-query-builder.md#履歴と宣言を比較する)も参照してください。

## 移行履歴と復旧

開発 SDK の [Migration CLI](../tooling/cli.md#postgresql-の-migration-cli) は標準ライブラリの `@naxus/migration/pg-deployment` を使います。同期の専用 libpq 接続を所有します。アプリケーション用プールの接続は使いません。適用と復旧に必要な一覧、承認済み SQL と接続設定は信頼できる配備元で管理します。

### 照合と適用

- 実 DB の現在位置は `naxus_migration.control` と `history` から判定します。管理対象の名前空間、総試行数、連番、版、親版、SHA-256、試行番号、状態、開始と終了の時刻、失敗分類、試行 UUID と行の検査値を確認します。開始記録は版と試行番号の組で一意です。行の検査値は偶発的な破損を検出するためのもので、DB 所有者の改ざんに対する署名の効力はありません。
- 承認一覧とファイルを照合し、適用時は DB 単位でセッションの advisory lock を取得してから履歴を読みます。競合時は `locked` を返します。再生先では全版の SHA-256 を実行前に照合します。実 DB は適用済み部分の再生結果と比較します。新しい宣言への候補は承認済み全版の再生結果を起点にします。未適用版をドリフトに数えません。
- 履歴の改変、欠落、分岐、失敗版の放置、実体の不一致では配備を止めます。配備できる SQL は標準の差分生成で検証できる DDL に限定します。1行1文、末尾にセミコロン、空行と行頭からの `--` コメントを許可します。名前空間を明示します。宣言から配備時に新たな SQL を作成して実行する経路はありません。再生前後から検査項目と許容する文を求め、確認した版別 SQL 本文をそのまま使います。例えば、最終定義を変えずに途中で列を削除して作り直す SQL は拒否します。
- `transaction` 以外の分類、取引制御、取引外の索引作成、任意の DML、バックフィル、自由形式の SQL や自動判定できない改名には対応していません。一般の SQL パーサーや隔離実行機能はありません。承認した SQL だけを再生してください。再生先は毎回空の別 DB です。カタログの対象と制約は[差分生成](#migration-の差分を生成する)と共通です。名前空間をまたぐ依存や未対応の DB オブジェクトの完全な照合はできません。
- 開始記録を `started` で先に確定します。対象スキーマの通常表を安定した順で ACCESS EXCLUSIVE ロックし、READ COMMITTED でカタログを再読してからデータ検査を繰り返します。ロック待ちは5秒です。検査後に DDL を実行し、次版の再生結果と照合してから同じ取引で `applied` を確定します。次版に進む前に履歴を再読します。運用時はアプリの読み書きを止める時間を確保し、並行する手動 DDL を避けてください。
- 障害時は取り消しを確認した後に `failed` を保存します。SQLSTATE を取得できた DDL エラーは `ddl-`、確定拒否は `commit-` で分類します。未適用の後続版は実行しません。初版のベースラインは `baseline`、手動の復旧判断は `rolled-back` または `resolved` として残ります。再試行時は新しい試行番号を使います。

### 確定応答を受け取れなかった場合

接続を閉じ、新しい接続でロックを再取得し、履歴とカタログを再照合します。同じ接続先名・ロール・試行 UUID と実体の確認を必要とします。通信断を理由に SQL を自動再送しません。

|結果|判断|
|---|---|
|recovered|同じ試行の成功記録と実体が一致し、後続版はありません。|
|recovered-pending|同じ試行の成功を確認しました。後続版は未適用です。状態を確認してから再度配備します。|
|interrupted|開始または失敗の記録が残っています。実体に基づき resolve の操作を選びます。|
|unknown|ロック・再接続の失敗、履歴と実体の不一致、試行を特定できないなどの理由で確定を判断できません。自動継続せず、対象 DB と履歴を調査します。|

`naxus/compiler` で次の試験を実行できます。専用 Unix ソケットの一時クラスタ内で、更新競合、二重起動、途中の DDL 失敗、遅延制約による確定拒否、確定要求と確定応答の喪失、復旧時のドリフトと再開を検査します。

~~~sh
python3 -B scripts/bootstrap/test-pg-deployment.py "$NAXUS_SDK"
~~~
