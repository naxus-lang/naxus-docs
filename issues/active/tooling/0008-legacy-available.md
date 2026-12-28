# TOOLING-0008 旧 Rust 解析器が SDK の @Available を引数過多として拒否する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #56](https://github.com/naxus-lang/naxus-docs/issues/56) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | LSP 試験で SDK と異なる旧解析器が標準デコレータを独自に判定し、同じ宣言を拒否します。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | LSP・解析器の切り替え |
| 関連工程 | M32.2.3・M32.1.2 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

M32.1.2 の開発版で `cargo test --offline --release --locked --manifest-path tools/lsp/Cargo.toml` を実行すると、49 件中 48 件が成功します。`server::tests::web_projects` は旧 Rust 解析器で web と web-pg を調べます。`HttpServer` に指定した `@Available(ApplicationKind.Api)` について引数が 0 個必要と診断し、失敗します。

## 原因の仮説と影響範囲

旧解析器の `sem/decorators/mod.rs` は通常のデコレータのコンストラクタで個数を判定します。開発 SDK の Naxus 解析器では標準の宣言元と列挙値を検査します。旧例は廃止済みの `@Application` も使用しています。

## 改善案

利用条件の判定を Naxus に集約します。開発 SDK の解析器を使う回帰試験で新しい API アプリを検証し、旧解析器の利用範囲と移行先を明示します。

## 解決条件と検証方法

同じ SDK の CLI と LSP で API アプリの依存を許可し、CLI アプリからの HttpServer 利用を同じ理由で拒否します。旧例の扱いを決め、対象のテスト一式で意図しない失敗がないことを確認します。

## 対応履歴

- 2026-12-28　失敗を再現しました。本人の指定により旧 Rust 解析器への互換実装は行いません。
