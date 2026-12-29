# 言語の判定は SDK の解析器に集約する

Status: Accepted

repos:

- naxus-compiler#4435c83
- naxus-lsp#0cec59e

## M32.2.3 の決定

[#50](https://github.com/naxus-lang/naxus-docs/issues/50) と [#56](https://github.com/naxus-lang/naxus-docs/issues/56) の案 C で、従来の Rust クレートへの依存を終了します。Rust の LSP がエディタと通信し、同じ SDK の Naxus 解析器がロード、構文、DI、意味解析、補完と定義の解決を行います。LSP 内にパーサー、入口探索、個別のデコレーター判定を置きません。[SDK の選択と配信](0003-sdk-and-vsix.md)に従います。

CLI と共通のフロントエンドが返す宣言元のファイル、行、列、重大度を使います。1 始まりの Unicode スカラー位置を、該当する文書の本文から 0 始まりの UTF-16 位置に変換します。位置のない解析エラーは対象ファイルの先頭に表示します。

## M25 までの経緯

初版は赤波線（診断）のみ。[M16](../compiler/0063-value-layout.md) で offsetOf のフィールド補完を追加した。編集中の入力位置を UTF-16 から変換し、共有パーサに渡す。保存済みの宣言から具体型の候補を取得する。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。

[M17](../compiler/0064-lexical-references.md) では、借用の競合位置を診断し、開始位置があればメッセージに含める。型注釈のコロンで Ref・MutRef・Ptr を提示する。ドット入力時は共有パーサが型付き参照引数・単純なローカル借用の参照元を特定し、保存済みの宣言からフィールド名を取得する。未保存の型定義や任意の式の型推論までは扱わない。

[ADR 0065](../compiler/0065-nll-reference-returns-and-views.md) の最後の使用と参照返却の診断も共有する。view の型付き引数と new で構築したローカルのフィールドを補完する。


M25.3（naxus-compiler#2429de5、naxus-lsp#45ba3e8）では [ADR 0080](../compiler/0080-hierarchical-manifest.md) のマニフェスト探索、entry、パス別名と [ADR 0081](../compiler/0081-application-tests.md) のテスト用エントリを CLI と共有する。
テストの意味解析には保存済みのファイルを使う。VS Code 拡張から naxus.toml の変更通知を受け、開いているソースの診断を更新する。
