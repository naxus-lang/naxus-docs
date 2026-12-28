# WEB-0014 記事のタグ欄でカンマ区切りとキー操作が移植されていない

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #72](https://github.com/naxus-lang/naxus-docs/issues/72) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 入力操作 |
| 関連工程 | M32.6.4・M27.8・M27.11 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

移植元 2a8ad33 の `apps/client/src/components/fields/tags-field/tags-field.ts` 199–247 行に対し、アプリ 714e99f の `apps/client/create-article/create-article-component.nx` 93–117 行はボタン操作が中心です。M27.11 の未対応 42 件のうち 6 件です。

## 影響範囲

作成と編集の入力手順が異なります。変換終了イベント欠落は WEB-0001 で追います。

## 改善案

アプリは既存の文字列・リストで分割、空白処理、重複除外、順序を共通化します。WEB-0013 のキー・変換状態を使い、Enter での追加と空欄 Backspace での削除を Naxus 側で扱います。

## 解決条件と検証方法

移植元の 6 件を画面操作へ対応付け、貼り付け、空入力、上限、重複、変換中の Enter、確定後の一度の追加、削除、保存失敗後の復元を作成・編集で比較します。
