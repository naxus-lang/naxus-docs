# PACKAGES-0009 認証用乱数・署名・公開鍵検証の Native 接続が揃っていない

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #41](https://github.com/naxus-lang/naxus-docs/issues/41) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 標準ライブラリ・FFI |
| 関連工程 | M32.4.4・M27.5 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/server/identity/credentials.py` 38–98 行などが乱数・ハッシュ・署名検証を担います。本体 902bd45 の `compiler/src/semantic/body/native-bindings.nx` 86–98 行、`compiler/src/project/manifest.nx` 170 行、`compiler/runtime/naxus_bootstrap.c` 65–85 行には CBytes、ハンドル、リンク設定と OS 別制約があります。

## 影響範囲

ライブラリをリンクできることだけでは、鍵とバイト列の寿命、エラー時の解放、署名検証の成立を示せません。JWT の用途・期限は WEB-0010 で扱います。

## 改善案

SDK は既存の暗号ライブラリを現行 FFI から呼び、乱数、SHA-256、HMAC、base64url、JWK・PEM からの鍵読込、RS256 の署名と検証を Naxus の API にまとめます。暗号方式を自作しません。必要なバッファ所有権や ABI が扱えなければ本体拡張の前に相談します。

## 解決条件と検証方法

既知の試験ベクトル、改変、鍵の不一致、不正な長さ、乱数取得失敗と解放を確認します。macOS と Linux の両方で依存と呼出経路を確認し、秘密を記録せず Python や外部コマンドを使いません。
