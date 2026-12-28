# WEB-0010 JWT・Cookie・CSRF の判断と発行が認証中継に残っている

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #68](https://github.com/naxus-lang/naxus-docs/issues/68) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | セッション・認可 |
| 関連工程 | M32.5.1・M27.5 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `apps/server/identity/credentials.py` 109–178 行、`gateway.py` 47–110 行、`service.py` 10–21 行が中継を構成します。`apps/server/auth/session-cookies.nx` 10–55 行が内部情報を受け、`auth-controller.nx` 49–65、99–128 行、`session-store.nx` 46–65 行が DB で判断します。

## 影響範囲

中継を省くだけでは外部 Cookie の検証と取引確定後の発行が欠けます。ログイン先の検証は WEB-0009 に分けます。

## 改善案

WEB-0008・0009、PACKAGES-0009 の上で、API サーバーは access・refresh・登録保留の用途分離、Origin・CSRF、Cookie 属性と複数発行、更新・削除を統合します。既存の認証用接続、権限と取引を維持し、内部 Cookie・発行指示・中継用秘密を撤去します。登録保留の照合状態も含めて、再起動時の扱いを WEB-0009 と合わせます。鍵の保管・更新方針は事前に確認します。

## 解決条件と検証方法

匿名、既存、登録保留、期限切れ、失効、別利用者、別セッション、更新、ログアウト、CSRF 拒否、確定前後の切断を比較します。外部入力だけで本人になれず、確定失敗時に発行せず、再照会と DB が一致することを確認します。Web 側に署名鍵や DB 接続情報を渡さず、同一オリジンから複数の Cookie 発行・削除が反映されることを確認します。
