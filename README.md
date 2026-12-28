# naxus-docs

Naxus の現行仕様・設計判断と共有スキルを管理します。Naxus 製コンパイラの[自己ビルド](compiler/self-hosting.md)を確認済みです。[v0.1.0-alpha.2](development/release.md) では Naxus 製の CLI、コンパイラ、パッケージ管理ツールと Rust 製の LSP を配布しています。[現在地と次の作業](ROADMAP.md)を参照してください。

| 目的 | 最初に読む場所 |
|---|---|
| 構文・型・所有権・非同期処理を確認する | [言語仕様](language/README.md) |
| 解析・コード生成・ランタイムを変更する | [コンパイラ](compiler/README.md) |
| フロントエンドの計画を確認する | [M26 の工程](ROADMAP.md#m26-以降の計画)・[描画基盤の設計](adr/compiler/0087-browser-rendering.md) |
| Naxus IDE の計画と調査結果を確認する | [M30 の工程](ROADMAP.md#m30-naxus-ide)・[Focus と Air](design/m30-focus-air.md)・[操作比較と画面案](design/m30-operations.md) |
| Naxus 製 DBMS の計画と調査結果を確認する | [独立した DBMS の工程](ROADMAP.md#m29-dbms)・[基本設計と採用判断](development/dbms/architecture.md)・[5 製品の実行方式と性能](development/dbms/README.md)・[WAL と変更ページの書き戻し](development/dbms/background-checkpoint.md) |
| HTTP・DB・I/O・テストを利用する | [公式パッケージ](packages/README.md) |
| CLI・SDK・エディタ連携を調べる | [開発ツール](tooling/README.md) |
| 環境を用意し、試験・性能測定を行う | [開発と検証](development/README.md) |
| 用語・設計理由を確認する | [用語集](GLOSSARY.md)・[ADR](adr/README.md) |
| 責務分離・依存関係・他製品との比較を確認する | [アーキテクチャレビュー](architecture/README.md) |
| 防御設計・依存照合・配布判定を確認する | [セキュリティ](security/README.md) |
| 未解決の技術課題・解決条件を確認する | [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues)・[アーキテクチャ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Aarchitecture)・[バグ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Abug)・[運用](issues/README.md) |
| AI で作業する | [作業別スキル](AGENTS.md) |

実行コマンドは[担当リポジトリ](development/ecosystem.md)の README と mise で確認します。提案中の仕様は採用済みの規則と分けます。[資料の更新方法](.agents/skills/naxus-update-docs/SKILL.md)に従い、作業メモは Git 管理外の `.work/` に置きます。
