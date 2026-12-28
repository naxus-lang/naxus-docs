# COMPILER-0001 共通 UI の検査経路が JS を前提とする

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #88](https://github.com/naxus-lang/naxus-docs/issues/88) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Resolved |
| 重要度 | High |
| 分類 | 設計上の制約 |
| 関連工程 | M26.5・M31.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-26 |
| 終了根拠 | 41f96f0 と 48049cf の共通診断、694b895 統合試験で確認 |

## 確認した事実と根拠

e129b0b の compiler/src/template/templates.nx で JS 以外の Component を拒否し、ブラウザの template.types を読みます。template-checker.nx は BrowserTypes を受け取ります。

## 影響と未確認事項

共通 UI IR の生成前に Native が停止します。共通の型規則と描画先別の対応範囲の境界が課題です。

## 解決条件と検証方法

同じ都市検索の親子と HTML を両方で検査し、共通の型誤りと描画先固有の未対応操作を元位置で診断します。既存 Web 生成と診断の回帰も確認します。

## 対応履歴

2026-12-26　従来は JS 専用の判定と型定義でした。templates.nx は公式 DesktopApplication の Native 経路で desktop/template.types を使います。共通の都市検索で名前とイベント型の誤りは Web と Native の check と Release ビルドで同じ元位置を示し、未対応の CSS 等は Native 側で生成を停止しました。統合時の負例 8 件と両構成の出力履歴を確認しました。対象は ADR 0088 の共通部分で、全ブラウザ API への対応は含みません。
