# 意味解析は naxus-syntax、codegen は IR のみ

Status: Accepted

repos:

- naxus-compiler#ad32438

`load_program` と compile-time `resolve` のあと、**意味解析（`check`）は `naxus-syntax` で行う**。未定義変数・メソッド解決・組み込み `console.log` の形・二項演算子など、言語ルールに属するエラーはここで報える。

**`naxus` 本体（`codegen`）は検証済みプログラムからテキスト LLVM IR を出すだけ**とする。`naxus compile` は `load → resolve → check → emit` の順。

`naxus check <main.nx>` と `naxus compile` は `analyze_file` で同じプログラムを検査する。前者はファイルを書き出さず、後者は検査済みの DI 情報をそのまま IR 生成に渡す。

`naxus graph` は DI と配置の可視化のみで、**`check` は省略**する。

診断の構造化（ファイル・行・列）は LSP 向けに `naxus-syntax::diagnostic` で増やしていく。parser の AST 全面への span 付与は段階的に行う。