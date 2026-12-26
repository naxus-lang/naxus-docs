# COMPILER-0001 共通 UI の検査経路が JS を前提とする

| 項目 | 内容 |
|---|---|
| 状態 | Open |
| 重要度 | High |
| 分類 | 設計上の制約 |
| 関連工程 | M26.5・M31.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

e129b0b の compiler/src/template/templates.nx で JS 以外の Component を拒否し、ブラウザの template.types を読みます。template-checker.nx は BrowserTypes を受け取ります。

## 影響と未確認事項

共通 UI IR の生成前に Native が停止します。共通の型規則と描画先別の対応範囲の境界が課題です。

## 解決条件と検証方法

同じ都市検索の親子と HTML を両方で検査し、共通の型誤りと描画先固有の未対応操作を元位置で診断します。既存 Web 生成と診断の回帰も確認します。
