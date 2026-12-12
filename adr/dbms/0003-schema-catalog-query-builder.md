# Drizzle 型クエリ — パッケージ上のパターン（コンパイラ非仕様）

Status: Accepted

repos:

- naxus-compiler#pending

## 位置づけ

本 ADR は **Postgres アプリが `.nx` パッケージでどう書くか**のパターン記述である。**コンパイラ仕様ではない。**

- **`Pg` / `Table` / `Column` / `pgTable` はドメイン語**。コンパイラはこれらを識別・特判しない（[0025](../compiler/0025-generics-monomorph-route-a-orm.md)）。
- 型安全（未知の列・テーブルでコンパイルエラー）は **ジェネリクス単態化と通常の型検査**で達成する。Rust 側の「catalog」は **恒久手段にしない**。

## 推奨パターン（公式 `naxus-db-orm`）

| 層 | 内容 |
|----|------|
| スキーマ | モジュールでテーブルを定義し **export**（例: `let users = pgTable("users", { … })`）。実体はパッケージの API。 |
| 行 | アプリの **`struct UserRow { … }`**（任意）。`List<UserRow>` 注釈で投影と突き合わせ。 |
| クエリ形 | `pg.from(users).select(users.id, users.name).many()` — **可変長 `select`**（Drizzle 固定形）。 |
| 推論戻り | **`List<{ id: int, name: string }>`**（[0026](../compiler/0026-tuples-orm-projection.md)） |
| SQL | コンパイル時に確定（パッケージ＋FFI／生成コードの責務。[0025](../compiler/0025-generics-monomorph-route-a-orm.md) の **B**） |

## 別ドメインでの同型性

テーブル／列の名前を **`Header` / `Cell`** に変え、パッケージが `Query<Header>` と `select(...Column<Header, ?>)` を定義すれば、**コンパイラに追加知識なし**で同じ検証が効くべきである（路線 A の判定基準）。

## 床（I/O）

- libpq・DS・txn — [0001](0001-postgresql-libpq-connect.md) / [0002](0002-pg-request-transaction.md)。
- 多行取得の C 床（JSON 等）は **runtime**。どの SQL を送るかは表層パッケージ。

## 採用しないもの

- コンパイラ組み込みの **`table` / `column`**。
- コンパイラ内 **ORM catalog**（`pgTable` 専用 registrar、`sem/pg_*`）を正本とすること。
- デコレータ **`@Table`**（過去案・撤去済み）。

## 関連

- [設計: 目標アプリ API とコンパイラの役割](../../design/pg-orm-target-api.md) — 具体例・実装順
- [0016](../compiler/0016-compile-time-decorators.md)
- [0021](../compiler/0021-nullable-struct-fields.md)