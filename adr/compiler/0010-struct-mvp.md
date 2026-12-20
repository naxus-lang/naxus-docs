# struct MVP（データ専用）

Status: Accepted

repos:

- naxus-compiler#194d3f4

**`struct`** をデータ専用のユーザー定義型として追加する。**フィールドのみ**（メソッド不可）。フィールド型は **`double` | `int` | `boolean` | `string`**（[0018](0018-int-boolean-primitives.md)）。**`field?: T`**（nullable・プリミティブのみ）は [0021](0021-nullable-struct-fields.md)。生成は **リテラル** `Point { x: 1.0, y: 2.0 }`、参照は **`p.field`**。

**`class`** は従来どおり **compile-time DI** と **メソッド**（振る舞い）。ctor は **クラス型依存のみ** — **struct を ctor に書くことはエラー**。

配置: struct インスタンスは **DI アリーナ外**（メソッド内 `let` のスタック `alloca`）。`string` フィールドは [`naxus_string_dup`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_rt.c) でローカルへ載せる方針は `let string` と揃える。

ファイル規約: **1 ファイル 1 トップレベル型**（`class` **または** `struct`）。kebab ファイル名 ↔ PascalCase 名は class と同じ検証。

メソッドへ struct を渡す構文・参照渡し: [0011](0011-struct-method-params-by-ref.md)。

スモーク: [`examples/struct/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/struct) + `mise run aot-struct`（`p.x² + p.y²` → **25**）。

組み込み **Kv**（[0009](0009-in-memory-kv-mvp.md)）は暫定。後続で std の `Map` と struct を土台に置き換えを検討する。