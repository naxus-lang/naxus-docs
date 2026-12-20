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

[測定環境](benchmarks.md) · [SDK と拡張](release.md) · [共有スキル](../AGENTS.md)
