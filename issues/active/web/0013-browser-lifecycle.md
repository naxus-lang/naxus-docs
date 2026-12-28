# WEB-0013 URL・ブラウザ復帰・入力イベントの処理が Web アプリ外にある

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #71](https://github.com/naxus-lang/naxus-docs/issues/71) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | ブラウザ SDK |
| 関連工程 | M32.6.4・M27.7・M27.8 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/client/index.html` 154–235 行、`initial/connect.mjs` 205–271、315–327 行、`initial/return.html` 4–20 行は DOM 監視、隠しボタン経由の通知、遷移・復帰を補います。本体 902bd45 の `compiler/runtime/js/nxHistory.mjs` 9–13 行は同じ pathname を区別せず、`compiler/packages/@naxus/browser/template.types` 11–15 行などで使えるイベントに制限があります。

## 影響範囲

クエリだけの変更、認証後の復帰、履歴キャッシュからの再表示、IME 中のキー処理を一貫して扱えません。フォームのリセット・無効化は WEB-0001・0002 の範囲です。

## 改善案

SDK が URL・履歴・pageshow・visibility・キーと変換状態を型付きで渡し、アプリが既存の Store と破棄処理で所有します。既存のイベント引数で不足する場合は、新しい構文と SDK 購読 API の互換性・解除方法を比較して相談します。

## 解決条件と検証方法

直接 URL、クエリのみ、戻る・進む、再読込、ログインからの復帰、非表示からの再表示、IME 中と確定後を検査します。隠しクリックや手書き監視なしで通知は一度、破棄後はゼロとし、古い応答で表示を上書きしません。
