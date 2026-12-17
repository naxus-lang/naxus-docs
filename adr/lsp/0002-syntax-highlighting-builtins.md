# 構文ハイライト（組み込み・ジェネリック型）

Status: Accepted

repos:

- naxus-lsp#e1aaa5a
- naxus-lsp#0cec59e
- naxus-lsp#d8924f5

## 決定

VS Code 用 TextMate 文法（[`editors/vscode/syntaxes/naxus.tmLanguage.json`](https://github.com/naxus-lang/naxus-lsp/blob/main/editors/vscode/syntaxes/naxus.tmLanguage.json)）で次を色分けする:

| パターン | スコープ例 |
|----------|------------|
| `Future` / `Task` / `List` / `Map` / `Array` / `Slice` / `Ref` / `MutRef` / `Ptr` の直後 `<` | ジェネリック組み込み型 |
| `double` / `int` / `boolean` / `string` / `native` | プリミティブ |
| `sizeOf` / `alignOf` / `offsetOf` の直後 `<` | 型の配置を取得する組み込み関数 |
| `Task` / `Json` / `Http` / `Kv` / `console` | 組み込み（診断は naxus-syntax、[0001](0001-diagnostics-from-naxus-syntax.md)） |
| `async` / `await` / `type` / `class` / `struct` / `view` / `object` / `namespace` / `function` / `unsafe` / `mut` | 宣言・制御のキーワード |
| `'` または `"` で囲んだ文字列 | 文字列 |

**診断ロジックは LSP に複製しない**。struct フィールドの `List<string>` / `Map<string, V>` の妥当性は **`naxus-syntax` の `check`** が正本（[0023](../compiler/0023-json-collections-and-db-updates.md)）。

## 関連

- [compiler 0023](../compiler/0023-json-collections-and-db-updates.md) — JSON List / Map 規則
