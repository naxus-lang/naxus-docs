# 診断は naxus-syntax のみ（parser 複製禁止）

Status: Accepted

repos:

- naxus-compiler#798dcc7
- naxus-lsp#0095dc4

**naxus-lsp** は Language Server プロセスとしてエディタと JSON-RPC で通信する。言語理解（パース・ロード・DI・意味解析）は **`naxus-syntax` を path / Git タグで依存**し、parser や診断ロジックを LSP 側に複製しない。

診断メッセージの正本はコンパイラと同じ `naxus-syntax`（`Diagnostic` と `analyze_file`）。LSP はそれを `textDocument/publishDiagnostics` に写す。

CLI と共通のフロントエンドが返す宣言元のファイル、行、列、重大度を使う。行・列は 1 始まりで、列は Unicode スカラー単位。LSP への変換時に、該当行の文字列から 0 始まりの UTF-16 単位の列を求める。位置のない診断はプロジェクトの main.nx の先頭を使う。

初版は赤波線（診断）のみ。[M16](../compiler/0063-value-layout.md) で offsetOf のフィールド補完を追加した。編集中の入力位置を UTF-16 から変換し、共有パーサに渡す。保存済みの宣言から具体型の候補を取得する。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。
