# 構文と宣言

import の後に関数型の別名、次に宣言を置きます。定数は namespace にまとめます。位置による分解は `let [a, b] = ...`、名前による分解は `let { users, articles } = ...` です。組み込み Tuple は廃止されています。[列挙型と分岐](enums.md)も参照してください。

[ADR 0030](../adr/compiler/0030-class-struct-object-namespace.md) · [ADR 0037](../adr/compiler/0037-namespace-constants.md) · [ADR 0073](../adr/compiler/0073-lexical-functions-and-async.md)

## M32 の構造体の初期化

M32.1.1 で決定した規則です。現行 SDK には[未対応の操作](../issues/active/tooling/0006-application-targets.md#確認した事実と根拠)があります。

```typescript
struct SizeOptions {
    width: int;
    minWidth?: int;
}
```

次の三つの変数では、いずれも `width` が `1200`、`minWidth` が `null` になります。

```typescript
let first = new SizeOptions { width: 1200 };
let second: SizeOptions = { width: 1200 };
let third: SizeOptions = { width: 1200, minWidth: null };
```

- `width` のように `?` がない項目は必須です。[`?` 付きの項目](../adr/compiler/0021-nullable-struct-fields.md)を省略すると `null` になります。宣言に `= null` を書く必要はありません。明示した `0`、`false`、空文字はそのまま保持します。
- 変数の型注釈や引数の型などから具体的な構造体が一意に決まれば、`new SizeOptions` を省略できます。例えば [`DesktopHost.open({ minWidth: 800 })`](../packages/desktop.md#windowoptions) の引数は `WindowOptions` です。一方、`let value = { width: 1200 };` だけでは型が決まらず、コンパイルエラーです。項目名から型を検索しません。
- どちらの記法でも、必須項目の不足、未知の項目、重複、型違いはコンパイルエラーです。可視性、所有権、借用にも同じ規則を適用します。

構造体の生成時に `@Min` などの値の検証は自動実行しません。例えば `minWidth: 0` は整数として保持され、ウィンドウの寸法として有効かどうかは `DesktopHost` が検査します。

HTTP 入力の `@Required()` は構造体への変換前にキーの存在を検査します。キーがあって値が `null` の場合、受け取れるかどうかは項目の型で決まります。部分更新で未指定と明示の `null` を区別する場合は、入力を受け取った時点でキーの有無を確認します。この初期化規則で既存の [JSON 正規化](../adr/compiler/0021-nullable-struct-fields.md)は変更しません。
