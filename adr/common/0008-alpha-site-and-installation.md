# Alpha の配布順と公式サイト

Status: Accepted（M25.5）

repos: [naxus-compiler#8b7aec9, naxus-compiler#1991c10, naxus-lsp#f296930, naxus-website#87964a0]

## 背景

[Developer Preview](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-release.md) はソースを公開済み。M25.4 で試した `0.1.0-preview.1` は未配布で、SemVer 上は同じ基本版の `0.1.0-alpha.1` より後になる。利用者が新しい Alpha へ更新できる順に版を付ける。

## 決定

- 初回のバイナリ Preview を `0.0.1-preview.1`、Alpha を `0.1.0-alpha.1` とする。Preview の匿名導入を確認してから Alpha のタグを作成する。VSIX の版は独立して扱う。
- [mise](../compiler/0077-mise-project-cli.md) を公式の導入経路とする。Apple Silicon Mac 用 SDK に CLI、同じ版の言語サーバー、LLVM バックエンド、ランタイムと公式パッケージを収める。[VSIX](../lsp/0003-sdk-and-vsix.md) は同じリリースに添付する。
- `naxus new hello` の動作を維持し、`naxus new my-api --template http` を追加する。DB がない環境でも DI、HTTP 200 と本文 `ok`、単体テスト、サーバーを起動する仕様テストまで確認できるようにする。初期の待受先は `127.0.0.1:8080` とする。
- 公式サイトは `naxus-website` に置く。Angular の静的生成で英語と日本語の URL を用意し、検索、表示設定、コード例の選択を NGXS で管理する。ブラウザでの閲覧時にバックエンドを必要としない。M26 ではこの用途を参考に状態管理を設計する。
- 公開用のコミットには GitHub の非公開メールアドレス（noreply）を使用する。配布物には開発者のホームディレクトリや個人のメールアドレスを含めない。第三者の権利表示は維持する。CLI・LSP・LLVM はアドホック署名を検査する。開発者の実名を公開しない方針から、Developer ID 署名と Apple の公証は使用しない。
- サイトの版と公開状態は `content/site.json` に集約する。未公開時はローカル導入手順を示す。公開時は実際に取得した SDK・VSIX の SHA-256 と版を照合してから配布先を切り替える。Cloudflare Workers の Git 連携で配信し、サイトの CI はデプロイ権限を必要としない。

## 結果

コード例を SDK に対して検証できる。言語の公開、サイトの配信、DNS の変更は個別に実施できる。公開後に英日両方の導入ページと公開された配布物を照合し、空の環境での導入結果を[検証記録](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-5-verification.md)に残す。
