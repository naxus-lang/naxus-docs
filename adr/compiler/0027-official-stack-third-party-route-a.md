# 公式スタックの Third-party 化 — 路線 A（ORM + HTTP + txn）

Status: Accepted

repos:

- naxus-compiler#86763ed
- naxus-docs#pending

## 背景

- [0025](0025-generics-monomorph-route-a-orm.md) — ORM は **パッケージの型**だけ。コンパイラは **ジェネリクス・型検査・一般 codegen**。
- **HTTP**（`@Get`）・**txn**（`@Transactional`）も同じ: 見た目は import する `.nx`、コンパイラにドメイン名を残さない。

## 決定

| 領域 | 正本（`.nx` パッケージ） | コンパイラから **撤去する**もの（目標） |
|------|---------------------------|----------------------------------------|
| **ORM** | `packages/naxus-db-orm` と `stdlib/db` | 宣言形を見てクエリだと判定する処理は撤去した。畳み込みは同じ式の定数評価。SQL の文言はパッケージの文字列式。専用のテーブル・列型とスキーマ登録は [0031](0031-struct-field-expansion.md) で廃止 |
| **HTTP** | `stdlib/http`（将来 `packages/naxus-http`） | ルート候補は定義 class の `describe()`、照合と未一致応答は .nx のルーターが決める。`Get` などの名前の登録は撤去した。合成 `handle` と `Http.serve` は残る |
| **txn** | `stdlib/db` の `@Transactional` | `compose` が入口に TransactionInterceptor を配置する。接続は [Lifecycle](0024-pg-datasource-lifecycle.md) の宣言に従って開始・終了する。旧 PgAdapter の自動起動は移行期間のみ維持する |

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
| 2 | 宣言形による畳み込みは撤去した。同じ式の定数評価で `aot-pg` のチェーンを維持する |
| 3 | HTTP の名前登録と txn の `Pg` 直結は撤去した。`PgAdapter` の起動・終了は未着手 |

リグレッション: `mise run aot-pg` / `aot-http`。

## 関連

- [0015](0015-http-surface-map-builtin.md)
- [0017](0017-http-route-decorators.md)
- [0016](0016-compile-time-decorators.md)
- [dbms 0003](../dbms/0003-schema-catalog-query-builder.md)