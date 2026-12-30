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

## 開発版の起点と導入検査

macOS arm64 で履歴を含む本体の checkout を用意し、[ローカル SDK の準備](https://github.com/naxus-lang/naxus/blob/main/README.ja.md)の後に `mise run check-release` を実行します。[Developer Preview の共通処理](https://github.com/naxus-lang/naxus/blob/main/.github/actions/verify-sdk/action.yml)もこの経路を使います。通常の main への push では公開しません。

1. [起点の復元](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/seed.py)は [alpha.2 の macOS arm64 版](https://github.com/naxus-lang/naxus/releases/download/v0.1.0-alpha.2/naxus-0.1.0-alpha.2-macos-arm64.tar.gz) の SHA-256 `663fc9e53cc551433d17800c3c2b6b48b83765688971d31f3b02acb370aa5394` を展開前に照合します。取得済みの同一ファイルを使う場合は `NAXUS_ALPHA_ARCHIVE` に絶対パスを指定します。
2. [ワークスペースの移行時点](https://github.com/naxus-lang/naxus/tree/81f9c7f17ac5655ef5a8bfa32aaa362ecf04aae7) だけ、一時コピーの tooling 参照を相対 import にして alpha.2 でビルドします。その結果で元のワークスペースをビルドし、両者の IR の固定値とオブジェクト・実行ファイルの一致を検証します。後者で、[標準 API を認識する移行版](https://github.com/naxus-lang/naxus/tree/64b40743912f0251c40032c1b19b6633440ac763) のコンパイラをソースから構築し、現行版の Stage 0 とします。移行時のランタイムは各世代の一時ディレクトリ内でだけ使います。
3. 現行版の Stage 1 を作成し、元リポジトリ・移行前のコンパイラ・Stage 0 とそのソース・Rust ツールを利用できない環境で Stage 2 と 3 を比較します。[自己ビルドの検査](../compiler/self-hosting.md)と同じ入力・出力のハッシュは `compiler/out/self-hosted/stages` が指すディレクトリの `report.json` に残ります。
4. Release の Stage 3 を含むアーカイブを作り、展開した全ファイルと元の内容を突き合わせます。隔離した mise に同じアーカイブを導入し、CLI、LSP、HTTP、パッケージを検査します。候補の識別にはソースコミットと `compiler/out/dist/*.tar.gz.sha256` を使います。版表示が同じ公開版とは区別します。

## alpha.2 のビルドと公開

[モノレポ](setup.md) 直下で `mise run check-release` を実行します。[配布検証](https://github.com/naxus-lang/naxus/blob/v0.1.0-alpha.2/.github/actions/verify-sdk/action.yml) では Rust 製の初期コンパイラから自己ビルドし、Debug・Release とも Stage 2 と 3 の IR、オブジェクト、実行ファイルの一致を確認します。配布するのは Release の Stage 3 です。CLI、パッケージ管理、Rust 製 LSP と組み合わせ、隔離した mise で導入と実行を検証します。

[タグの GitHub Actions](https://github.com/naxus-lang/naxus/actions/runs/51047057848) は SDK、VSIX、両方の SHA-256 ファイルを下書きに添付し、アップロード前後の内容を照合します。公開は手動です。短縮コマンドでは SHA-256 を直接指定しません。公開後は公式サイトの `npm run test:published` で日英の[導入手順](https://naxus-lang.org/ja/docs/start)、公開物の SHA-256、サンプルの実行を検証します。

[ADR 0079](../adr/compiler/0079-sdk-llvm.md) · [ADR 0086](../adr/compiler/0086-toolchain-and-releases.md)
