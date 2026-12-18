# naxus-docs

[naxus-lang](https://github.com/naxus-lang) エコシステムの **設計・ADR・共有エージェントスキル** の正本です。コンパイルやテストの手順は各コードリポジトリの README を見てください。

[言語設計の基本方針](adr/common/0006-language-design-principles.md)では、TypeScript に近い構文、コンパイル時の安全性、未使用時のコストを増やさないことを重視しています。

[コンパイラのマイルストーン一覧](design/compiler-next.md#マイルストーン一覧)に M1〜M24 の進捗をまとめています。[M23・M23.5 のイベント配信と購読管理](adr/compiler/0075-reactive-subscriptions.md)では並行配信、キャンセル、時間演算子、スレッド間転送、アリーナと DI 連携を実装しました。[配信の6言語比較と最適化](design/compiler-next.md#m23m235-の測定)も掲載しています。[実装範囲と残課題](design/compiler-next.md#今後の計画m23m24)を掲載しています。

[M20.6 の実行ファイル完成までの 8 言語比較](design/compiler-next.md#m206-の検証)、[5 万ファイルの改善結果](design/compiler-next.md#di-の定数伝播後の再測定)、[Rust と Naxus の条件別測定](design/compiler-next.md#rust-と-naxus-のビルド条件別測定)、[M20.5 の統合性能測定](design/compiler-next.md#m205-の検証)、[性能回帰の判定方針](adr/common/0007-performance-measurement.md)を参照できます。

[M21 の並列処理と制約](adr/compiler/0072-structured-concurrency.md)、[M21 の検証](design/compiler-next.md#m21-の検証)、[M20 の入口と依存制約](adr/compiler/0069-runtime-and-entry.md)と[ホスト・ベアメタルの検証と性能測定](design/compiler-next.md#m20-の検証)を参照できます。

[M19.5 の libpq 直接呼び出し](adr/dbms/0004-direct-libpq.md)と[測定結果](design/compiler-next.md#m195-の検証)を参照できます。

[M19 の C ABI](adr/compiler/0067-c-abi.md) と[実行検証の記録](design/compiler-next.md#m19-の検証)を参照できます。

## リポジトリ一覧

| リポジトリ | 役割 |
|-----------|------|
| [**naxus-docs**](https://github.com/naxus-lang/naxus-docs)（このリポジトリ） | ADR、`design/`、`.agents/skills` |
| [**naxus-compiler**](https://github.com/naxus-lang/naxus-compiler) | `.nx` → LLVM IR、`naxus-syntax`、runtime、mise |
| **naxus-lsp** | Language Server + [`editors/vscode`](https://github.com/naxus-lang/naxus-lsp/tree/main/editors/vscode) |
| [**naxus-kickstart**](https://github.com/naxus-lang/naxus-kickstart) | `Http.serve` スターター（Controller / Service / curl） |
| **DBMS** | 独立プロダクト。連携時は `adr/dbms/` を追加 |

## ディレクトリ

| パス | 内容 |
|------|------|
| [`design/`](design/) | [コンパイラの開発計画と実施結果](design/compiler-next.md)、用語集、推奨 clone レイアウト、エコシステム概要、[戦略・マイルストーン メモ](design/strategy-and-milestones-memo.md)、[Postgres ORM 目標 API](design/pg-orm-target-api.md) |
| [`adr/common/`](adr/common/) | 組織横断の決定（docs 正本、semver、同期ルール） |
| [`adr/compiler/`](adr/compiler/) | 言語・コンパイラ・`naxus-syntax` |
| [`adr/lsp/`](adr/lsp/) | LSP（着手時に増やす） |
| [`adr/dbms/`](adr/dbms/) | DBMS 連携（着手時に増やす） |
| [`.agents/skills/`](.agents/skills/) | 組織共有 Cursor / エージェントスキル |

## 決定を記録するとき

1. 置き場所は [`adr/README.md`](adr/README.md) の表に従う。
2. 言語仕様やコンパイラ境界を変えるときは、**同じ変更セット（または同日）で** [naxus-compiler](https://github.com/naxus-lang/naxus-compiler) の PR とセットにするのが理想。
3. ADR には任意で `repos: [naxus-compiler#<sha>]` をメモする（[`adr/common/0002-adr-and-implementation-sync.md`](adr/common/0002-adr-and-implementation-sync.md)）。

## エージェント向け

[`AGENTS.md`](AGENTS.md) を参照。
