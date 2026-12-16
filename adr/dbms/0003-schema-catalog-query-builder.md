# Drizzle 型クエリ — パッケージ上のパターン（コンパイラ非仕様）

Status: Accepted

repos:

- naxus-compiler#pending

## 位置づけ

本 ADR は **Postgres アプリが `.nx` パッケージでどう書くか**のパターン記述である。**コンパイラ仕様ではない。**

- **`Pg` / `Table` / `Column` / `Schema.table` はドメイン語**。コンパイラはこれらを識別・特判しない（[0025](../compiler/0025-generics-monomorph-route-a-orm.md)）。
- 型安全（未知の列・テーブルでコンパイルエラー）は **ジェネリクス単態化と通常の型検査**で達成する。Rust 側の「catalog」は **恒久手段にしない**。

## 推奨パターン（公式 `naxus-db-orm`）

| 層 | 内容 |
|----|------|
| スキーマ | `namespace Schema` を import し、`namespace Tables` 内で `const users = Schema.table("users", { id: Schema.integer(), name: Schema.text() });` と宣言する。利用側で Tables を import し、`Tables.users` またはブロック内の `let users = Tables.users;` を使う。 |
| 行 | アプリの **`struct UserRow { … }`**（任意）。`List<UserRow>` 注釈で投影と突き合わせ。 |
| クエリ形 | `pg.from(users).select(users.id, users.name).many()` — `class Pg` が `from` ごとに `object PgQuery<Name, Row>` を生成する（[0031](../compiler/0031-struct-field-expansion.md)）。 |
| 推論戻り | **`List<{ id: int, name: string }>`**（[0026](../compiler/0026-tuples-orm-projection.md)） |
| SQL | コンパイル時に確定（パッケージ＋FFI／生成コードの責務。[0025](../compiler/0025-generics-monomorph-route-a-orm.md) の **B**） |

## 別ドメインでの同型性

テーブル／列の型名を **`Header` / `Cell`** に変え、パッケージが `Header<Name, Row>` と `select(...columns: Cell<Name, ?>)` を定義すれば、**コンパイラに追加知識なし**で同じ検証が効くべきである（路線 A の判定基準）。

## 床（I/O）

- libpq・DS・txn — [0001](0001-postgresql-libpq-connect.md) / [0002](0002-pg-request-transaction.md)。
- SQL と多行取得の変換は [パッケージでの libpq 直接呼び出し](0004-direct-libpq.md)で扱う。

## 採用しないもの

- コンパイラ組み込みの **`table` / `column`**。
- コンパイラ内 **ORM catalog**（`pgTable` 専用 registrar、`sem/pg_*`）を正本とすること。
- デコレータ **`@Table`**（過去案・撤去済み）。

## 関連

- [設計: 目標アプリ API とコンパイラの役割](../../design/pg-orm-target-api.md) — 具体例・実装順
- [0016](../compiler/0016-compile-time-decorators.md)
- [0021](../compiler/0021-nullable-struct-fields.md)