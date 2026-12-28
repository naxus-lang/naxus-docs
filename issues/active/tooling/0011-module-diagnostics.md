# TOOLING-0011 正常なモジュールの作者にエディタが expected class を報告する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #59](https://github.com/naxus-lang/naxus-docs/issues/59) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | ProjectCli はモジュールを ModuleBuild に渡し、EditorCli は FrontEnd に渡します。後者の経路ではモジュール用の検査が選ばれず、正しい入口で診断が止まります。 |
| 本人レビュー | |
| 設計検証 | |
| 関連課題 | COMPILER-0011 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | モジュールの診断 |
| 関連工程 | M32.1.2 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

ワークスペースの tickets で Reader を import し、main.nx に `@Module({ exports: [Reader] }) class Tickets {}` を置きます。作者の check と build が成功しても、単発 editor と LSP は main.nx の先頭に `expected class` を出します。Reader の int 戻り値を文字列に変えると CLI は実装の位置を指しますが、単発 editor の報告は同じです。

## 原因の仮説と影響範囲

モジュールの作者側がアプリの入口として検査されている可能性があります。利用側アプリには同じ誤診断が出ません。

## 改善案

正常なモジュールを受理し、公開メソッドに実際の誤りがある場合は作者に該当箇所を示します。

## 解決条件と検証方法

作者側の CLI、単発 editor、LSP で正常例に誤診断がないこと、誤った戻り値の位置と理由が一致すること、修正後に診断が消えることを確認します。

## 対応履歴

- 2026-12-28　macOS arm64 の開発 SDK（コンパイラ SHA-256 先頭 68100eafb96c）で確認しました。
