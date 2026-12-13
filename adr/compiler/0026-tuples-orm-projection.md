# タプル型・匿名投影・ジェネリック `select`（路線 A）

Status: Accepted

repos:

- naxus-compiler#pending

## 前提

- **`Table` / `Column` / `Pg` はコンパイラの概念ではない。** 第三者パッケージが付けた class / struct 名に過ぎない。
- 同等の型安全は **`Header` / `Row` / `Client`** のような別名でも、**同じジェネリクスと型検査**で実現する。

## 決定（コンパイラが提供する一般機能）

| 項目 | 内容 |
|------|------|
| **object 型パラメータ** | `object Query<Name, Row> { … }` で所属と行型を保持する — [0031](0031-struct-field-expansion.md) |
| **可変長 `select`** | `select(...col: Column<Name, ?>)` は所属を固定し、列ごとに異なる値型を許す。組み込み `column` キーワードは **ない**。 |
| **フィールド参照** | `schema.id` は **そのオブジェクトの struct / ブランド型のフィールドアクセス**として型付け（ドメイン名 `users` はコンパイラ非依存）。 |
| **タプル** | 組み込み **`Tuple<T0, T1, …>`** と `(e1, e2, …)`。ORM 戻りの主役ではない。 |
| **`many()` の推論** | メソッド戻り型がジェネリクスで決まれば **`List<{ id: int, … }>`**（匿名 struct）や **`List<UserRow>`**（注釈＋構造一致）— **ORM 専用 IR を挟まない**。 |
| **`List` 注釈** | `List<struct 名>` と推論結果の **構造的一致**（部分投影と全行 struct の食い違いはエラー）。 |

## パッケージ例（仕様外・illustration）

Postgres 公式パッケージが選んだ名前だけ。コンパイラはこの表をハードコードしない。

| パッケージ上の概念 | 典型的な型の書き方 |
|--------------------|-------------------|
| 接続 | `class Pg { from<Name, Row>(t: PgTable<Name, Row>): PgQuery<Name, Row> }` |
| テーブル記述 | `namespace Tables { const users = Schema.table("users", …); }` → `PgTable<"users", Row>` |
| 列 | `users.id` → **`Column<"users", int>`** 等（`column.nx` の struct） |
| チェイン | `pg.from(users).select(users.id, users.name).many()` |

## 採用しないもの（コンパイラ）

- 組み込み **`table` / `column`** 型。
- **`TableHandle` / `ColumnBrand` / `SqlTableParam`** 等の ORM 専用 `ValType`。
- **`sem/pg_*`** による `from.select.many` の AST 再解析・SQL 畳み込み特化（**撤去目標**）。
- ユーザー向け **`Col_*`・`sql_table`・`SelectRow_*`** などの **仕様上の型名**（単態化の内部名は実装任意だが、**推論の表面に出さない**）。

## 関連

- [0025](0025-generics-monomorph-route-a-orm.md)
- [0027](0027-official-stack-third-party-route-a.md)
- [dbms 0003](../dbms/0003-schema-catalog-query-builder.md)