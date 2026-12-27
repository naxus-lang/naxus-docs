# ジェネリクス（単態化）— 路線 A と ORM

Status: Accepted

repos:

- naxus-compiler#pending

## 背景

- Drizzle / Prisma 風 ORM は **路線 A** — **頭脳は `.nx` パッケージ**（例: `packages/naxus-db-orm`）。`Pg` / `Table` / `Column` は **Postgres ドメインの普通の型名**であり、コンパイラが予約・特判する概念ではない（`Header` / `Row` に名前を替えても同じ仕組みで書ける）。
- コンパイラが提供するのは **一般言語機能**だけ。ORM 専用の `sem/pg_*`、`TableHandle`、`ColumnBrand`、組み込み `table`/`column`、チェイン AST 特化は **持たない・残さない**（移行期実装は撤去対象）。
- 恒久 **Rust compile-time plugin** は約束しない（bootstrap host は Rust）。
- **C2**（DB 実体との突合）は後回し。

## 決定（言語・コンパイラ）

| 項目 | 内容 |
|------|------|
| MVP | **struct の型パラメータ** `struct Box<T> { … }` + コンパイル時 **単態化** |
| 名前 | 単態化名は `Base_Arg1_Arg2`（例: `Box_Point`） |
| 束縛 | trait / upper bound **なし**（第一版） |
| **クエリの型パラメータ** | `object Query<Name, Row>` と `from<Name, Row>` で名前のリテラル型と行型を伝播する（[0031](0031-struct-field-expansion.md)）。 |
| 可変長仮引数 | メソッド `...args` — 残余引数の型は **宣言されたジェネリクス型**で検査 |
| タプル / 匿名 struct | 投影戻り・注釈互換 — [0026](0026-tuples-orm-projection.md) |

## ORM に求める性質（パッケージ側の責務）

コンパイラはドメインを知らない。次は **`.nx` + 上記一般機能**で満たす（例示名は Postgres 向け）。

| 性質 | 意味 |
|------|------|
| **A** | 戻り・引数の型はコンパイル時に決まる（ジェネリクス単態化・推論） |
| **B** | 実行する SQL 文字列はコンパイル時に決まる（パッケージの定数・生成コード・将来の compile-time `.nx`） |
| **C1** | 存在しない列・テーブル参照は **型エラー**（スキーマ型と `select` の引数型が合わない） |

**C1 はコンパイラ内 catalog ではない。** `users.id` が通るのは、パッケージが定義した **`Users` 型（単態化済み）**に `id` フィールドがあるから。

## コンパイラ非交渉（ORM）

- 識別子 **`Pg` / `PgQuery` / `Table` / `Column` / `Schema.table`** を Rust で検索・分岐しない。
- **`from` / `select` / `many`** のメソッド名やチェイン形状を硬い契約にしない（パッケージがメソッドを定義するだけ）。
- ドメイン専用 `ValType` 列挙を増やさない。

## Native のスキーマ列挙と型生成

[共通スキーマ](../../packages/orm.md#共通スキーマから行型を作る)では標準パッケージが列の宣言から通常の構造体とメソッドを出力します。既定値や生成列は DB ごとの規則を持つため、この変換を型検査器に組み込みません。開発時に明示的な生成工程が必要です。コンパイラは生成された型名やフィールドを一般のプログラムと同じ規則で扱います。

## 関連

- [0027](0027-official-stack-third-party-route-a.md)
- [0026](0026-tuples-orm-projection.md)
- [dbms 0003](../dbms/0003-schema-catalog-query-builder.md) — アプリ／パッケージの Drizzle 型パターン（コンパイラ仕様ではない）
- [0016](0016-compile-time-decorators.md)
- [0010](0010-struct-mvp.md)