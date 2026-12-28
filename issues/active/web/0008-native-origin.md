# WEB-0008 Web と API の独立起動と同一オリジン配信が Python に依存する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #66](https://github.com/naxus-lang/naxus-docs/issues/66) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | Native HTTP・配信 |
| 関連工程 | M32.4.1・M32.4.2・M32.4.3・M27.3 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `tools/tags_server.py` 32–45、64–225 行は待受ポートを差し替え、子プロセスと Web の入口を分けます。`apps/server/main.nx` 15–23 行は固定ポートです。本体 902bd45 の `compiler/src/semantic/application/application.nx` 340–365 行、`compiler/packages/@naxus/http/http-options.nx` 3–10 行、`http-response.nx` 1–5 行、`compiler/runtime/naxus_web.c` 582–639 行にポート、文字列応答、Cookie・転送先の制約があります。

2026-12-27 に本体 `7f2e31c` と M32.2.1 の作業版で追加確認しました。`@Application` から登録した HTTP コントローラーの `@Get` で、固定の HTML を `HttpResponse.body` に入れるとビルドできます。同じコントローラーに `@naxus/io/files` の `Files` を注入し、本文を `this.files.readText("index.html")` に替えると、`check` と Release ビルドは `@naxus/io/files.nx` の1行1列で `unsupported provider statement text` を返します。M32.4.1 で通常のファイル読込を HTTP から呼ぶ経路を確認します。

## 影響範囲

中継を外すと API 以外の HTML、静的資産、キャッシュ・言語ヘッダー、認証開始時の転送が揃いません。既存の層間の規則の集約は PACKAGES-0006 で追います。

## 改善案

TOOLING-0006 の設計合意後に Web と API を別の Native アプリで起動します。共通の HTTP SDK は起動時設定、バイナリ、複数ヘッダーを、Web 側の標準ライブラリは公開ディレクトリとルートごとの配信を扱います。本体は現行の型と生成処理の制約を確認し、ポート式の一般化や公開応答型の変更前に、設定用 API と既存リテラルの互換性を相談します。

ローカルでは Naxus で固定した API 宛先への振り分けを検証します。配備先での経路設定は WEB-0025 に引き継ぎます。振り分けには認証の判断、DB 操作、SSR を持たせません。外部転送は API の認証処理で認めた宛先に限り、それ以外は同一オリジンに制限します。

## 解決条件と検証方法

- [静的ファイル配信](../../../packages/browser.md#m32-の静的ファイル配信)は `public/` の有無と画面登録の有無を組み合わせて検証します。入口が `src/main.nx` でもパッケージ直下の `public/` を使い、外枠用の `index.html` や翻訳辞書のディレクトリを一括公開しないことを確認します。
- **M32.4.1**　Web と API をそれぞれ再ビルドせず別ポートで起動・停止します。静的サイトは HTML・CSS だけで GET・HEAD、本文長、MIME、404、公開範囲外へのパスやリンクの拒否を確認します。JS ビルド、SSR、API、DB を必要とせず、未使用機能のリンク有無も確認します。API 単体でも既存 GET を照合します。
- **M32.4.2**　指定した JS、PNG、favicon と SPA の画面 URL を検査します。画面用のフォールバックを有効にした場合も、欠落資産、未知の API、対象外のメソッドを HTML に変換しません。圧縮、MIME、CSP、nosniff、no-store、Vary、noindex を照合します。
- **M32.4.3**　同一オリジンの `/api` と `/api/*` を API に振り分け、直接要求とステータス、クエリ、ヘッダー、本文を照合します。似た接頭辞、未知 URL、不正入力、切断、片側停止・再起動、時間切れを試験します。配信用の子プロセス、Python 中継、ソースの差し替えを使いません。
- **後続の接続試験**　M32.5.1 で複数の Set-Cookie、Location、拒否した転送先と認証復帰、M32.6.1 で SSR と静的配信の共存を確認します。
