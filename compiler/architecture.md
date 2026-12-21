# コンパイラの依存方向

## 2つのコンパイラの配置

リポジトリ直下の `rust-compiler/` は配布 SDK と Stage 0 の実装、`naxus-compiler/` は[自己ビルドするコンパイラ](self-hosting.md)です。両者は公式パッケージ、ランタイム、`backend/llvm/` の C ABI を共有します。ルートの Cargo Workspace から Rust 版をビルドできます。

Naxus 版は `cli/` で引数を検査し、`driver/` が `analysis/`、`codegen/llvm/`、`native/` を順に呼び出します。

- `source/` はファイルごとに `syntax/` で一度解析します。コンパイル中はトークンと構文木を連続した領域に保持し、意味解析にはファイル内の ID を保ったコピーを渡します。
- `semantic/` は意味解析のエラーをファイル ID、Unicode スカラー位置、メッセージで記録します。文の先頭が必要な診断では、パーサーが文の並びに記録した先頭トークンを参照します。CLI で行と列を求めて表示します。プログラム全体に関する診断は位置を省略します。読み込み失敗と構文エラーは従来の経路で報告します。
- `ir/` の `CheckedValue` は算術と比較に `BinaryOp` を使います。LLVM の命令は生成時に決定します。型名や他の操作はまだ文字列です。
- `native/` は SDK の解決、LLVM 呼び出し、リンク対象の選択を分担します。動的ロードと clang の起動には `runtime/naxus_bootstrap.c` を使用します。

`mise run check-architecture` は Naxus 版からサンプルへの依存、解析器から CLI・生成器への依存と意味解析からの字句・構文解析器の直接 import を検出します。

## Rust 版の依存方向とデータの流れ

実線は現在の Rust crate の依存方向です。[JavaScript 出力](../ROADMAP.md#m26-以降の計画)は将来の計画です。

```mermaid
flowchart LR
    LSP[naxus-lsp] --> S[naxus-syntax]
    N[naxus] --> S
    N --> L[naxus-codegen-llvm]
    L --> S
```

データはソースから解析器、コード生成、成果物の順に流れます。解析器は出力先の crate を参照しません。

1. `program/` が入力を読み込み、構文木と import の情報を `Program` にまとめます。
2. `analysis/` が DI を解決し、警告を通知してから意味解析を実行します。検査中に非同期処理の変換やジェネリクスの具体化も行います。
3. 検査に成功すると、対応する `Program` と検査後の `ResolvedDi` を `CheckedProgram` が所有します。解析器だけがこの組を構築し、コード生成側は参照で受け取ります。既存の LSP 向け入口は互換性を保ちます。
4. LLVM バックエンドは出力モードの制約を確認し、単一または分割した LLVM IR を返します。`compile` はここで IR を書き出します。
5. 実行ファイルが必要な場合は `native/` がランタイムを選択してリンクします。macOS arm64 では SDK 同梱の LLVM 20.1.8 がオブジェクトを生成します。

### すべての入口が同じ段階を通るわけではありません

| 入口 | 処理の範囲 |
|---|---|
| LSP の編集中の構文診断 | バッファの構文解析まで |
| `graph` | DI 解決後に配置情報とグラフを出力。意味解析は実行しない |
| `check`、`layout`、LSP のプロジェクト診断 | 意味解析まで。用途に応じて診断や配置情報を表示 |
| `compile`、REPL | LLVM IR まで。REPL は入力から直接 Program を構築 |
| `build`、`run` | アプリをビルド。`run` は引数を転送して実行 |
| `test`、`spec` | スイートから Program を構築。単体テストの計測は検査前に挿入。`spec` は対象アプリも使用 |
| 増分キャッシュの IR ヒット | 保存済み警告を再表示し、解析と IR 生成を省略 |

### CLI とコンパイル制御の分担

`cli/args.rs` が共通オプションを、`cli/commands/` の各コマンドが固有のオプションを解釈します。例えば `--parse-jobs` は `cli/commands/compile.rs` で数値と指定範囲を確認し、`driver/input.rs` に並列数を渡します。LLVM 側は引数列を受け取らず、ターゲットや出力単位など、命令生成に関係する設定だけを受け取ります。

`cli/commands/build.rs` は利用者の指定を受け付けます。`driver/build.rs` は `build`、`run`、`spec` に共通のアプリ生成手順を担当します。`cli/commands/run.rs` は生成されたアプリへの引数転送と終了コードの扱いを担当します。各コマンドが互いを呼び出す必要はありません。`project/` は共有解析器の `manifest` が解釈した設定を適用します。

[ADR 0082](../adr/compiler/0082-compiler-boundaries.md)
