# WEB-0021 要求・例外の記録と本番の応答制御に移植漏れがある

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #79](https://github.com/naxus-lang/naxus-docs/issues/79) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | HTTP 運用・例外 |
| 関連工程 | M32.5.2・M27.6・M27.11 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

移植元 2a8ad33 の `apps/server/src/shared/interceptors/logging.interceptor.ts` 14–48 行と `apps/server/src/shared/filters/http-exception.filter.ts` 56–110 行に対し、アプリ 714e99f では M27.11 のログ 36 件が未対応、例外注入・本番モード 14 件が未検証です。移植元 `apps/server/src/app.module.ts` 23、55–60 行の 60 秒に 100 回という制限は同時処理数とは別です。移植元の `apps/server/src/main.ts` 30–40 行と `apps/client/src/server.ts` 120–155 行には CORS とプレビューの制御もあります。

## 影響範囲

エラー本文、記録内容、要求制限の同等性を保証できません。未検証の 14 件を再現済みの不具合とは扱いません。

## 改善案

WEB-0008 の Web・API それぞれの入口で SDK は要求の開始・終了・失敗の通知を提供し、API サーバーは記録項目、秘匿、例外応答、レート制限を Naxus で処理します。制限単位、プロキシの信頼範囲、CORS、プレビュー保護とログ保持は運用前に相談します。

## 解決条件と検証方法

36 件と 14 件を再対応付けし、正常、入力拒否、内部例外、切断時の記録回数、5xx の非開示、秘密・本文の非記録を照合します。境界回数、期間更新、複数ワーカー、許可・拒否 origin とプレビューのアクセス制御を隔離試験します。
