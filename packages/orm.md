# PostgreSQL のクエリと行型

[非同期プール](postgres.md)とクエリの型検査は別の責務です。実例は `naxus/compiler/examples/pg/` と `examples/web-pg/` にあります。

## Naxus 製コンパイラの対応範囲

Native の通常のメソッドで、[モジュール定数](../adr/compiler/0037-namespace-constants.md)から名前を取り出せます。`examples/pg/schema/tables.nx` の `Tables` を import した場合、次の2行はどちらも `users` を出力します。

```nx
let users = Tables.users;
console.log(Tables.users.sqlIdentifier);
console.log(users.sqlIdentifier);
```

[フィールド展開](../compiler/self-hosting.md#構造体のフィールド展開とモジュール定数)では `Fields.count<T>()`、`Fields.name<T>(i)`、`Fields.kind<T>(i)` で具体的な行型を調べられます。`i` には整数変数を渡します。定数本体を実行時に取り出したり、列の定義を任意に走査したりする機能は含みません。

同期の `examples/pg` では `integer` と `text` の投影を確認しています。アプリケーション用の経路では引き続きコンパイラとランタイムが SQL を組み立てて実行する場合があります。

[内部ドライバーの複数の投影](postgres.md#同期と-http-で同じ行を読む)は、同じ取引で読み取った行をまとめて確定します。従来の `from(...).select(...).many()` と `queryBound<T>` の実行経路には以下の制約が残ります。

HTTP の `queryBound<T>` では、結果の列数を検査し、位置で `int` と `string` を読み取ります。**列名や PostgreSQL の型番号（OID）の一致は検査されません。** 列の別名と順序、型を SQL 側でも合わせてください。

| 1列の投影を使った試験 | HTTP 結果と同じ取引内の直前の書き込み |
|---|---|
| `int` に一致する整数 | 200、確定 |
| 列名だけが違う整数、または `int` に数値文字列 | いずれも 200、確定 |
| 列数は同じで列名と OID が違い、結果は 0 行 | 200、確定 |
| `int` に整数へ変換できない文字列 | 500、ロールバック |
| `note?: string` に文字列または NULL | いずれも 500、ロールバック |
| `List<string>` に `text[]` | 500、ロールバック |

上記は応答本文を固定して行取得だけを調べた結果です。nullable と配列は行型としてコンパイルできても、値のある行の取得には未対応です。[接続と再現手順](postgres.md)も参照してください。

## パッケージの型付き投影

- スキーマ専用の登録処理とテーブル・列の専用型は廃止した。モジュール定数から具体的な struct を作り、メソッド名は宣言から解決する。列の選択順に匿名行型を構成し、`List<UserRow>` とはフィールド名・型・順序を照合する。
- `namespace` は定数を作る `return new` に限る。ジェネリック `object` は実行時の値にはせず、ファクトリの戻りを同じ式で読む（[0035](../adr/compiler/0035-expression-generic-object.md)）。クエリ以外の任意のメソッドや、`new` したジェネリック object の保存は未対応。
- [フィールド展開](../adr/compiler/0068-record-fields.md)を使って投影行を生成する。トランザクションの開始と終了はデコレータ定義が名指す依存とメソッドである。
- アプリから unsafe を使用する必要はない。パッケージが列の長さと借用期間を確認し、必要な文字列を複製する。

固定した2列で [式ごとのクエリと取引ごとの接続](postgres.md#同期の取引と式スコープ)を確認する実 DB 試験があります。型推論と明示した `List<UserRow>` を使う例です。取引内では読み取り、更新、挿入と衝突更新の結果を同じ接続で参照できます。

## リグレッション

- `mise run nx-pg` — `examples/pg/main.nx` のコンパイル。`mise run aot-pg-isolated` は一時 DB で検証する。
- `mise run build` 後の `mise exec -- target/debug/naxus compile examples/pg-http/main.nx` — スカラー SQL + HTTP（別経路）

[クエリ構築の判断](../adr/dbms/0003-schema-catalog-query-builder.md) · [型付きの行変換](../adr/dbms/0004-direct-libpq.md)

## 共通スキーマから行型を作る

開発版 Native SDK の `@naxus/schema/pg-schema` が提供する `PgSchema` を生成用のプログラムに注入します。列とキーはそれぞれ `@naxus/schema/schema-column` の `SchemaColumn` と `@naxus/schema/schema-key` の `SchemaKey` です。次の例では生成前に空の `generated` ディレクトリを用意します。

```nx
let columns = new List<SchemaColumn> {};
let keys = new List<SchemaKey> {};
columns.add(this.schema.column("Book", "id", "integer", false, "serial"));
columns.add(this.schema.column("Book", "title", "text", false, ""));
columns.add(this.schema.column("Book", "notes", "text", true, ""));
keys.add(this.schema.key("Book", "Book_pkey", "primary", "id", ""));
if (this.schema.emit("library", columns, keys, "generated") == false) { return 1.0; }
```

表の初出順、表内の列とキーの宣言順で標準出力に一覧を出します。複合キーは指定順を保ちます。外部キーの参照先と両方向の関連名は全表を収集した後で検査します。生成は開発者が明示的に実行します。書き出し中の入出力エラーでは一部のファイルが残り得るため、成功した出力一式だけを利用してください。

| 生成型 | 使用例と規則 |
|---|---|
| BookRead | 全列を持ちます。notes__null が true のときは notes の値を使いません。 |
| BookInsert | BookWrites の createInsert("題名") で必須値を渡します。既定値付きの列と NULL 可の列は省略でき、serial は書き込めません。 |
| BookUpdate | createUpdate() は全列を省略します。setUpdate_notes(row, "") は空文字、clearUpdate_notes(row) は NULL です。 |
| BookWrites | 生成したメソッドが新しい行を返します。リストは要素を複製し、元の行を変更しません。 |

省略可能な列の `__present` が false の場合はその列を送信しません。true のときだけ NULL 可の列の `__null` を確認します。状態を表すフィールドも通常の構造体の一部です。直接初期化で矛盾したフラグを作れるため、書き込みには生成したメソッドを使います。型は [通常の型検査](../adr/compiler/0025-generics-monomorph-route-a-orm.md)で照合します。生成器の import は行型の利用には不要です。

対象は単一の名前空間、ASCII の PascalCase の表名、Naxus のフィールドに使える列名（連続する下線は予約）、integer、text、timestamp(3)、text[] です。日時は string、配列は List&lt;string&gt; です。serial、CURRENT_TIMESTAMP、integer の整数定数、最大3列の主キー・一意索引・通常索引（btree 昇順）、単一列の外部キー（更新・削除とも CASCADE）を扱います。各表には書き込み可能な列が必要です。配列自体の NULL は保持します。配列要素の NULL、日時の妥当性、SQL の発行、実 DB との比較、移行履歴はこの型生成の対象外です。

`column("Book", "edition", "integer", false, "1")` の末尾は既定値の表記です。符号付き32ビット整数の範囲で、0 または先頭ゼロのない十進数を使います。負の数にだけマイナスを付けます。空文字は既定値なしです。挿入時に省略すれば DB の既定値を使い、明示した値は他の integer 列と同じようにバインドします。

`key("Item", "item_pk", "primary", "site", "shelf", "slot")` は3列を指定する例です。2列目を省いて3列目を指定することはできません。従来の1〜2列の呼び出しはそのまま使えます。`SchemaKey` を構造体リテラルで直接作る場合は `third` が必要です。3列目がない場合の値は空文字です。

コンパイラのディレクトリで `python3 -B scripts/bootstrap/test-schema.py SDKのパス` を実行すると、図書と書架を例に宣言の検証、行型の生成、Debug と Release の実行、誤った操作のコンパイル拒否を確認できます。

## 共通スキーマから問い合わせを作る

開発版 Native SDK の `@naxus/orm/generate` で、標準のスキーマ宣言から問い合わせ用の `object` と投影行の `struct` を出力できます。生成器は開発時に実行します。実行時に必要なのは生成した型、[内部ドライバー](postgres.md#同期と-http-で同じ行を読む)、接続先で使う libpq です。

### 生成手順

上の Book の例で `PgSchema.emit` に続けて次のコードを実行します。コンストラクターには `PgQueries` と `PgSelect` をそれぞれ `queries`、`select` として注入します。生成先は毎回空にします。宣言が不正な場合やファイルの書き出しに失敗した場合は、その回の出力を使わずに終了します。

~~~nx
import { PgQueries } from '@naxus/orm/generate/pg-queries';
import { PgSelect } from '@naxus/orm/generate/pg-select';
import { SelectPart } from '@naxus/orm/generate/select-part';
~~~

~~~nx
if (this.queries.emit("library", columns, keys, "generated") == false) { return 2.0; }
let parts = new List<SelectPart> {};
parts.add(this.select.field("b", "id", "id"));
parts.add(this.select.field("b", "title", "label"));
parts.add(this.select.where("b", "title", "="));
parts.add(this.select.order("b", "id", false));
if (this.select.emit("library", columns, keys, "Book", "b", "FindBooks", parts, "generated") == false) { return 3.0; }
~~~

生成器が表・列・関連・比較演算子・別名を照合します。`FindBooks.bind` の第2引数は `string`、`FindBooksRow` のフィールドは `id: int`、`label: string` です。未宣言のフィールドや異なる引数型は利用側のコンパイルで拒否されます。問い合わせ名は表名と同じ規則で付け、生成ファイルの名前が重ならないようにします。

### 同じ取引で生成した問い合わせを実行する

開発 SDK では、生成時に `PgQueries.emit` と `PgSelect.emit` の末尾に `true` を渡して、取引スコープのクラスも出力できます。既存の引数だけで生成するときは、追加のクラスを出力しません。生成先では問い合わせ名に `Operations` を付けた名前も予約してください。

~~~nx
if (this.queries.emit("library", columns, keys, "generated", true) == false) { return 2.0; }
if (this.select.emit("library", columns, keys, "Book", "b", "FindBooks", parts, "generated", true) == false) { return 3.0; }
~~~

次は生成された通常のメソッドを呼ぶ例です。取引を開始した側が `PgSession` の終了処理を行います。

~~~nx
import { Scoped } from '@naxus/di/scoped';
import { PgTransaction } from '@naxus/orm/pg-transaction';
import { FindBooksOperations } from './generated/find-books-operations.nx';
import { FindBooksRow } from './generated/find-books-row.nx';

@Scoped(PgTransaction)
class Lookup {
  constructor(private books: FindBooksOperations) {}

  byTitle(title: string): List<FindBooksRow> {
    return this.books.many(title);
  }
}
~~~

同じ取引内の別の問い合わせも同じ接続を使います。生成されたクラスは引数をバインドし、問い合わせを実行し、指定した列と順序の行を所有するリストを返します。0件でも列数、名前、型番号、NULL の許可を照合します。表の操作は `BookQueryOperations` に生成され、書き込みには `RETURNING` を付けます。競合を無視したときの返却行は0件です。

`PgQueries.emit` で取引スコープの生成を有効にすると、表ごとの型と、列を識別する型を生成します。`User` 表では `UserColumn`、`UserTable`、`UserFields`、`UserSchema` に加え、`UserIdColumn`、`UserNameColumn`、`UserCityColumn` が生成されます。列数に比例する型だけを作ります。大文字、下線、表の型名と衝突する列名などは表名と列名を下線で区切ります。

表の定義には生成された `field_列名()` を宣言順に並べます。例えば次の表で、`name` と `city` はともに SQL の text です。

~~~nx
import { UserSchema } from './generated/user-schema.nx';

namespace Tables {
  const users = UserSchema.table("User", {
    id: UserSchema.field_id(),
    name: UserSchema.field_name(),
    city: UserSchema.field_city(),
  });
}
~~~

通常のメソッドでは `users.name` を `UserColumn<string, UserNameColumn>`、`users.city` を `UserColumn<string, UserCityColumn>` として受け取ります。[型引数の宣言](../adr/compiler/0031-struct-field-expansion.md#同じ構造の引数を宣言で区別する場合)が違うため、同じ引数の数でも選ぶメソッドが決まります。取得した `name` と `city` は両方とも `string` です。従来の `Schema.text()` で宣言する `UserColumn<string, string>` も利用できます。その場合は列名と位置を実行前に照合する必要があります。

~~~nx
let users = Tables.users;
let names = this.pg.from(users).select(users.id, users.name).many();
let cities: List<CityRow> = this.pg.from(users).select(users.id, users.city).many();
~~~

この例は試験用の `Pg` で2種類の投影を宣言しています。取引スコープを有効にして `PgSelect.emit` で同じ表の列をそのまま選ぶと、並べ替えの有無にかかわらず、投影ごとに `UserSelection` や `CitySelection` のようなクラスも生成されます。試験用の `Pg` は `select` ごとに該当するクラスを `Factory` から生成し、`check` に列を渡します。ここで列名と0から始まる宣言位置を照合します。`many` で行を取得し、式の終了時に子を解放します。親の取引と返したリストは維持します。結合、別名、集計、絞り込み、ページングは引き続き生成された操作クラスを使います。

利用者側で `Tables` と `Pg` も生成する例が本体の `compiler/scripts/bootstrap/fixtures/pg-queries/declared-generator.nx` にあります。スキーマから列を識別する型と表の定義を作り、6件の投影宣言から `select` の引数型と戻り型を決めます。`declared-operations.nx` では次の2件を同じ取引で実行します。2列がともに文字列でも、列順が違うので行型を取り違えるとコンパイル時に検出できます。

~~~nx
let forward: List<ForwardRow> = this.pg.from(users).select(users.name, users.city).many();
let reverse: List<ReverseRow> = this.pg.from(users).select(users.city, users.name).many();
~~~

この生成例は単一の表を対象にしています。投影宣言に含まれない列の組み合わせの推論、HTTP の非同期実行への適用は未完了です。

### 同期と HTTP での使い方

~~~nx
import { FindBooks } from './generated/find-books.nx';
import { PgSync } from '@naxus/orm/pg-sync';
import { PgData } from '@naxus/orm/pg-data';
import { PgColumn } from '@naxus/orm/pg-column';
import { PgCell } from '@naxus/orm/pg-cell';
import { PgStatement } from '@naxus/orm/pg-statement';

class Lookup {
  first(info: string, title: string): string {
    let d = new PgData { steps: new List<PgStatement> {}, columns: new List<PgColumn> {}, cells: new List<PgCell> {}, elements: new List<PgCell> {}, state: "", constraintName: "", outcome: "" };
    let books = new FindBooks { index: 0 };
    let sql = books.bind(d, title);
    let db = new PgSync { info: info };
    let status = db.run(d, books.schema(), false);
    if (status != "committed") { return status; }
    if (d.rows() == 0) { return "absent"; }
    return books.next(d).label;
  }
}
~~~

`bind` は SQL と結果の列定義を登録し、値を含まない SQL を返します。上の例では条件は `"b"."title" = $1::text` です。SQL を確認するだけなら `run` を呼ぶ必要はありません。`schema()` が返す名前空間を使って読取権限を検査します。読取用の生成メソッドは任意の SQL を引数に取りません。接続設定・生成定義・直接 SQL はサーバーで管理してください。

`read(d, i)` は指定行を読み、`next(d)` は現在の行を読んで位置を進めます。`readAll(d)` は現在の行位置を変えずに、結果の全行を新しいリストに取り出します。行位置は0始まりで、結果ごとにオブジェクトを作ります。HTTP では[通常メソッド](http.md#通常メソッドの呼び出し)内で同じ型をローカルに作り、`PgAsync.run` に接続枠と期限を追加します。HTTP の境界を越える値にはスカラーを使います。

### 書き込みと競合対象

`BookQuery` は `BookWrites` と共通の挿入・更新用メソッドを持ちます。各メソッドの最初の引数はその取引の `PgData` です。次の例は更新用の接続で実行します。

~~~nx
let books = new BookQuery { returning: 1 };
let row = books.createInsert(title);
let sql = books.insert(d, row);
let status = db.run(d, "", false);
if (status != "committed") { return status; }
return books.read(d, 0).title;
~~~

- 主キーと一意キーごとに `select_id`、`update_id`、`delete_id`、`ignore_id`、`upsert_id` のようなメソッドを生成します。`select`・`delete` はキー値、`update` は更新行とキー値、`ignore` は挿入行、`upsert` は挿入行と更新行を取ります。自動採番列には値を指定できません。
- 3列の主キーでは、例えば `select_site__shelf__slot` に3つのキー値を渡します。親のページングでは並べ替えと結合結果の区切りの両方に3列を使います。結合を伴うページで親の主キーの一部しか投影しない宣言は拒否します。
- `(shelf, label)` の複合一意索引には `ignore_shelf__label` と `upsert_shelf__label` を使います。列の順序は宣言順です。単独の一意性が宣言されていない場合、`ignore_shelf` や `ignore_label` の呼び出しはコンパイルできません。通常索引や外部キーだけでは競合対象になりません。
- `returning: 1` は全列を返します。`DO NOTHING` や条件に合わない更新・削除では0行になります。先行する書き込みには `returning: 0` を使います。結果を取得できるのは最終文の1組です。空の更新と0・1以外の設定は送信前に拒否します。
- 省略された列は SQL から外し、明示された NULL は型付きの `NULL`、それ以外の値は型付きプレースホルダーにします。空文字と空配列も独立した値です。`List<string>` に変換できない NULL 要素があれば確定前に失敗します。NULL 要素自体を読む場合は `PgData.expect` と `element` を使います。

### 投影・関連・集約の範囲

|宣言|結果|
|---|---|
|`field`、`where`、`order`|表の別名で列を特定し、列順・別名・型を保持します。条件は等号・不等号・大小比較・`IS NULL` の AND です。並び順は親を先にし、各側で宣言順にします。|
|`join(source, relation, alias, outer)`|外部キーの両方向に付けた関連名から結合先を決めます。false は INNER JOIN、true は LEFT JOIN です。別名を変えれば自己結合もできます。欠け得る側の列には `__null` が付きます。|
|`exists`|関連先の存在を相関サブクエリで調べます。|
|`count`、`sum`、`havingCount`|集約以外の投影列を GROUP BY に使います。列の count と integer の sum は int、sum は NULL 可です。HAVING は `count(*)` とバインド値を比較します。|
|`page`|親表を CTE で並べ、主キーを最後の並び条件に加えて LIMIT と OFFSET を適用します。その後に関連を LEFT JOIN でまとめて取得します。|

値の引数は条件の宣言順で、ページング時は末尾に件数、開始位置を渡します。ページには親の主キーが必要です。関連を取得する場合は主キーの全列を投影します。集約、内部結合、子を対象とする WHERE との併用は拒否します。子の有無で親を絞り込む場合は `exists` を使えます。

`parentEnd(d, start)` は同じ親の行が終わる位置を返します。`start` 以上、返却位置未満が1件の親に対応します。子がない親の行も1行残ります。複数の子を持つ親の行をそのまま画面の一覧へ渡すと、親のキーが重複します。複数の一対多関連を同時に結合した場合、子同士の組み合わせの重複排除は呼び出し側が担当します。

### 直接 SQL と試験

`@naxus/orm/generate/pg-shape` の `PgShape.direct(directory, name, fields)` は、結果列を宣言した `List<SchemaColumn>` から行型と読取用オブジェクトを生成します。型は integer、bigint、text、boolean、timestamp(3)、numeric、text[] です。numeric は十進表現を保つ string です。直接 SQL を `d.prepared(sql, values)` で登録し、生成したオブジェクトの `expect(d)` を呼んでから実行します。SQL 本文と列の整合性は実行時に検査します。0行でも列数・名前・順序・OID が一致する必要があります。

`compiler/scripts/bootstrap/fixtures/pg-queries/main.nx` に定義、`queries.nx` に利用例があります。[隔離試験](postgres.md#隔離試験)は生成 SQL、コンパイル時の負例、実 DB の結果と文数を確認します。CTE は親のページ、サブクエリは関連の EXISTS、外部結合は LEFT JOIN に対応しています。任意の SQL 式や全方言への対応は未検証です。

## 宣言と移行の共有

[Migration の差分生成](postgres.md#migration-の差分を生成する)は、行型や問い合わせを生成するときと同じ名前空間、列、キーを受け取ります。関連名を変更しても外部キーの定義が同じなら SQL を生成しません。開発時にスキーマだけを明示的に渡します。問い合わせを使うアプリケーションから移行用の接続や履歴を参照する必要はありません。

[Migration CLI](../tooling/cli.md#postgresql-の-migration-cli) の `migrations/schema.nx` にある `Schema.define` に、同じ列とキーを列挙できます。`db pull` の関連名は DB の外部キーから仮に生成するため、ORM で使う名前に合わせてください。
