# SDK

SDK に含める LLVM と CLI、[LSP と拡張](../adr/lsp/0003-sdk-and-vsix.md)の組み合わせを固定します。分割ビルドの引数制約は CLI と SDK で一致させます。[配布検証](../development/release.md)で利用者側の動作を確認します。

[ADR 0079](../adr/compiler/0079-sdk-llvm.md)

## PostgreSQL の依存を確認する

開発 SDK には `@naxus/schema`、`@naxus/orm`、`@naxus/migration` と [Migration CLI](cli.md#postgresql-の-migration-cli) の起動スクリプト・ソースを含めます。CLI 本体の起動と SQL の生成には libpq を必要としません。Migration の実行プログラムは呼び出し時に構築するため、`migrate init` でもリンク可能な libpq が必要です。SDK 内のバイナリは署名を検査します。`bin/naxus-migrate` は POSIX シェルスクリプトなので、元ファイルとの一致、実行権限、構文を検査します。

macOS arm64 では本体リポジトリのルートから次のように確認します。`SDK` は展開先を指します。最後のオプションを省くと libpq が必要な検査を省略します。Debug・Release ともに、利用しない import と到達しない呼び出しを含む実行ファイルを最小例と比較します。

~~~sh
python3 -B compiler/scripts/bootstrap/test-pg-sdk.py "$SDK" --libpq
~~~

## 手元で配布物を検証する

検証済みの開発 SDK を起点とするときは、次の2つを組み合わせます。`SEED` はその SDK のルートです。標準の配布検証と同じく LLVM や Rust などのビルド環境を用意します。

~~~sh
python3 -B .github/scripts/release/package-mise.py --local-seed-sdk "$SEED"
python3 -B .github/scripts/release/test-m25.py --local
~~~

Stage 2 と 3 の一致を調べ、自己ホスト版を `compiler/out/local-dist/` に作ります。既存のバージョン名を持つローカル試験用の成果物です。通常の配布先 `out/dist/` とは分けて扱います。この検査では Rust 版からの初回構築の成否は判定できません。公開前には引数なしの配布ビルドで初回構築も検証してください。
