# M25.2 プロジェクト CLI と mise による配布

Status: Accepted（ローカル配布試験）

repos: [naxus-compiler#2429de5, naxus-compiler#bd83577, naxus-lsp#f296930]

M25.2 の比較元は naxus-compiler#eeaec57。

## 決定

公式のインストール、更新、削除、複数バージョン管理は mise に任せる。独自の管理用ホーム、インストーラー、self コマンドは設けない。
macOS Apple Silicon 版は先頭に余分なディレクトリを持たない tar.gz と SHA-256 ファイルで構成する。
[M25.4](../lsp/0003-sdk-and-vsix.md) から実行ファイルは bin/naxus と bin/naxus-lsp、同じ配布ルートの runtime、packages/@naxus、licenses（[ADR 0078](0078-official-packages.md) で配置を更新） を一組とする。
mise のデータディレクトリやバージョン別の配置をソースに埋め込まない。

開発時の配布試験では mise の [http バックエンド](https://mise.jdx.dev/dev-tools/backends/http.html) でローカルの file URL と SHA-256 を指定する。
公開時には [github バックエンド](https://mise.jdx.dev/dev-tools/backends/github.html) で naxus-lang/naxus のリリース資産を取得する。
[alpha.2](../../development/release.md) では版を明示し、アセットの選択を mise に任せる。mise への短縮名登録は前提にしない。公開前のローカル試験だけでは GitHub Releases からの取得を保証しない。

M25.2.5 では Preview と Alpha のタグから検証済み SDK と SHA-256 を添付した下書きまで自動生成する。M25.4 からは VSIX とその SHA-256 を加えた計 4 ファイルを照合する。依存解決とエディタの動作確認を終えてから一般配布を始めるため、初回タグは M25.4 完了後とし、公開は担当者が手動で行う。[公開手順](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-release.md) を参照する。

## M25.2 当時のプロジェクト

M25.3 以降の設定例は [ADR 0080](0080-hierarchical-manifest.md) を参照する。以下は旧形式。

```toml
[project]
name = "hello"
version = "0.1.0"
entry = "main.nx"
```

- new は既存ディレクトリを上書きしない。名前は英数字で始まる ASCII の英数字、ハイフン、下線。version は空でない文字列。依存バージョン解決は行わない。
- check、build、run、clean はカレントディレクトリから親に向かい、最も近い naxus.toml を使う。entry は省略時 main.nx、明示時もプロジェクト内の main.nx に限定する。未定義のキーは診断する。ファイル指定の check、compile、graph、layout では従来の入口を維持する。
- 標準ライブラリと公式パッケージは既存の探索順を保ち、見つからない場合に実行ファイルの配置を基準に同梱のツリーを探す。相対 import は引き続きソースファイル基準。M25.3 以降の設定形式と CLI・LSP の共通化は [ADR 0080](0080-hierarchical-manifest.md) を参照する。
- build と run は既存の差分 IR 生成を使う。ネイティブリンクは毎回実施する。[ADR 0079](0079-sdk-llvm.md) の macOS arm64 版では開発用は -O0（C に -g を付与）、Release は -O2。プロジェクト直下の out/debug または out/release にプロジェクト名で出力する。run はプロジェクトルートで実行し、終了状態を呼び出し元に渡す。
- --link は起動ディレクトリから解決する既存の .c、.o、.a を繰り返し指定できる。既定の clang 呼び出しは macOS で xcrun --sdk macosx clang。CC を指定した場合はその実行ファイルを使う。
- clean はプロジェクト名に対応する生成物の SHA-256 を検証し、無関係なファイルを保持する。現エントリで検証できたキャッシュを削除する。ディレクトリを丸ごと消さない。

## 境界

[ADR 0006](0006-naxus-toml-proposed.md) のうちプロジェクト定義とネイティブビルドのみを採用した。
依存セクション、リモートレジストリ、ライブラリ事前コンパイルは未採用。
開発用の Python ビルド経路は既存の検証用に残す。利用者のビルド経路は Rust の CLI とネイティブツールチェーンだけで動作させる。
