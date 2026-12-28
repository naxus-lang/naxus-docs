# PACKAGES-0008 Native から認証先への HTTPS と SSR 用の公開 GET を制御する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #40](https://github.com/naxus-lang/naxus-docs/issues/40) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 外向き通信 |
| 関連工程 | M32.4.4・M27.5・M27.9 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/server/identity/oidc.py` 30–65 行がトークン交換と公開鍵取得を行います。本体 902bd45 の `compiler/runtime/naxus_net.h` 278–312 行には TLS の低水準処理があります。`naxus_http.c` 344 行付近の従来経路は HTTP、`naxus_transfer.h` 15–26 行は開発用の転送です。アプリの `apps/client/initial/render.mjs` 95–105 行は Node.js からループバックの API へ認証情報を省いて公開 GET を送っています。

## 影響範囲

受信側の PACKAGES-0006、ブラウザ用の PACKAGES-0007 と別に、アプリの Native から期限と接続先を制御する共通経路が必要です。

## 改善案

SDK は既存の非同期通信・TLS を使い、固定 HTTPS 宛先へのフォーム POST、JSON GET、上限と取消を Naxus で実装します。API サーバーは認証先への HTTPS を必須にします。Web サーバーの SSR は起動時に設定した API に公開 GET だけを送り、ブラウザからの Host、Cookie、Authorization を宛先や資格情報に使いません。ローカルのループバック HTTP と配備先の通信条件を分けます。既存 FFI での検証を先に行い、待機や所有権の言語拡張が必要なら代案と影響を相談します。

## 解決条件と検証方法

隔離した TLS 対向で正常、証明書・ホスト名不一致、転送拒否、期限、サイズ超過、途中切断、取消と解放を試験します。認証先は平文 HTTP に切り替えず、実 Google との疎通は別記します。SSR 用の対向では宛先と公開パスの制限、資格情報の不送信、転送拒否、障害時の期限と復旧を照合します。どちらも外部コマンドを使いません。
