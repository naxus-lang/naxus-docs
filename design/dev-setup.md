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

**Grok Build / VS Code**: `naxus-docs` 内の [`naxus-lang.code-workspace`](../naxus-lang.code-workspace) を開くと docs と compiler の両方が載る（compiler は sibling 必須）。

## コンパイラ

[`naxus-compiler` README](https://github.com/naxus-lang/naxus-compiler) のとおり `mise install` → `mise run build` → `mise run aot`。

## エージェント / Cursor

- 用語・決定: このリポジトリの [`GLOSSARY.md`](GLOSSARY.md) と [`adr/`](../adr/)
- 組織スキル: [`.agents/skills/`](../.agents/skills/)
- コンパイラ作業: `naxus-compiler/AGENTS.md`

sibling に `naxus-docs` を置かない場合は、絶対パスまたはルールで `naxus-docs` を指すこと。