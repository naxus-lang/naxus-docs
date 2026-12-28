# WEB-0003 記事一覧の重複 slug が表示更新まで検出されない

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #99](https://github.com/naxus-lang/naxus-docs/issues/99) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | 実装由来 |
| 判定根拠 | 一覧の公開前に描画側の既存の一意性条件を検査していませんでした。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | 異常応答 |
| 関連工程 | M27 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-27 |
| 終了根拠 | Chrome で正常、重複、正常、空一覧を順に試し、旧一覧の保持、エラー表示と復帰を確認しました。 |

## 確認した事実と根拠

c1d1af2 の compiler/examples/article-app/features/home/home-component.nx の read は slug の文字列型を検査して一覧を置換します。home.html の track は article.slug です。compiler/runtime/js/nxRepeat.mjs は重複キーで更新を拒否します。

## 原因の仮説と影響範囲

同一 slug を含む応答ではモデルが更新されても描画側が拒否し、成功表示と旧一覧が混在する可能性があります。通常の DB での重複発生や画面上の再現は未確認です。

## 改善案

一覧を公開する前にキーの一意性を確認し、取得エラーと正常な空一覧を区別します。

## 解決条件と検証方法

正常、同一 slug 2 件、正常の順で応答を差し替え、エラー表示と旧一覧の整合、次回の復帰を確かめます。

## 対応履歴

2026-12-27　naxus 902bd45 を基点とする修正版（macOS arm64）で確認しました。compiler/examples/article-app/features/home/home-component.nx が検査前に重複したモデルを公開していました。仮の一覧内で slug の重複を拒否してから置き換えます。compiler/scripts/bootstrap/test-article.py の --list-only で修正前の重複時に期待したエラー表示にならず、修正後は全遷移が通りました。Debug と Release の生成 JS は一致しました。試験は固定応答を使い、DB での重複発生を示すものではありません。
