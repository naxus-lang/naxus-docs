# WEB-0011 RealWorld の動的な初期 HTML を Native で生成できない

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #69](https://github.com/naxus-lang/naxus-docs/issues/69) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | SSR・要求分離 |
| 関連工程 | M32.2.1・M32.6.1・M27.9 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `tools/route_pages.py` 80–130 行が文書ごとに Node.js を起動し、`apps/client/initial/render.mjs` 1–158 行が仮想 DOM と公開 GET で描画します。本体 902bd45 の `compiler/src/codegen/html/html-views.nx` 46–155 行では `@if`、`@for`、子の繰り返しなどに制約があります。既存の試行では Home・Article・Profile・Missing が分岐や子要素で停止しました。アプリの例は `apps/client/home.html`、`apps/client/pages/missing.html` の各冒頭です。

## 影響範囲

識別値の受け渡し（WEB-0004）を改善しても、動的な一覧や記事は生成できません。文書生成の性能は WEB-0005 が扱います。

## 改善案

本体は共通 UI IR から分岐・反復・子入力を出力し、SDK は要求単位の DI・Store とエスケープを保証します。Web サーバーは WEB-0008 の配信に SSR を追加し、PACKAGES-0008 の HTTP クライアントで別プロセスの API から公開データを取得します。API の内部実装や DB には直接依存しません。既存のルート単位の RenderMode を優先し、初期データの受け渡しに宣言の追加が必要なら既存の型付き引数案と比較して相談します。共通 IR は M31 と調整します。

## 解決条件と検証方法

`tools/check_content.py` 23–40 行の英日各 11 公開 URL 例で JS 無効時にも本文・状態コードを照合し、6 非公開 URL 例は CSR を維持します。同時要求・取消・障害でも他人の Cookie、フィード、個人情報を混ぜず、公開 GET だけで生成し、外部描画プロセスを起動しません。API 側の観測で宛先、要求回数、Cookie と認証ヘッダーの不送信を検査します。API 停止時の SSR のステータスと表示、静的配信の継続、復帰後の再取得を照合します。
