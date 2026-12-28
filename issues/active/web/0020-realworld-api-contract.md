# WEB-0020 27 操作と OpenAPI・公開ドキュメントの対応が未確定

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #78](https://github.com/naxus-lang/naxus-docs/issues/78) です。

| 項目 | 内容 |
|---|---|
| 種別 | 調査・検証 |
| 状態 | Open |
| 重要度 | High |
| 分類 | API 互換性 |
| 関連工程 | M32.5.2・M27.6 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `tools/api_matrix.py` 186–262 行は認証開始を含む 27 操作を対象とします。27 操作のうち 26 操作が Native 側で、ログイン開始は Python 側にあります。移植元 2a8ad33 の `apps/server/src/modules/auth/auth.controller.ts` 197 行は callback を仕様から除き、`apps/server/openapi.yml` は 26 操作です。`apps/server/src/main.ts` 110–145 行には仕様と閲覧用の配信経路があります。

## 影響範囲

試験の件数だけでは契約の網羅性を示せません。HEAD、callback、ドキュメント配信は数え方を分ける必要があります。

## 改善案

WEB-0010 後、アプリの共有 DTO と実際の経路から、27 操作・仕様記載 26 操作の対応と差を管理します。既存の型と Naxus の検査・配信を優先します。公開範囲、仕様生成の注釈や外部 UI の採用は事前相談します。JSON 表現と整数精度は RUNTIME-0002・PACKAGES-0003 に集約します。

## 解決条件と検証方法

ゲスト・本人・他人・期限切れ・失効の 5 状態、Debug・Release、1・4 ワーカーの 540 条件を Native 入口で再検査します。本人情報、空の登録保留、null・省略、409・422・503、ヘッダーと DB への副作用を照合し、`/api/docs` と `/api/docs.json` の内容・公開条件・許容差を決定して検証します。
