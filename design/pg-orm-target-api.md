# Postgres ORM — 目標アプリ API とコンパイラの役割

Status: **設計メモ**。初版で使える `namespace` / `object` とフィールド展開の範囲は [0031](../adr/compiler/0031-struct-field-expansion.md)、アプリの書き方は [dbms 0003](../adr/dbms/0003-schema-catalog-query-builder.md) を参照。

repos（目標記述の正本）:

- naxus-compiler `examples/pg/`、`stdlib/db/`、`packages/naxus-db-orm/`

## 進め方（方針）

1. **先にアプリ層** — Spring Boot（サービス + `@Transactional`）、Drizzle（`from` / `select` / `many`）、Nest（DI・lifecycle）を参考に、**`.nx` の見た目と型の物語**を `examples` + パッケージで固定する。
2. **後からコンパイラ** — その物語を **`Pg` 特化なし**の一般機能（`object` とメソッドのジェネリクス、型検査、匿名投影）で実現する。移行期の畳み込み `sem/const_query` は **撤去対象**。
3. **床と FFI** — SQL 実行・libpq は C + `extern`。言語 `unsafe` はパッケージ作者向けで **後回し可**。

`Pg` / `Table` / `Column` は Postgres パッケージの **普通の型名**。`Header` / `Cell` に置き換えても同じ仕組みでよい。

---

## 参考にする既存スタック

| 由来 | naxus で借りるもの | 借りないもの |
|------|-------------------|--------------|
| **Drizzle** | スキーマを TS/nx に書く、`from(table).select(cols).many()`、列は `table.column` | TS 実行時クエリビルダ、ランタイム SQL 文字列組立 |
| **Spring Boot** | サービス層、`@Transactional` 境界、ctor 注入の `Pg` | 実行時 AOP、JDBC をアプリが触る形 |
| **Nest** | `App` + DI 閉包、`PgAdapter` lifecycle | ランタイム DI コンテナ |

コンパイル時に落としたいエラー（Spring/QueryDSL 相当）:

- 存在しない列・テーブルハンドル
- `from(users)` に別テーブルの列を `select`
- `List<UserRow>` 注釈と `select` 投影の不一致

---

## 目標アプリ記述（1 本の例）

以下は [namespace 内の定数](../adr/compiler/0037-namespace-constants.md) を使う `examples/pg/schema/tables.nx` の例。トランザクション境界は [0036](../adr/compiler/0036-interceptor-scopes.md) に沿って呼び出し元の入口に置く。

```nx
// schema/tables.nx
import { Schema } from 'packages/naxus-db-orm/schema.nx';
namespace Tables {
  const users = Schema.table("users", {
    id: Schema.integer(),
    name: Schema.text(),
  });
}

// user-row.nx — アプリ側行型（任意・手書き）
struct UserRow { id: int; name: string; }

// pg-service.nx
import { Pg } from 'stdlib/db/pg.nx';
import { Tables } from './schema/tables.nx';
import { UserRow } from './user-row.nx';

class PgService {
  constructor(private pg: Pg) {}

  probe() {
    let users = Tables.users;
    let a: List<UserRow> = this.pg.from(users).select(users.id, users.name).many();
    let b = this.pg.from(users).select(users.id, users.name).many();
    console.log(a[0].id);
    return 0.0;
  }
}
```

`namespace Schema` はインスタンスを作らず、`struct ColumnDef<Value>` で列の値型を表す。`Schema.table` が列をテーブルに結び付ける。ここまでに接続も FFI も必要ない。

---

## 型の物語（チェイン 1 行ずつ）

以下では `{ id: int, name: string }` を `Row` と略す。同じ列を持つ `"posts"` とはテーブル名のリテラル型で区別する。

```nx
struct ColumnDefs<Row> {
  ...Row: ColumnDef<_>;
}

struct PgTable<Name, Row> {
  sqlIdentifier: Name;
  ...Row: Column<Name, _>;
}
```

`Schema.table` に渡す各 `ColumnDef<T>` から `Row` のフィールド型 `T` を逆推論する。`...Row` は名前と順序を保ち、`_` はフィールドごとの型に置き換わる。値側では `columns.mapFields` の式を検査する。`Column` に渡すのは `Name` なので `PgTable` の自己参照はない。

| 式 | 目標の型（コンパイラが一般規則で出す） |
|----|----------------------------------------|
| `Tables.users` とローカルの別名 `users` | `PgTable<"users", Row>` |
| `users.id` | `Column<"users", int>`（`column.nx` のブランド） |
| `this.pg` | `Pg` |
| `this.pg.from(users)` | `PgQuery<"users", Row>`（呼び出すたびに別の `object`） |
| `.select(users.id, users.name)` | `PgQuery<"users", Row>`（各引数が `Column<"users", ?>` に適合） |
| `.many()` 推論 | `List<{ id: int, name: string }>` |
| `let a: List<UserRow> = …many()` | 注釈 OK ⇔ 投影フィールドと `UserRow` が構造一致 |

- `Name` と `Row` は型パラメータ、`Column` はパッケージのジェネリック `struct`。同じ名前・行構造の別 DB のテーブルは区別できない。
- `?` は「任意の Value 型引数」（残余用ワイルドカード）。**組み込み型 `column` は使わない**。

---

## stdlib とランタイムの境界

接続とクエリ記述の正本は `naxus-compiler/stdlib/db/pg.nx` と `pg-query.nx`。空メソッド・abort・クラスを装った `native` で代用しない。

```nx
// stdlib/db/pg.nx
class Pg {
  private handle: native;
  constructor(private settings: PgSettings) {}
  connect() {
    if (this.handle == null) {
      this.handle = naxus_pg_connect(this.settings.conninfo());
    }
    return this.handle == null ? -1.0 : 0.0;
  }
  disconnect() {
    let result = naxus_pg_close(this.handle);
    this.handle = null;
    return result;
  }
  from<Name, Row>(table: PgTable<Name, Row>): PgQuery<Name, Row> {
    return new PgQuery<Name, Row> { pg: this, table: table, columns: "" };
  }
  query(sql: string) {
    return Json.decode(naxus_pg_ds_query_json(this.handle, sql));
  }
}

// stdlib/db/pg-query.nx
object PgQuery<Name, Row> {
  private pg: Pg;
  private table: PgTable<Name, Row>;
  private columns: string;
  select(...columns: Column<Name, ?>): PgQuery<Name, Row> {
    this.columns = columns.join(", ");
    return this;
  }
  many() {
    let sql = "SELECT " + this.columns + " FROM " + this.table.sqlIdentifier;
    return this.pg.query(sql);
  }
}
```

- **lifecycle** — `PgAdapter.open` は接続の成否を bootstrap に返す。`close` で解放する。
- **コンパイル時** — 最初はファクトリから列の指定を経て実行メソッドまでを、一つの式だけ対象とする。段数は固定しない。識別子の引用はパッケージの文字列式が行い、コンパイラは定数の連結と列名の結合で SQL を確定する。`PgQuery` は式の間だけ `Pg` 自体を借り、接続ハンドルを保持しない。`Pg.query` はこの式の実行にだけ使用する。
- **寿命** — ビルダーはコンパイル時に畳み込まれる。結果の `List` は独立した所有値で、式やローカルの寿命に応じて行・文字列も含めて自動解放する（[0032](../adr/compiler/0032-lexical-ownership-and-cleanup.md)）。
- **実行時** — C に渡すのは接続情報、接続ハンドル、SQL、トランザクション制御値のみ。クラスのレイアウトや行型は渡さない。
- 表層に **`PgConnection` 型は置かない**（[dbms 0001](../adr/dbms/0001-postgresql-libpq-connect.md)）。

## 接続モデル（`Connection` は分けない）

| 話題 | 方針 |
|------|------|
| **表層** | アプリは **`Pg` だけ**（`constructor(private pg: Pg)`、`this.pg.from(…)`）。 |
| **所有者** | **`Pg`** = DataSource 相当。プール後続も **`Pg` 1 本**で lifecycle。 |
| **複数 DB** | **`Pg` を DI で複数**注入。 |

---

## 層の分担

| 層 | 置き場 | 責務 |
|----|--------|------|
| スキーマ | `packages/naxus-db-orm/schema.nx` | `Schema.table`、`Schema.integer`、`Schema.text` |
| 列ブランド struct | `packages/naxus-db-orm/column.nx` | `Column<Name, Value>` |
| 接続・チェイン | `stdlib/db/pg.nx`, `pg-query.nx` | `class Pg`、`object PgQuery<Name, Row>` |
| トランザクション | `stdlib/db/transactional.nx` | `@Transactional`（compile-time；境界は床 txn FFI） |
| アプリ | `examples/pg/*` | `PgSettings` / `PgAdapter` / `*Service` / `UserRow` |
| SQL 実行 | `runtime/naxus_pg.c` 等 | libpq、**`naxus_pg_ds_query_json` + JSON**（ORM 成功経路） |
| スカラー SQL escape | `packages/naxus-db-orm/pg-ffi.nx` | `extern` のみ |

---

## 現在の実装と残る制約

- スキーマ専用の登録処理とテーブル・列の専用型は廃止した。モジュール定数から具体的な struct を作り、メソッド名は宣言から解決する。列の選択順に匿名行型を構成し、`List<UserRow>` とはフィールド名・型・順序を照合する。
- `namespace` は定数を作る `return new` に限る。ジェネリック `object` は実行時の値にはせず、ファクトリの戻りを同じ式で読む（[0035](../adr/compiler/0035-expression-generic-object.md)）。クエリ以外の任意のメソッドや、`new` したジェネリック object の保存は未対応。
- クエリの畳み込みは同じ式の定数評価で行い、呼び出しを固定の 3 段としては見ない。宣言の形を見てクエリだと判定する処理は持たない。行のデコードは投影された行型に対する `Json.decode` で、extern の `native` バッファを `string` にする変換はパッケージが宣言する。関数名はコンパイラにない。トランザクションの開始と終了はデコレータ定義が名指す依存とメソッドである。`PgAdapter` の起動と終了の固定名は残る。方針は [0027](../adr/compiler/0027-official-stack-third-party-route-a.md) を参照。

---

## `unsafe` / FFI

- **アプリ**（`PgService`）: `unsafe` 不要。Drizzle/Spring と同様、ドライバは見えない。
- **パッケージ / stdlib**: `extern function` + `Pg` が所有する `native` 接続ハンドル。
- **言語キーワード `unsafe`**: パッケージ作者が FFI を安全に包む段階で検討。ORM MVP の前条件ではない。

---

## リグレッション

- `mise run nx-pg` — `examples/pg/main.nx` のコンパイル。`mise run aot-pg` はテスト用 DB の `users` を初期化して実行する。
- `mise run build` 後の `mise exec -- target/debug/naxus compile examples/pg-http/main.nx` — スカラー SQL + HTTP（別経路）

---

## 関連 ADR

- [0025](../adr/compiler/0025-generics-monomorph-route-a-orm.md) — 路線 A、C1 は型エラー
- [0026](../adr/compiler/0026-tuples-orm-projection.md) — 匿名投影・`select` 仮引数
- [0027](../adr/compiler/0027-official-stack-third-party-route-a.md) — packages 正本
- [dbms 0003](../adr/dbms/0003-schema-catalog-query-builder.md) — パターンメモ
- [dbms 0002](../adr/dbms/0002-pg-request-transaction.md) — txn
