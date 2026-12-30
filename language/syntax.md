# 構文と宣言

import の後に関数型の別名、次に宣言を置きます。定数は namespace にまとめます。位置による分解は `let [a, b] = ...`、名前による分解は `let { users, articles } = ...` です。組み込み Tuple は廃止されています。[列挙型と分岐](enums.md)も参照してください。

[ADR 0030](../adr/compiler/0030-class-struct-object-namespace.md) · [ADR 0037](../adr/compiler/0037-namespace-constants.md) · [ADR 0073](../adr/compiler/0073-lexical-functions-and-async.md)

## 通常の引数で画面やサービスを渡す

DI が生成した実体を、そのまま別の class の同期メソッドへ渡せます。次の例では各宣言を別のファイルに置き、参照する宣言を import します。

```naxus
interface Editable {
  clean(): boolean;
}

class BasePage {
  clean(): boolean { return true; }
}

class Security extends BasePage implements Editable {
  override clean(): boolean { return false; }
}

class Inspector {
  check(page: Editable): boolean {
    let same = page;
    return same.clean();
  }
}
```

`Security` を `check` に渡すと、画面の実体にある `Security.clean()` が呼ばれ、結果は `false` です。引数を `page: BasePage` と宣言した場合も同じです。派生から基底への変換はできます。基底から派生へ戻したり、interface から特定の実装へ戻したりはできません。

class は基底を一つ指定でき、複数の interface を実装できます。interface にはメソッドだけを宣言し、`interface Editable extends Readable, Writable` のように複数の interface を継承できます。`implements Editable` を明記した class とその派生は、`Readable` と `Writable` としても渡せます。同じ形のメソッドを持つだけでは適合しません。

基底から継承した公開メソッドはそのまま実装として使えます。上書きするときには `override` が必要です。同名の要求と上書きでは引数の型・順序と戻り値をそろえます。引数名は変更できます。`private` は宣言元の内部、`protected` はその class と派生の内部で使います。基底の処理を実行したい箇所に `super.clean()` と書きます。

引数として受け取った実体は、呼び出し中だけ別の同期メソッドに渡せます。保存、返却、破棄、非同期処理への持ち出しはできません。interface は class の通常メソッドの引数に使います。コンストラクターでの注入と object による実装はできません。[所有と寿命](ownership.md)も参照してください。

## M32 の構造体の初期化

M32.1.1 で決定した規則です。開発 SDK では、次の初期化を Native と JS の両方で使えます。サービスのメソッド引数では、呼び出し側が構造体を直接 import していなくても、引数の宣言から型が一意に決まれば波括弧だけで初期化できます。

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

- `width` のように `?` と既定値がどちらもない項目は必須です。既定値を宣言した項目を省略すると、その値で初期化します。既定値のない [`?` 付きの項目](../adr/compiler/0021-nullable-struct-fields.md)を省略すると `null` になります。宣言に `= null` を書く必要はありません。明示した `0`、`false`、空文字はそのまま保持します。
- 変数の型注釈や引数の型などから具体的な構造体が一意に決まれば、`new SizeOptions` を省略できます。例えば [`DesktopHost.open({ minWidth: 800 })`](../packages/desktop.md#windowoptions) の引数は `WindowOptions` です。一方、`let value = { width: 1200 };` だけでは型が決まらず、コンパイルエラーです。項目名から型を検索しません。
- どちらの記法でも、必須項目の不足、未知の項目、重複、型違いはコンパイルエラーです。可視性、所有権、借用にも同じ規則を適用します。

構造体の生成時に `@Min` などの値の検証は自動実行しません。例えば `minWidth: 0` は整数として保持され、ウィンドウの寸法として有効かどうかは `DesktopHost` が検査します。

HTTP 入力の `@Required()` は構造体への変換前にキーの存在を検査します。キーがあって値が `null` の場合、受け取れるかどうかは項目の型で決まります。部分更新で未指定と明示の `null` を区別する場合は、入力を受け取った時点でキーの有無を確認します。この初期化規則で既存の [JSON 正規化](../adr/compiler/0021-nullable-struct-fields.md)は変更しません。
