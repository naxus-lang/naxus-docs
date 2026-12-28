# WEB-0019 同意の保存・撤回と解析の送信条件が手書き JS に依存する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #77](https://github.com/naxus-lang/naxus-docs/issues/77) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | プライバシー |
| 関連工程 | M32.6.6・M27.10 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/client/initial/connect.mjs` 272–314 行は永続保存と資格情報・参照元を除いた通信を行います。`tools/tags_server.py` 121–161 行、`apps/client/pages/privacy.html` 1–10 行はローカル集計です。本体 902bd45 の `compiler/runtime/js/nxHttpRequest.mjs` 42–46 行は同一オリジンの資格情報を扱います。

## 影響範囲

タブ単位の保存や通常 API と送信条件が異なります。移植元 2a8ad33 の `apps/client/src/modules/cookie-consent/cookie-consent.service.ts` 67–79 行との意図差があります。

## 改善案

WEB-0013 と PACKAGES-0007 を使い、SDK は保存・送信条件、アプリは選択、撤回、説明と集計を Naxus 化します。集計先、解析・広告の有無や保存期間は事前相談し、外部送信を有効化しません。

## 解決条件と検証方法

`tools/check_content.py` 189–199、276–316 行相当の隔離試験で初期・拒否・同意・再起動・撤回・保存失敗を照合します。同意時だけ承認範囲の言語と画面種別をローカルで確認し、識別子・Cookie・参照元と外部送信はゼロにします。
