# エコシステム概要

```mermaid
flowchart TB
  subgraph docs [naxus-docs]
    adr[adr common compiler lsp dbms]
    spec[language compiler packages tooling]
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
  subgraph independent [独立開発]
    dbms[DBMS 独立]
  end
  docs --> compiler
  docs --> independent
  lsp --> syntax
  dbms -.-> adr
```

| コンポーネント | リポジトリ | 設計ドキュメント |
|---------------|-----------|------------------|
| 言語・コンパイラ | naxus-compiler | adr/compiler |
| 言語サーバ | naxus-lsp | adr/lsp |
| 横断方針 | — | adr/common |
| Naxus 製 DBMS | naxus-dbms | [開発計画](../ROADMAP.md#m29-dbms)・[Naxus との連携](../adr/dbms/README.md) |

依存の向き: **LSP → naxus-syntax**（parser 複製なし）。詳細は [adr/common/0003-naxus-syntax-release-policy.md](../adr/common/0003-naxus-syntax-release-policy.md)。

[naxus-benchmarks](benchmarks.md) は測定対象の compiler を参照します。通常ビルド・SDK 作成には不要です。naxus-kickstart は HTTP アプリの雛形、naxus-website は公開サイトです。
