# SDK の配布検証

compiler と LSP を[隣接配置](setup.md)します。組み合わせは [verify-sdk](https://github.com/naxus-lang/naxus-compiler/blob/main/.github/actions/verify-sdk/action.yml) で確認します。SDK を展開して doctor・サンプルの検査と実行・エディタ連携を確認します。公開時は配布物とチェックサムの一致を取得側でも確認します。公開は別途判断します。

[ADR 0079](../adr/compiler/0079-sdk-llvm.md)
