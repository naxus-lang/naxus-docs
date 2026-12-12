# 公式スタックの Third-party 化 — 路線 A（ORM + HTTP + txn）

Status: Accepted

repos:

- naxus-compiler#pending
- naxus-docs#pending

## 背景

- [0025](0025-generics-monomorph-route-a-orm.md) — ORM は **パッケージの型**だけ。コンパイラは **ジェネリクス・型検査・一般 codegen**。
- **HTTP**（`@Get`）・**txn**（`@Transactional`）も同じ: 見た目は import する `.nx`、コンパイラにドメイン名を残さない。

## 決定

| 領域 | 正本（`.nx` パッケージ） | コンパイラから **撤去する**もの（目標） |
|------|---------------------------|----------------------------------------|
| **ORM** | `packages/naxus-db-orm` と `stdlib/db` | クエリの形に依存する `sem/pg_query` と SQL 生成。専用のテーブル・列型とスキーマ登録は [0031](0031-struct-field-expansion.md) で廃止 |
| **HTTP** | 将来 `packages/naxus-http` | `sem/decorators/http.rs` のルート直書き特化（段階的） |
| **txn** | 将来 ORM / txn パッケージの `@Transactional` | `transactional.rs` の `Pg` 直結（段階的） |

**共通原則**

1. **Third-party 配布** — `.nx` + 必要な C runtime を import。専用 `naxus` ビルド不要。
2. **compiler core** — **`Pg` / `Table` / `Column` を含む任意のドメイン識別子を Rust が知らない。** 残す: parse、型、単態化、struct/class、List、extern FFI、汎用デコレータ骨格（[0016](0016-compile-time-decorators.md)）。
3. **bootstrap** — 移行期の Rust は **暫定**と明記し、公式の意味は常に packages / stdlib の `.nx`。
4. **恒久 plugin ABI** — 約束しない。

## 非交渉（ORM）

[0025](0025-generics-monomorph-route-a-orm.md) の **A / B / C1** は **パッケージ＋言語機能**で満たす。**コンパイラ catalog は非交渉の対象外（やらない）。**

## 実施順（推奨）

| 順 | 内容 |
|----|------|
| 1 | [0030](0030-class-struct-object-namespace.md) の `namespace` と `object`、メソッドの型引数、可変長 `select` が一般機能で動く |
| 2 | `sem/pg_*` 撤去 → `aot-pg` をパッケージ型だけで維持 |
| 3 | HTTP / txn の host 特化を同様に縮小 |

リグレッション: `mise run aot-pg` / `aot-http`。

## 関連

- [0015](0015-http-surface-map-builtin.md)
- [0017](0017-http-route-decorators.md)
- [0016](0016-compile-time-decorators.md)
- [dbms 0003](../dbms/0003-schema-catalog-query-builder.md)