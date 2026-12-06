# main.nx エントリとファイル布局

Status: Accepted

repos:

- naxus-compiler#6745cec

- **エントリファイル名は常に `main.nx`**。コンパイルコマンドの入力も `main.nx` を指す。
- **エントリのクラス名は常に `App`**。起動メソッドは **`run()`** 必須。
- **1 ファイル 1 クラス**。ファイル名は **kebab-case**（例: `sum-service.nx`）、クラス名は **PascalCase**（`SumService`）。コンパイラが stem ↔ クラス名を検証する。
- **依存ファイルは `import { SumService } from './sum-service.nx';` で明示**。import の推移閉包だけを読み込む。ctor に型があるのに import が無い場合は、診断で import 行を案内する。

`kebab` ↔ Pascal の変換規則は [`design/GLOSSARY.md`](../../design/GLOSSARY.md) の用語を参照。