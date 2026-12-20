# 開発環境（推奨レイアウト）

## Clone

```text
~/Projects/naxus-lang/
├── naxus-docs      # このリポジトリ — ADR・GLOSSARY・スキル
├── naxus-compiler  # mise + cargo。実行ファイル名は naxus
├── naxus-benchmarks # 性能測定を行う場合に使用
├── naxus-lsp       # Language Server + editors/vscode
└── naxus-kickstart # Http.serve ドッグフード（Controller / Service / curl）
```

```sh
mkdir -p ~/Projects/naxus-lang
cd ~/Projects/naxus-lang
git clone https://github.com/naxus-lang/naxus-docs.git
git clone https://github.com/naxus-lang/naxus-compiler.git
git clone https://github.com/naxus-lang/naxus-lsp.git
git clone https://github.com/naxus-lang/naxus-kickstart.git
# 性能測定を行う場合
git clone https://github.com/naxus-lang/naxus-benchmarks.git
```

VS Code や Cursor では開発対象のディレクトリをフォルダーとして開く。複数のリポジトリを扱う場合はワークスペースに各フォルダーを追加し、必要に応じて親ディレクトリに `naxus-lang.code-workspace` として保存する。

## コンパイラ

[`naxus-compiler` README](https://github.com/naxus-lang/naxus-compiler) のとおり `mise install` → `mise run build` → `mise run aot`。

## 性能測定

M25.6.10 から `perf`、`perf-*`、`test-perf`、`bench-*` は [naxus-benchmarks](https://github.com/naxus-lang/naxus-benchmarks) で実行する。`naxus-compiler` の `nx-bench` と `aot-bench` はサンプルのコンパイルと実行結果の検査に使う。

```sh
cd ~/Projects/naxus-lang/naxus-benchmarks
mise trust
mise install
mise run test-perf
mise run perf-quick
mise run perf-compare -- 1991c10 --quick --runs 11 --strict
```

既定の測定先は `../naxus-compiler`。別の作業コピーは `NAXUS_COMPILER` に指定する。比較元のコミットはその作業コピーの履歴から解決する。`out/perf/` は測定側の Git 管理外にある。以前の記録は `mise run perf-history -- --out ../naxus-compiler/out/perf` で参照できる。言語比較に必要な Go、Node.js、TypeScript、.NET、Java は測定側で選択した処理系だけを有効にする。

## SDK とエディタ拡張

SDK 作成には `naxus-compiler` と `naxus-lsp` を上記の位置に配置する。対応する LSP のコミットは [verify-sdk](https://github.com/naxus-lang/naxus-compiler/blob/main/.github/actions/verify-sdk/action.yml) で指定する。Node.js 24 は VSIX を作成するときに使用する。手順は [M25.4 の配布試験](m25-4-verification.md) を参照。

## エージェント / Cursor

- 用語・決定: このリポジトリの [`GLOSSARY.md`](GLOSSARY.md) と [`adr/`](../adr/)
- 組織スキル: [`.agents/skills/`](../.agents/skills/)
- コンパイラ作業: `naxus-compiler/AGENTS.md`

sibling に `naxus-docs` を置かない場合は、絶対パスまたはルールで `naxus-docs` を指すこと。