# nullable フィールド（`field?: T`）

Status: Accepted

repos:

- naxus-compiler#6aaa55c
- naxus-compiler#62e18be
- naxus-lsp#1e69b66

## 構文

```nx
struct User {
  id: int;
  nickname?: string;
}
```

- **`?` は optional 型ではなく nullable**（値があるか / `null`）。
- 言語に **`undefined` はない**。`null` リテラルのみ。
- **非 nullable フィールド**は初期値がない場合に struct リテラルで必須です。

[#149 の初期値の設計](https://github.com/naxus-lang/naxus-docs/issues/149)では、JSON を struct に変換するときも、欠けているキーだけを宣言した初期値で補います。初期値のない nullable 項目を省略すると null、初期値のない必須項目を省略するとエラーです。明示された null は nullable 項目だけが受け取れます。0、false、空文字、空の一覧はそのまま保持し、型の違う値は拒否します。HTTP の `@Required()` は初期値を適用する前にキーの存在を検査します。部分更新で省略された項目は変更しません。

[M32 の構造体の初期化](../../language/syntax.md#m32-の構造体の初期化)では、`?` 付きのフィールドを省略すると明示した `null` と同じ値になります。現行の開発 SDK ではこの規則の実装が未完了です。

## M25.1 の再代入

nullable フィールドを読み取ってローカル変数を初期化できる。nullable 型のローカル変数への再代入は、文でも式の内部でも共有の意味解析で拒否する。別の値を使う場合は新しいローカル変数を宣言する。フィールドの初期化、null との比較、非 nullable 型の再代入は従来どおりとする。

M24 では同じ nullable 型の再代入が検査を通過し、IR 生成時に失敗した。正式対応時には null の状態と所有権の更新を含むコード生成を用意し、CLI と LSP の回帰例を同時に変更する。

## JSON 正規化（`sem/json.rs`）

ルート body は **`{ ... }` のオブジェクトのみ**（キーは JSON 上常に string）。**`List` / `Map` フィールド**の JSON 規則は [0023](0023-json-collections-and-db-updates.md)。

API（コンパイラ共有・HTTP body 正本）:

- `parse_json_object` — 厳密オブジェクトパース（未知・ネストオブジェクト値はエラー）
- `coerce_json_object_to_struct` / `parse_json_body_for_struct` — struct 宣言どおりに正規化

`Json.decode` は HTTP body 等から呼ぶ（規則の正本は依然 `sem/json.rs`）。**`string?` の `""` → null** は DB で NULL に揃えたい optional 文字列向け（空と未設定を同じ意味にする）。

| 状況 | `string?` | `int?` / `boolean?` / `double?` |
|------|-----------|----------------------------------|
| キー無し | **null** | **null** |
| JSON `null` | **null** | **null** |
| `""` | **null** | **エラー** |
| 型不一致（例: `int?` に `"1"`） | — | **エラー** |

- struct 定義に**無いキー** → **エラー**（未知プロパティ禁止）。
- 非 nullable フィールドに欠損・null・`""`（string）→ **エラー**。

## 実装メモ

- LLVM: `string?` は `ptr`（null pointer）。その他は `{ i8 present, T }`。
- MVP: **nullable フィールドの読み取り**は `string?` のみ（`== null` 含む）。数値 nullable の読み取りは後続。

## 関連

- [0018](0018-int-boolean-primitives.md) — 内側の `T`
- [0010](0010-struct-mvp.md) — struct 本体
- [0023](0023-json-collections-and-db-updates.md) — `List?` / `Map?` と `[]` / `{}`
