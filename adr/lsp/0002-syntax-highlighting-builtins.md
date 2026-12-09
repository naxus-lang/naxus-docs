# 構文ハイライト（組み込み・ジェネリック型）

Status: Accepted

repos:

- naxus-lsp#9da20c2

## 決定

VS Code 用 TextMate 文法（[`editors/vscode/syntaxes/naxus.tmLanguage.json`](https://github.com/naxus-lang/naxus-lsp/blob/main/editors/vscode/syntaxes/naxus.tmLanguage.json)）で次を色分けする:

| パターン | スコープ例 |
|----------|------------|
| `List` / `Map` の直後 `<` | ジェネリック組み込み型 |
| `double` / `int` / `boolean` / `string` / `native` | プリミティブ |
| `Json` / `Http` / `Kv` / `console` | 組み込み（診断は naxus-syntax、[0001](0001-diagnostics-from-naxus-syntax.md)） |

**診断ロジックは LSP に複製しない**。struct フィールドの `List<string>` / `Map<string, V>` の妥当性は **`naxus-syntax` の `check`** が正本（[0023](../compiler/0023-json-collections-and-db-updates.md)）。

## 関連

- [compiler 0023](../compiler/0023-json-collections-and-db-updates.md) — JSON List / Map 規則