# 開発環境（推奨レイアウト）

## Clone

```text
~/Projects/naxus-lang/
├── naxus-docs      # このリポジトリ — ADR・GLOSSARY・スキル
├── naxus-compiler  # mise + cargo。実行ファイル名は naxus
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
```

VS Code や Cursor では開発対象のディレクトリをフォルダーとして開く。複数のリポジトリを扱う場合はワークスペースに各フォルダーを追加し、必要に応じて親ディレクトリに `naxus-lang.code-workspace` として保存する。

## コンパイラ

[`naxus-compiler` README](https://github.com/naxus-lang/naxus-compiler) のとおり `mise install` → `mise run build` → `mise run aot`。

## SDK とエディタ拡張

SDK 作成には `naxus-compiler` と `naxus-lsp` を上記の位置に配置する。対応する LSP のコミットは [verify-sdk](https://github.com/naxus-lang/naxus-compiler/blob/main/.github/actions/verify-sdk/action.yml) で指定する。Node.js 24 は VSIX を作成するときに使用する。手順は [M25.4 の配布試験](m25-4-verification.md) を参照。

## エージェント / Cursor

- 用語・決定: このリポジトリの [`GLOSSARY.md`](GLOSSARY.md) と [`adr/`](../adr/)
- 組織スキル: [`.agents/skills/`](../.agents/skills/)
- コンパイラ作業: `naxus-compiler/AGENTS.md`

sibling に `naxus-docs` を置かない場合は、絶対パスまたはルールで `naxus-docs` を指すこと。