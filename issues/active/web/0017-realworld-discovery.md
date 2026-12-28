# WEB-0017 メタ情報・robots・XML サイトマップが Native の公開データと分離している

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #75](https://github.com/naxus-lang/naxus-docs/issues/75) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | SEO・公開経路 |
| 関連工程 | M32.6.6・M27.10 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/client/initial/content.mjs` 21–63 行と `tools/discovery.py` 19–58 行がメタ情報、robots、XML を組み立てます。`apps/server/sitemap/sitemap-controller.nx` 11–16 行が返すのは JSON です。

## 影響範囲

検索向けの言語 URL や非公開画面の除外を通常の Native 配信だけでは再現できません。画像そのものは WEB-0018 で扱います。

## 改善案

WEB-0008・0011・0015 の URL と公開データを使い、Web とブラウザは共通の Naxus 関数で title、canonical、hreflang、OG を決定します。Web が robots を返し、`/api/sitemap` の公開データを HTTP で取得して XML を生成します。公開 origin は起動設定から取得します。

## 解決条件と検証方法

英日・匿名・非公開・エラーの各 URL を `tools/check_content.py` 相当で比較します。JS 実行前と遷移後の head、XML のエスケープ、MIME、公開範囲と noindex、異常時の応答を照合し、要求の Host で公開 URL を書き換えません。
