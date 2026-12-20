# M25 初回公開計画

[マイルストーン一覧](compiler-next.md#マイルストーン一覧) · [M24 の検証記録](compiler-next.md#m24-の測定) · [M26 以降の計画](compiler-next.md#m26-以降の計画)

**M25.5 Alpha 公開完了。** Apple Silicon Mac では [公式サイトの導入手順](https://naxus-lang.org/ja/docs/start) に従い、mise で SDK を導入できる。[M25.1 のソース公開](m25-verification.md) と [M25.5 の配布検証](m25-5-verification.md) に対象と結果を記録した。

初めて Naxus を使う人が、コンストラクタ DI を使ったプログラムを実行し、続いて HTTP API を起動できることを最初の目標とする。DB を用意せずに両方を試せるようにする。

## 実施順と完了条件

| 段階 | 作業 | 完了を確認する方法 |
|---|---|---|
| M25.0 公開範囲 | 公開するリポジトリと履歴、ライセンス、第三者の権利表示を確認。認証情報、個人情報、内部向け資料を点検する | 対象ごとに公開する版とライセンスを記録し、README の手順が非公開のファイルに依存していないことを確認 |
| M25.1 Developer Preview | 既知の診断不一致を修正。README 冒頭に導入手順、実行例、制限、問題の報告先を置き、回帰検査を CI で実行する | 下記の検証後にソースを公開。ログインしていない利用者が取得し、同じ出力を再現できた時点で初回公開完了 |
| M25.2 CLI・配布 | [mise でのインストール](../adr/compiler/0077-mise-project-cli.md)、バージョン表示、プロジェクト作成、検査、実行、ネイティブビルドを整える | 配布物と明記した前提ツールだけで、別ディレクトリから新規プロジェクトを作成し、実行結果と終了コードを確認 |
| M25.2.5 配布自動化 | Preview・Alpha 用のタグで GitHub Releases の下書きを生成する | SDK 導入、異常系、ノート生成を検証。タグで作成した下書きの内容を再取得して照合 |
| M25.3 パッケージ | [公式パッケージの配置と import](../adr/compiler/0078-official-packages.md)、[naxus.toml と内部パスの解決](../adr/compiler/0080-hierarchical-manifest.md)を CLI と LSP で揃える | 開発用の隣接リポジトリがない環境で HTTP サンプルが動き、依存先が欠けた場合は同じ import 箇所に診断が出る |
| M25.4 エディタ | [言語サーバーを SDK に同梱](../adr/lsp/0003-sdk-and-vsix.md)し、VS Code と Cursor 用の VSIX を作成する | [最終配布物で検証済み](m25-4-verification.md)。色分け、補完、定義ジャンプ、ホバー、引数ヒント、保存後の診断と解除、再起動を確認 |
| M25.5 Alpha 公開 | `naxus-lang.org` に導入・サンプル・報告先を掲載。既知の制限は README とリリースノートに記載。検証した版のタグ、リリースノート、配布物、チェックサムを公開する | 公式サイトの手順に従い mise で配布物を取得して整合性を確認し、新規プロジェクトと HTTP API を実行できれば M25 完了 |

## 最初に公開する範囲

- **対象**　Developer Preview の入口は `naxus-compiler` 単体。標準ライブラリ、公式パッケージ、ランタイム、サンプルを含める。初回導入はコンパイラの README だけで完結する。
- **環境**　まず既存の `mise.toml` が LLVM を固定している macOS Apple Silicon で、空の作業ディレクトリから確認する。Linux はアプリの実行検証とコンパイラの導入検証を区別し、配布対象は実際に導入から確認できた環境に限る。
- **公開方法**　既存の公開リポジトリの履歴を保持し、main に追加した。コンパイラ・共有解析器・開発用ツール・文書は Apache-2.0、ランタイム・標準ライブラリ・公式パッケージ・サンプルは MIT とする。英日 README に AI の活用と開発者の役割を明記する。Preview の時点で、互換性が変わり得ること、未対応機能、検証済み環境を明記する。

## Developer Preview の HTTP 公開条件

DB なしで DI の出力と終了コード、HTTP 200 と本文 `ok`、正常停止を確認する。macOS で256接続を一斉に開始した場合の失敗は英日 README に記載した既知の制限として扱い、M25.1 の公開条件から外す。通常の HTTP 回帰検査は維持する。Alpha では [Linux との比較](m25-5-verification.md#http-の同時接続) を実施した。Beta では過負荷時の動作、Stable では本番運用の性能と信頼性の基準を検証する。[再現条件と測定結果](m25-verification.md#http-の未解決事項)を引き継ぐ。

## M25.1 で公開したソース

- [compiler eeaec57](https://github.com/naxus-lang/naxus-compiler/tree/eeaec57) に英日 README、ライセンス、診断修正と CI を収録した。
- [LSP 1e69b66](https://github.com/naxus-lang/naxus-lsp/tree/1e69b66) で同じ診断をテストする。エディタ拡張は M25.4 で VSIX を作成した。
- 既存のタグと履歴はそのまま保持する。特定版を再現するには通常の clone 後、ビルド前に `git checkout --detach eeaec57` を実行する。

## M25.1 の検証

比較元は M24 の compiler `5f0ff06`、LSP `9aee722`、docs `e80c0fb`。公開候補のコミット、OS・CPU、ツールの版、実行した検査と未検証項目を記録する。

1. **診断を揃える。** `note?: string` を持つ `Row` で `let v = a.note; v = b.note;` を検査する。M24 では `check` が成功し、`compile` が「nullable への代入は MVP 未対応です」で失敗する。[ADR 0021](../adr/compiler/0021-nullable-struct-fields.md) に従い共有の意味解析で拒否する。CLI と LSP の結果が一致する回帰テストを残す。
2. **初回実行を再現する。** 新しく取得した `naxus-compiler` で `mise trust`、`mise install`、`mise run doctor`、`mise run build`、`mise run aot` の順に実行する。`examples/main.nx` が `naxus` を出力し、終了コードが 0 になることを確認する。
3. **HTTP を試す。** Python 3 と OpenSSL の libcrypto を用意し、`python3 -B scripts/build-web.py examples/web/main.nx -o out/web/app` でビルドして `out/web/app` を起動する。別の端末から `curl -fsS http://127.0.0.1:19084/api/health` で `ok` が返ることを確認して停止する。
4. **開発側で回帰を確認する。** compiler の `mise exec -- cargo test --workspace --locked`、`mise run check-examples`、`mise run check-m24` と LSP の `mise run test` を実行する。DB の検証は `mise run aot-web-pg-isolated` を使い、既存 DB を変更しない。実行性能に影響する修正は [共通の測定方針](../adr/common/0007-performance-measurement.md) に沿って M24 と比較する。

## M25.2 CLI と mise 配布

[ADR 0077](../adr/compiler/0077-mise-project-cli.md) に従い、mise のみを公式の導入経路とする。M25.2～M25.4 のローカル試験では `0.1.0-preview.1` を使用した。CLI と同梱ライブラリの導入は[ローカルの配布物で検証した](m25-2-verification.md)。M25.5 で [Preview バイナリの公開と匿名導入](m25-5-verification.md#github-releases-からの導入) を確認した。

- `mise run package-mise` で macOS arm64 のアーカイブと SHA-256 ファイルを out/dist に作成する。
- `mise run check-m25` で隔離した mise に導入し、チェックサム不一致の拒否、CLI の出力と終了コード、保護対象ファイルの保持、HTTP と外部 C 連携を検証する。
- 通常の開発では `naxus new hello` で作成し、hello 内から `naxus check`、`naxus run`、`naxus build --release` を実行する。

## M25.2.5 配布自動化と初回公開手順

1. ブランチへの push と PR では通常の CI と `mise run check-release` を実行する。SDK と VSIX を Actions の成果物としてアップロードしない。ローカルでも同じタスクで下書き作成を模擬できる。
2. M25.3 の依存解決と M25.4 の VSIX の検証が完了したら、公開対象の README と既知の問題を更新し、main に含まれる検証済みコミットに CLI の版と一致するタグ（初回 `v0.0.1-preview.1`）を付けて push する。タグ自体は公開される。
3. compiler の `.github/workflows/release.yml` が検証を再実行し、GitHub Releases のプレリリース下書きに macOS arm64 用 SDK の tar.gz、VSIX と各 SHA-256 ファイルを添付する。4 ファイルを再取得して試験済みのファイルとバイト単位で照合する。版の不一致、タグの移動、同名の下書き・公開版があれば作成を中止する。
4. 失敗時は公開せず、Actions ログと下書きの状態を確認する。書き込み前の一時障害なら同じ実行を再試行できる。途中まで作成された下書きは担当者が内容を確認して整理する。公開済みの版は上書きせず、新しい版を発行する。
5. CI 成功後、担当者がタグのコミット、添付物、チェックサム、導入手順、既知の制限を確認し、プレリリースとして手動公開する。認証情報とキャッシュのない環境でノートの mise コマンドを実行し、版、doctor、新規プロジェクト、HTTP API を検証して結果を記録する。
6. Preview の匿名導入を確認してから同じ手順で Alpha を公開する。公開されたファイルの SHA-256 を `naxus-website/content/site.json` に設定し、英日両方の導入ページを切り替える。Worker の配信完了後に `npm run test:published` で実際のページを検証する。

## Naxus アプリケーションのテスト基盤

### Repository の検証方針

- `src/**/*.test.nx` では Repository 本体を呼び出し、DB 操作の引数に応じてモックが返す値を指定する。例えば検索結果が空のときのエラーや、取得した行の変換を検証する。モックは SQL を解釈せず、PostgreSQL を起動しない。
- `spec/**/*.spec.nx` では PostgreSQL を使うアプリケーションの外部仕様を、隔離したテスト用 PostgreSQL に接続して検証する。検索条件、制約、トランザクションが結果に反映されることを確認する。
- 簡易インメモリ SQL エンジンは M25 の対象外とし、Naxus DB の設計時に再検討する。

### M25.3 のテスト実行基盤

[ADR 0081](../adr/compiler/0081-application-tests.md) に配置・実行範囲・モック・計測の決定を記録した。
`naxus new` が単体テストと仕様テストを生成する。`naxus test --all` は両方を実行し、`--coverage` では単体テストの到達率だけを集計する。
配布試験では新規プロジェクト、非同期ケース、モック、private 参照の拒否、CLI と HTTP の外部仕様、CI 用の出力を確認する。
外部パッケージの取得、DB の自動構築、テスト用 SQL エンジンは対象に含めない。

## M25.4 エディタ

[SDK と VSIX の検証記録](m25-4-verification.md) に導入条件と確認した範囲を記載した。SDK に同梱する言語サーバーは CLI と同じ版を表示する。拡張は VS Code と Cursor で共通の VSIX を使う。Marketplace と Open VSX への登録は保留とする。テストは CLI の `naxus test` と `naxus spec` で実行する。

## M25.5 公式サイトと Alpha

[共通 ADR 0008](../adr/common/0008-alpha-site-and-installation.md) に従い、2026-12-20 に [Preview v0.0.1-preview.1](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.0.1-preview.1) と [Alpha v0.1.0-alpha.1](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.1.0-alpha.1) を順に公開した。どちらも GitHub Releases のプレリリースで、VSIX は `0.1.0`。Alpha には HTTP テンプレートを同梱した。Angular と NGXS を使用した英日サイトを Cloudflare Workers で配信し、[本番からの匿名導入](m25-5-verification.md#本番サイトの検証) と Preview からの更新を確認した。

## Alpha までの設計事項

- M25.3 で entry の自動検出・明示指定、[paths] とプロジェクト探索を LSP と共有する。ビルド設定は [build] を共通とし、[build.debug] と [build.release] で上書きできる。`[dependencies]` と `[dev-dependencies]` は外部パッケージに限定する。中央レジストリ、リモート依存のバージョン解決、ライブラリの事前コンパイルは後続候補とする。
- 配布時は [naxus-syntax のリリース方針](../adr/common/0003-naxus-syntax-release-policy.md)に沿って CLI と LSP が使う解析器の版を揃える。コンパイラ本体の Alpha タグと共有クレートのタグを区別し、組み合わせを記録する。

公式サイトの初版は静的ページで公開できる。Naxus Frontend、自作 DBMS、独自 IDE、全 OS への対応は M25 の完了条件に含めない。
