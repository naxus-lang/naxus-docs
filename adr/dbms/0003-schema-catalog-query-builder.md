# Drizzle 型スキーマ — `@Table` とクエリビルダー

Status: Accepted

repos:

- naxus-compiler#24fa807

## 方針

- **B（スキーマを .nx に書く）** を正本とする。Typed SQL だけを先にする **C** はスコープ外。
- **`@Table("users")` + `struct UsersRow { … }`** が catalog の正本。ユーザーは **`users` / `users.id` を手書きしない**（compile-time handler が合成）。
- クエリ: `pg.from(users).select([users.id, users.name]).many()`（**MVP は配列 1 引数**）。
- **投影ごとに別 SQL**（例: `SELECT id, name FROM users`）。戻りは **`List<合成投影 struct>`**；全列と一致するときだけ **`List<UsersRow>`**。
- **`@Table` 無し**では `users` / `users.id` は使えない。同一 SQL テーブルに `@Table` 二重は **エラー**。
- 第三方的拡張は [0016](../compiler/0016-compile-time-decorators.md) の **registry**（`@Table` と同契約の ColumnRef + `parse_projection_args`）を想定。

## `@Table`

- 定義: `stdlib/db/table.nx` の `@decorator()` class `Table`（`tableName: string`）。
- 適用: **struct 直前**のみ（0016 の struct デコレータ例外として `@Table` のみ）。
- handler: `TableCatalog` に SQL 名・行 struct 名・列を登録し、**合成ハンドル** `users`（`@Table` 引数と同じ識別子）を export。

## 戻り型

| `select` | 戻り（`many()`） |
|----------|------------------|
| 列の真部分集合 | `List<UsersRow_sel_…>`（合成 struct） |
| catalog 全列と一致 | `List<UsersRow>` |

将来 `let x: List<T> =` を足すとき、**T のフィールド集合が投影と一致**することのみ許可（`List<UsersRow>` に部分投影を代入するのは NG）。

## ランタイム

- `naxus_pg_ds_query_json` — 多行を JSON 配列文字列で返す。
- codegen が投影 struct 用の **List 詰め**を生成する。

## 関連

- [0001](0001-postgresql-libpq-connect.md) — libpq
- [0002](0002-pg-request-transaction.md) — txn
- [0016](../compiler/0016-compile-time-decorators.md) — デコレータ基盤
- [0021](../compiler/0021-nullable-struct-fields.md) — nullable 列