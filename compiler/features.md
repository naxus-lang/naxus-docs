# 共有解析器の機能別索引

まず `mise run structure -- <feature>` で現在の候補を確認します。未登録の構文や検査を探す場合は以下を使います。

- Naxus 版は `mise run structure -- load --package naxus-self` で絞れます。字句・構文解析は `syntax`、値と制御構文は `values`、移動・借用とネイティブ資源は `ownership`、注入先と例外処理は `di`、生成処理は `llvm`、SDK の LLVM・リンクと世代間比較は `bootstrap` です。
- 役割名は担当 README のリンク名です。例として `mise run structure -- numeric --package naxus-syntax` は整数幅の定義とシフト診断の実装を区別します。
- 機能を指定した上で `--implementation`、`--tests`、`--adr` のいずれかを追加できます。例えば `parse_jobs --adr` で[並列数の仕様](../adr/compiler/0061-parallel-compilation.md)と[担当の境界](../adr/compiler/0082-compiler-boundaries.md)を確認できます。
- `--json` は従来のパス・URL 配列を維持します。各 entry の `roles.tests[i]` は `tests[i]` の役割です。

以下の実装は `rust-compiler/crates/naxus-syntax/src/`、Rust の外部仕様テストは同じ crate の `tests/` が起点です。処理の順序は `analysis/mod.rs`、意味解析の順序は `sem/check/mod.rs` の `check_with_calls` にあります。

| 機能 | 最初に読む実装 | 確認するテスト | 設計判断 |
|---|---|---|---|
| 字句・宣言・文・式・型 | `lex/lexer.rs`、`parse/parser/` の `declaration.rs`、`statement.rs`、`expression.rs`、`primary.rs`、`types.rs` | 隣の `parser.test.rs`、`mise run check-frontend` | [0059](../adr/compiler/0059-partial-self-hosting.md)・[0082](../adr/compiler/0082-compiler-boundaries.md) |
| import・パッケージ | `program/load/imports.rs` で解決し、`graph.rs` で探索。`structs.rs` と `constructor.rs` が宣言を検証 | `official_imports.spec.rs`、`class_rules.spec.rs` | [0002](../adr/compiler/0002-main-nx-entry-and-layout.md)・[0080](../adr/compiler/0080-hierarchical-manifest.md) |
| DI・生成順 | `sem/di/dependencies.rs`、`scopes.rs`、`application.rs` | `di_scopes.spec.rs`、`compose.spec.rs` | [0001](../adr/compiler/0001-compile-time-di.md)・[0028](../adr/compiler/0028-di-scope-dependencies.md) |
| 本体・所有権・型 | `sem/check/methods.rs`、`statement.rs`、`sem/types/expression.rs`、`assignability.rs`、`returns.rs` | `ownership.spec.rs`、`references.spec.rs`、`primitives.spec.rs` | [0004](../adr/compiler/0004-semantics-in-naxus-syntax.md)・[0013](../adr/compiler/0013-ownership-static-check-mvp.md) |
| 呼び出し先・具体化 | `sem/types/method_call.rs`、`sem/overload/`、`sem/check/instances.rs` | `analysis.spec.rs`、`generic_methods.spec.rs`、`rust-compiler/tests/frontend.spec.rs` | [0039](../adr/compiler/0039-method-overloads.md)・[0051](../adr/compiler/0051-generic-methods-and-inference.md) |
| 非同期・購読 | `sem/async_flow/` の `calls.rs`、`groups.rs`、`schedule.rs`、`frames.rs`、`reactive/` | `flow.spec.rs`、`check-m22`、`check-m225`、`check-m23` | [0073](../adr/compiler/0073-lexical-functions-and-async.md)・[0074](../adr/compiler/0074-async-io-and-cancellation.md)・[0075](../adr/compiler/0075-reactive-subscriptions.md) |
| 補完・テスト用入力 | `editor/index.rs`、`parse/parser/completion.rs`、`testing/assertions.rs`、`testing/mocks.rs` | `editor/editor.test.rs`、LSP の標準入出力試験、`check-parser-project` | [共有解析器](../adr/common/0003-naxus-syntax-release-policy.md)・[0081](../adr/compiler/0081-application-tests.md) |

`lex/`・`ast/`・`parse/` だけで構文木を作れます。十進小数の正規化は `lex/decimal.rs`、フィールド参照や添字の起点となる変数名の取得は `ast::root_name` にあります。`check-architecture` はこの 3 モジュールだけを `rustc` に渡し、意味解析やロードへの逆依存が入ると失敗します。

`program/load/` の `SourceLoader` は通常・並列・増分とテスト用ソースの入力差を受け持ちます。読み込み 1 回分の `ImportGraph` が探索中と完了済みのファイル、宣言元、直接の import、外部関数などを保持します。並列で構文解析しても宣言の登録と循環検出は同じ順序で進みます。`finish` が宣言間の検証を終えると、探索用の情報を破棄して `Program` を返します。
