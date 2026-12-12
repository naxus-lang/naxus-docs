# Postgres ORM — 目標アプリ API とコンパイラの役割

Status: **設計メモ**（実装の北極星）。コンパイラ仕様は [adr/compiler/0025](../adr/compiler/0025-generics-monomorph-route-a-orm.md) / [0026](../adr/compiler/0026-tuples-orm-projection.md)。アプリの書き方パターンは [adr/dbms/0003](../adr/dbms/0003-schema-catalog-query-builder.md)。

repos（目標記述の正本）:

- naxus-compiler `examples/pg/`、`stdlib/db/`、`packages/naxus-db-orm/`

## 進め方（方針）

1. **先にアプリ層** — Spring Boot（サービス + `@Transactional`）、Drizzle（`from` / `select` / `many`）、Nest（DI・lifecycle）を参考に、**`.nx` の見た目と型の物語**を `examples` + パッケージで固定する。
2. **後からコンパイラ** — その物語を **`Pg` 特化なし**の一般機能（class ジェネリクス、型検査、匿名投影）で実現する。移行期の `sem/pg_*` は **撤去対象**。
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

正本イメージ: `examples/pg/pg-service.nx`（型注釈は下記 **目標** に寄せる）。

```nx
// schema/users.nx — パッケージ API
import { pgTable, integer, text } from 'packages/naxus-db-orm/schema-ffi.nx';
let users = pgTable("users", { id: integer(), name: text() });

// user-row.nx — アプリ側行型（任意・手書き）
struct UserRow { id: int; name: string; }

// pg-service.nx
import { Pg } from 'stdlib/db/pg.nx';
import { Transactional } from 'stdlib/db/transactional';
import { users } from './schema/users.nx';
import { UserRow } from './user-row.nx';

class PgService {
  constructor(private pg: Pg) {}

  @Transactional()
  probe() {
    let a: List<UserRow> = this.pg.from(users).select(users.id, users.name).many();
    let b = this.pg.from(users).select(users.id, users.name).many();
    console.log(a[0].id);
    return 0.0;
  }
}
```

**`pg-query.nx:2` だけでは足りない。** 上記はスキーマ export・`Pg.from`・`Column` 型・サービス注釈・床 FFI の **セット**。

---

## 型の物語（チェイン 1 行ずつ）

記法: `users` は `pgTable` が export する **テーブルハンドル**（実行時値 + コンパイル時 **型 `Users`** 相当。実装では記述子 struct 名と一致させる想定）。

| 式 | 目標の型（コンパイラが一般規則で出す） |
|----|----------------------------------------|
| `users` | テーブルハンドル型（例: struct `users` または alias `Users`） |
| `users.id` | `Column<Users, int>`（`column.nx` のブランド） |
| `this.pg` | `Pg` |
| `this.pg.from(users)` | `PgQuery<Users>`（**class 型引数を単態化**） |
| `.select(users.id, users.name)` | `PgQuery<Users>`（各引数が `Column<Users, ?>` に assignable） |
| `.many()` 推論 | `List<{ id: int, name: string }>` |
| `let a: List<UserRow> = …many()` | 注釈 OK ⇔ 投影フィールドと `UserRow` が構造一致 |

`select` の表面宣言（パッケージ／stdlib）:

```nx
class PgQuery<Table> {
  private columns: string;
  select(...col: Column<Table, ?>): PgQuery<Table> {
    this.columns = col.join(", ");
    return this;
  }
  many() { … }
}
```

- `Table` / `Column` は **ジェネリクス型パラメータ**。コンパイラは識別子 `Pg` / `PgQuery` を特判しない。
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
  from(table: table): PgQuery {
    return new PgQuery { handle: this.handle, table: table };
  }
}

// stdlib/db/pg-query.nx — 1 ファイル 1 クラス
class PgQuery<Table> {
  private handle: native;
  private table: table;
  private columns: string;
  select(...columns: Column<Table, ?>): PgQuery<Table> {
    this.columns = columns.join(", ");
    return this;
  }
  many() {
    let sql = "SELECT " + this.columns + " FROM " + this.table.sqlIdentifier;
    return Json.decode(naxus_pg_ds_query_json(this.handle, sql));
  }
}
```

- **lifecycle** — `PgAdapter.open` は接続の成否を bootstrap に返す。`close` で解放する。
- **コンパイル時** — 現在は `from` → `select` → `many` の 1 式だけを対象とする。列とテーブルの識別子を引用し、`.nx` の文字列式から SQL を確定する。クエリの状態は式ごとに独立し、DI で共有しない。この制限付き評価は一般的な class 生成やジェネリクスの実装ではない。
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
| スキーマ | `packages/naxus-db-orm` | `pgTable`、列ビルダー、export ハンドル |
| 列ブランド struct | `packages/naxus-db-orm/column.nx` | `Column<Table, Value>` |
| 接続・チェイン class | `stdlib/db/pg.nx`, `pg-query.nx` | `Pg`, `PgQuery<Table>`（見た目の正本） |
| トランザクション | `stdlib/db/transactional.nx` | `@Transactional`（compile-time；境界は床 txn FFI） |
| アプリ | `examples/pg/*` | `PgSettings` / `PgAdapter` / `*Service` / `UserRow` |
| SQL 実行 | `runtime/naxus_pg.c` 等 | libpq、**`naxus_pg_ds_query_json` + JSON**（ORM 成功経路） |
| スカラー SQL escape | `packages/naxus-db-orm/pg-ffi.nx` | `extern` のみ |

---

## コンパイラが足す一般機能（順序）

| 順 | 機能 | 満たすアプリ要件 |
|----|------|------------------|
| 1 | **class 型パラメータの単態化** | `PgQuery<Users>`、メソッド戻り・チェインの伝播 |
| 2 | **メソッド仮引数のジェネリクス解釈** | `Column<Table, ?>` を文字列特判せず `Column<Users, int>` 等に |
| 3 | **テーブルハンドル struct のフィールド型** | `users.id` → `Column<Users, int>`（**catalog 特化に依存しない**） |
| 4 | **匿名 struct + `List` 投影戻り** | `many()` 推論、`List<UserRow>` 構造一致 |
| 5 | **SQL 定数・畳み込み** | パッケージ／`extern`／将来 compile-time `.nx`（**B**）。Rust の `from.select.many` AST 特化は **やめる** |

## コンパイラが持たないもの（非交渉）

- 識別子 `Pg` / `PgQuery` / `pgTable` の Rust 分岐
- `ValType::TableHandle` / `ColumnBrand` / 組み込み `table`・`column`
- `sem/pg_*` を恒久 API にすること

移行期: 現行 `78242f3` は `register_pg_tables` + `plan_pg_many_call` で **目標 API に先行して通している**。上表の 1〜3 が効いたら削除する。

---

## `unsafe` / FFI

- **アプリ**（`PgService`）: `unsafe` 不要。Drizzle/Spring と同様、ドライバは見えない。
- **パッケージ / stdlib**: `extern function` + `Pg` が所有する `native` 接続ハンドル。
- **言語キーワード `unsafe`**: パッケージ作者が FFI を安全に包む段階で検討。ORM MVP の前条件ではない。

---

## リグレッション

- `mise run aot-pg` — `examples/pg/main.nx`
- `mise run aot-pg-http` — スカラー SQL + HTTP（別経路）

---

## 関連 ADR

- [0025](../adr/compiler/0025-generics-monomorph-route-a-orm.md) — 路線 A、C1 は型エラー
- [0026](../adr/compiler/0026-tuples-orm-projection.md) — 匿名投影・`select` 仮引数
- [0027](../adr/compiler/0027-official-stack-third-party-route-a.md) — packages 正本
- [dbms 0003](../adr/dbms/0003-schema-catalog-query-builder.md) — パターンメモ
- [dbms 0002](../adr/dbms/0002-pg-request-transaction.md) — txn