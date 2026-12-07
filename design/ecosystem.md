# エコシステム概要

```mermaid
flowchart TB
  subgraph docs [naxus-docs]
    adr[adr common compiler lsp]
    design[design GLOSSARY]
    skills[.agents/skills]
  end
  subgraph compiler [naxus-compiler]
    syntax[naxus-syntax]
    cli[naxus CLI]
    rt[runtime C]
  end
  subgraph lsp_repo [naxus-lsp]
    lsp[naxus-lsp]
    vscode[editors/vscode]
  end
  subgraph future [将来]
    dbms[DBMS 独立]
  end
  docs --> compiler
  docs --> future
  lsp --> syntax
  dbms -.-> adr
```

| コンポーネント | リポジトリ | 設計ドキュメント |
|---------------|-----------|------------------|
| 言語・コンパイラ | naxus-compiler | adr/compiler |
| 言語サーバ | naxus-lsp | adr/lsp |
| 横断方針 | — | adr/common |
| DBMS | org 外でも可 | adr/dbms |

依存の向き: **LSP → naxus-syntax**（parser 複製なし）。詳細は [adr/common/0003-naxus-syntax-release-policy.md](../adr/common/0003-naxus-syntax-release-policy.md)。

## 戦略・ロードマップ（メモ）

層分け（std / 公式 FW / kickstart）、マネタイズの型、課題100、インメモリ KV の順序などは [strategy-and-milestones-memo.md](strategy-and-milestones-memo.md)（ADR ではない）。