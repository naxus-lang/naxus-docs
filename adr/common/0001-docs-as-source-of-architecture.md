# 設計の正本は naxus-docs

Status: Accepted

repos:

- naxus-compiler#73c4e25

[naxus-lang](https://github.com/naxus-lang) では、**ADR・用語集・組織共有エージェントスキル**を **`naxus-docs` リポジトリに集約**する。コードは用途別リポジトリ（`naxus-compiler`、`naxus-lsp` など）に分ける。

**理由**: コンパイラと LSP の決定を横並びで比較しやすくする。docs の CI はコードの CI と別軸にできる。エージェントスキルを 1 箇所で共有する。

**コードリポジトリ側**: セットアップ手順は各 README。**ADR 本文は置かない**（[naxus-compiler の docs/README](https://github.com/naxus-lang/naxus-compiler/blob/main/docs/README.md) は正本へのポインタのみ）。

**ディレクトリ**: `adr/common` | `adr/compiler` | `adr/lsp` | `adr/dbms`、[機能別資料](../../README.md)、`.agents/skills/`。
