# 診断は naxus-syntax のみ（parser 複製禁止）

Status: Accepted

repos:

- naxus-compiler#194d3f4
- naxus-lsp#d3c2525

**naxus-lsp** は Language Server プロセスとしてエディタと JSON-RPC で通信する。言語理解（パース・ロード・DI・意味解析）は **`naxus-syntax` を path / Git タグで依存**し、parser や診断ロジックを LSP 側に複製しない。

診断メッセージの正本はコンパイラと同じ `naxus-syntax`（`Diagnostic`、将来は file / line / column を段階的に埋める）。LSP はそれを `textDocument/publishDiagnostics` に写す。

**MVP**: 赤波線（診断）のみ。補完・定義ジャンプは後続。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。