# 開発環境（推奨レイアウト）

## Clone

```text
~/Projects/naxus-lang/
├── naxus-docs      # このリポジトリ — ADR・GLOSSARY・スキル
└── naxus-compiler  # mise + cargo。実行ファイル名は naxus
```

```sh
mkdir -p ~/Projects/naxus-lang
cd ~/Projects/naxus-lang
git clone https://github.com/naxus-lang/naxus-docs.git
git clone https://github.com/naxus-lang/naxus-compiler.git
```

## コンパイラ

[`naxus-compiler` README](https://github.com/naxus-lang/naxus-compiler) のとおり `mise install` → `mise run build` → `mise run aot`。

## エージェント / Cursor

- 用語・決定: このリポジトリの [`GLOSSARY.md`](GLOSSARY.md) と [`adr/`](../adr/)
- 組織スキル: [`.agents/skills/`](../.agents/skills/)
- コンパイラ作業: `naxus-compiler/AGENTS.md`

sibling に `naxus-docs` を置かない場合は、絶対パスまたはルールで `naxus-docs` を指すこと。