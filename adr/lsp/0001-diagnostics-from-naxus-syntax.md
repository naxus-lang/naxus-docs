# 診断は naxus-syntax のみ（parser 複製禁止）

Status: Accepted

repos:

- naxus-compiler#4435c83
- naxus-lsp#0cec59e

**naxus-lsp** は Language Server プロセスとしてエディタと JSON-RPC で通信する。言語理解（パース・ロード・DI・意味解析）は **`naxus-syntax` を path / Git タグで依存**し、parser や診断ロジックを LSP 側に複製しない。

診断メッセージの正本はコンパイラと同じ `naxus-syntax`（`Diagnostic` と `analyze_file`）。LSP はそれを `textDocument/publishDiagnostics` に写す。

CLI と共通のフロントエンドが返す宣言元のファイル、行、列、重大度を使う。行・列は 1 始まりで、列は Unicode スカラー単位。LSP への変換時に、該当行の文字列から 0 始まりの UTF-16 単位の列を求める。位置のない診断はプロジェクトの main.nx の先頭を使う。

初版は赤波線（診断）のみ。[M16](../compiler/0063-value-layout.md) で offsetOf のフィールド補完を追加した。編集中の入力位置を UTF-16 から変換し、共有パーサに渡す。保存済みの宣言から具体型の候補を取得する。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。

[M17](../compiler/0064-lexical-references.md) では、借用の競合位置を診断し、開始位置があればメッセージに含める。型注釈のコロンで Ref・MutRef・Ptr を提示する。ドット入力時は共有パーサが型付き参照引数・単純なローカル借用の参照元を特定し、保存済みの宣言からフィールド名を取得する。未保存の型定義や任意の式の型推論までは扱わない。

[ADR 0065](../compiler/0065-nll-reference-returns-and-views.md) の最後の使用と参照返却の診断も共有する。view の型付き引数と new で構築したローカルのフィールドを補完する。


M25.3（naxus-compiler#2429de5、naxus-lsp#45ba3e8）では [ADR 0080](../compiler/0080-hierarchical-manifest.md) のマニフェスト探索、entry、パス別名と [ADR 0081](../compiler/0081-application-tests.md) のテスト用エントリを CLI と共有する。
テストの意味解析には保存済みのファイルを使う。VS Code 拡張から naxus.toml の変更通知を受け、開いているソースの診断を更新する。
