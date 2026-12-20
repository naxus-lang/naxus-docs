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
2. 実装 PR と **同日または同一セット**で naxus-docs の ADR を更新する（[adr/common/0002](../../../adr/common/0002-adr-and-implementation-sync.md)）。
3. ADR に `repos: [naxus-compiler#<sha>]` を付ける。

## コードマップ（コンパイラ）

- [機能別の実装・テスト・ADR](../../../design/m25-6-architecture.md#共有解析器の変更箇所)と `crates/naxus-syntax/README.md` から対象を絞り込めます。
- 共有解析器の入口は `crates/naxus-syntax/src/analysis/mod.rs` です。構文は `parse/parser/`、ロードは `program/load/`、DI は `sem/di/`、検査順序は `sem/check/mod.rs` にあります。
- LLVM IR の生成は `crates/naxus-codegen-llvm/src/module/mod.rs`、コンパイル全体の手順は `src/driver/compile.rs` にあります。
- 診断の回帰試験は `crates/naxus-syntax/spec/errors.spec.rs`、CLI との整合性は `spec/frontend.spec.rs` と `scripts/architecture/test-frontend.py` で確認できます。

LSP は別リポジトリ。言語仕様はここに複製しない。
