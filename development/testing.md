# 変更の検証

## 単体テストと外部仕様テストの配置

単体テストは実装の隣、外部仕様テストは Naxus では `spec/`、Rust 製コンパイラでは各パッケージの `tests/` に置きます。`rust-compiler/src/cli/commands/test/` は CLI のコマンド実装、`naxus-syntax/src/testing/` はテスト宣言を読み取る処理です。どちらも通常のコンパイラに組み込まれます。

| 実装言語 | 単体テスト | 外部仕様テスト | 実行 |
|---|---|---|---|
| Naxus | `src/**/*.test.nx` に `@Test()` | `spec/**/*.spec.nx` に `@Spec()` | `naxus.toml` のあるプロジェクトで `naxus test` と `naxus spec` |
| Rust | 対象モジュールの `#[cfg(test)]`。別ファイルなら実装の隣に `*.test.rs` を置き、`#[path]` で指定 | 各パッケージの `tests/**/*.spec.rs` から公開 API または CLI を呼ぶ | ワークスペースで `cargo test --workspace --locked` |

Naxus 製パーサーにも [ADR 0081](../adr/compiler/0081-application-tests.md) を適用します。単体テストは公開 API とコンストラクタ DI を使い、private への特例は設けません。仕様テストはアプリを起動し、`TestApp` で外から見える動作を検査します。両方を実行する場合は `naxus test --all`、カバレッジは単体テストだけを対象に `naxus test --coverage` を使います。

Rust 側では各 `*.spec.rs` を `Cargo.toml` の `[[test]]` に登録し、既存のターゲット名と個別実行方法を保ちます。CI では `cargo metadata` と実ファイルを照合し、未登録・重複・登録先の欠落を検出します。移動の前後でテスト名、件数、除外指定を比較します。

## コンパイラの検証

現行版を確認するときは、変更箇所の直接の試験に加えて、必要に応じて `naxus` 直下で `mise run check-compiler-current` を実行します。直近の配布候補か `NAXUS_VERIFY_SDK` で指定した自己ホスト SDK を使います。旧コンパイラを起動せず、Debug・Release の単体・仕様、依存解決、配列と数値の実行結果、確保失敗時の解放を確認できます。

世代間の比較には `mise run check-bootstrap`、構文には `mise run check-self-hosting`、互換性の調査には `mise run survey-compat` を使います。旧版が扱えない現行入力は、旧版での正常例と、現行入力に対する既知の拒否理由を別々に検証します。現行版では出力・診断・終了状態を仕様と照合します。期待と異なる拒否や実行結果の差は調査します。

[Developer Preview](https://github.com/naxus-lang/naxus/blob/main/.github/actions/verify-sdk/action.yml) で省くのは、自己ホスト側の対象パスだけを変更した場合の旧コンパイラ単独の Cargo 試験、`check-frontend`、`check-build-id` です。比較に使う旧版のビルド、SDK、LSP と世代間比較は引き続き検証します。共通入力の変更時、比較元が不明な場合、手動実行、リリースでは全項目を実行します。

[試験の選択](../.agents/skills/naxus-verify-change/SKILL.md) · [探索精度の評価](discovery.md)

## Web の試験前に SDK を識別する

`naxus` 直下で、比較に使う各 SDK の絶対パスを `SDK` に指定します。以下のコマンドは空の一時ディレクトリを使います。

```sh
python3 -B compiler/scripts/bootstrap/test-js.py "$SDK" --preflight
python3 -B compiler/scripts/bootstrap/test-hydration.py "$SDK" --build-only
```

CLI とコンパイラの版と SHA-256、packages・runtime の内容の SHA-256、doctor と Native・JS の Release 結果を記録します。最初のコマンドは Naxus が生成したモジュールを Node.js で実行し、出力を検査します。次のコマンドは Node.js や Chrome を使わず、SSR 用 Native ソースと JS の対応、描画例の実行を確認します。ブラウザでの操作はオプションを外した通常の試験で確認します。

doctor が成功しても JS を生成できない世代があります。前提の確認に失敗した場合は比較不能と記録し、使用版と失敗した段階を照合します。同じ SDK・入力での回帰も調べ、前提の失敗を合格や試験の省略として扱いません。

## Naxus 単体での完了判定

[共通の実装原則](../architecture/principles.md#naxus-で実装する原則)に沿って、機能ごとに次の順で確認します。

1. ソースから配布物までをたどり、生成物への追記や差し替え、同梱ライブラリ、起動コマンド、子プロセス、外部サービスが担当する処理を記録します。試験入力の作成や観測に使うツールが、試験対象の処理まで引き受けていないか確認します。
2. 代替実装を外した状態でビルド・起動し、利用者の操作から結果までを検証します。正常系に加え、失敗時の振る舞いと復旧も確認します。機能の省略や試験条件の緩和で成功扱いにしません。
3. 代替実装が必要な間は、承認済みの試作でも Naxus 単体での実装は未完了です。未対応の機能と未検証の範囲を明示し、Naxus 単体での動作を前提とする配布・配備は保留します。置き換え後に機能試験を通し、既存の比較がある場合は[性能を再測定](benchmarks.md#実行構成と測定結果の扱い)します。

### 共通経路での再検証

[共通経路を改善したとき](../architecture/principles.md#共通経路の不足に対処する)は、元の再現例と既存の利用例を同じ版で検査します。旧経路や試験用の代行処理を外し、入口から生成結果、リンク内容、実行時の呼び出し先までをたどります。共通処理のシンボルが含まれるだけでは、その処理を通った証拠になりません。旧版との動作比較と、新経路だけでの成立を分けて記録します。

## 機能を使わないアプリの検証

機能の追加や共通処理の変更では、機能を使う例と使わない例を用意します。未使用でも必要な型エラーや利用制限の診断が残ること、不要な初期化やリンクが生じないことを確認します。機能試験を通した後、[未使用時の回帰判定](benchmarks.md#未使用時の回帰判定)で既存アプリへの影響を検証します。

## 資料のリンク

docs 直下で `python3 scripts/check-links.py` を実行します。相対リンク、見出し、旧アンカーと Git 管理外の作業メモへの参照を検査します。外部 URL の疎通は対象外です。隣接 repo の資料を引数に渡すと、docs の main を指す GitHub リンクもローカルで検査できます。

```sh
python3 scripts/check-links.py ../naxus-compiler/AGENTS.md ../naxus-compiler/docs/README.md ../naxus-lsp/AGENTS.md ../naxus-benchmarks/AGENTS.md ../naxus-kickstart/README.md
python3 scripts/test-links.py
```
