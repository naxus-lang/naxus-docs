---
name: naxus-ecosystem
description: Work on naxus-lang repositories. Use when changing language rules, compiler, naxus-syntax, DI, imports, ADRs, or coordinating naxus-compiler with naxus-docs. Read GLOSSARY and adr/ before spec changes.
---

# naxus エコシステム

## 正本

| 種類 | 場所（naxus-docs リポジトリ） |
|------|------------------------------|
| 用語 | `design/GLOSSARY.md` |
| 決定 | `adr/common/` · `adr/compiler/` · `adr/lsp/` |
| clone レイアウト | `design/dev-setup.md` |

コードのビルド・テスト: **naxus-compiler** の README / mise。

## 仕様を変えるとき

1. 影響範囲を `adr/compiler` または `adr/common` で確認する。
2. 実装 PR と **同日または同一セット**で naxus-docs の ADR を更新する（[adr/common/0002](../adr/common/0002-adr-and-implementation-sync.md)）。
3. ADR に `repos: [naxus-compiler#<sha>]` を付ける。

## コードマップ（コンパイラ）

- 構文・ロード・DI・意味解析: `crates/naxus-syntax/`（`load.rs`, `di.rs`, `check.rs`, `parser.rs`）
- IR 生成: `src/codegen.rs`
- 診断回帰: `crates/naxus-syntax/tests/errors.rs`

LSP は別リポジトリ。言語仕様はここに複製しない。