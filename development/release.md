# SDK の配布検証

## v0.1.0-alpha.2

[GitHub Releases](https://github.com/naxus-lang/naxus/releases/tag/v0.1.0-alpha.2) で Apple Silicon Mac 向けのプレリリースを公開しました。Xcode Command Line Tools を用意し、mise を有効にしたシェルで次を実行します。最初のコマンドでグローバルの使用版が変わります。

```sh
mise use -g github:naxus-lang/naxus@0.1.0-alpha.2
naxus --version
naxus-lsp --version
naxus doctor
```

旧名の設定が残っている場合は、更新後に `mise use -g --remove github:naxus-lang/naxus-compiler` で旧名のグローバル設定だけを外せます。旧版に戻すには `mise use -g github:naxus-lang/naxus@0.1.0-alpha.1` を使います。隔離した環境で alpha.1 → alpha.2 → alpha.1 → alpha.2 と切り替え、各版の CLI、LSP の版表示、doctor と同じプロジェクトの実行を確認しました。

## ビルドと公開

[モノレポ](setup.md) 直下で `mise run check-release` を実行します。[配布検証](https://github.com/naxus-lang/naxus/blob/v0.1.0-alpha.2/.github/actions/verify-sdk/action.yml) では Rust 製の初期コンパイラから自己ビルドし、Debug・Release とも Stage 2 と 3 の IR、オブジェクト、実行ファイルの一致を確認します。配布するのは Release の Stage 3 です。CLI、パッケージ管理、Rust 製 LSP と組み合わせ、隔離した mise で導入と実行を検証します。

[タグの GitHub Actions](https://github.com/naxus-lang/naxus/actions/runs/51047057848) は SDK、VSIX、両方の SHA-256 ファイルを下書きに添付し、アップロード前後の内容を照合します。公開は手動です。短縮コマンドでは SHA-256 を直接指定しません。公開後は公式サイトの `npm run test:published` で日英の[導入手順](https://naxus-lang.org/ja/docs/start)、公開物の SHA-256、サンプルの実行を検証します。

[ADR 0079](../adr/compiler/0079-sdk-llvm.md) · [ADR 0086](../adr/compiler/0086-toolchain-and-releases.md)
