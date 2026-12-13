# 診断は naxus-syntax のみ（parser 複製禁止）

Status: Accepted

repos:

- naxus-compiler#pending（9c60cd0 ベース）
- naxus-lsp#pending（d147639 ベース）

**naxus-lsp** は Language Server プロセスとしてエディタと JSON-RPC で通信する。言語理解（パース・ロード・DI・意味解析）は **`naxus-syntax` を path / Git タグで依存**し、parser や診断ロジックを LSP 側に複製しない。

診断メッセージの正本はコンパイラと同じ `naxus-syntax`（`Diagnostic` と `analyze_file`）。LSP はそれを `textDocument/publishDiagnostics` に写す。

CLI と共通のフロントエンドが返す宣言元のファイル、行、列、重大度を使う。行・列は 1 始まりで、列は Unicode スカラー単位。LSP への変換時に、該当行の文字列から 0 始まりの UTF-16 単位の列を求める。位置のない診断はプロジェクトの main.nx の先頭を使う。

**MVP**: 赤波線（診断）のみ。補完・定義ジャンプは後続。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。