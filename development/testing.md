# 変更の検証

## 単体テストと外部仕様テストの配置

単体テストは実装の隣、外部仕様テストは Naxus では `spec/`、Rust 製コンパイラでは各パッケージの `tests/` に置きます。`rust-compiler/src/cli/commands/test/` は CLI のコマンド実装、`naxus-syntax/src/testing/` はテスト宣言を読み取る処理です。どちらも通常のコンパイラに組み込まれます。

| 実装言語 | 単体テスト | 外部仕様テスト | 実行 |
|---|---|---|---|
| Naxus | `src/**/*.test.nx` に `@Test()` | `spec/**/*.spec.nx` に `@Spec()` | `naxus.toml` のあるプロジェクトで `naxus test` と `naxus spec` |
| Rust | 対象モジュールの `#[cfg(test)]`。別ファイルなら実装の隣に `*.test.rs` を置き、`#[path]` で指定 | 各パッケージの `tests/**/*.spec.rs` から公開 API または CLI を呼ぶ | ワークスペースで `cargo test --workspace --locked` |

Naxus 製パーサーにも [ADR 0081](../adr/compiler/0081-application-tests.md) を適用します。単体テストは公開 API とコンストラクタ DI を使い、private への特例は設けません。仕様テストはアプリを起動し、`TestApp` で外から見える動作を検査します。両方を実行する場合は `naxus test --all`、カバレッジは単体テストだけを対象に `naxus test --coverage` を使います。

Rust 側では各 `*.spec.rs` を `Cargo.toml` の `[[test]]` に登録し、既存のターゲット名と個別実行方法を保ちます。CI では `cargo metadata` と実ファイルを照合し、未登録・重複・登録先の欠落を検出します。移動の前後でテスト名、件数、除外指定を比較します。

Rust 版との比較は `scripts/check-self-hosting.py` が担当します。単体テストの成功、起動したアプリの仕様、異なる実装の一致をそれぞれ独立して判定できます。

[試験の選択](../.agents/skills/naxus-verify-change/SKILL.md) · [探索精度の評価](discovery.md)

## 資料のリンク

docs 直下で `python3 scripts/check-links.py` を実行します。相対リンク、見出し、旧アンカーと Git 管理外の作業メモへの参照を検査します。外部 URL の疎通は対象外です。隣接 repo の資料を引数に渡すと、docs の main を指す GitHub リンクもローカルで検査できます。

```sh
python3 scripts/check-links.py ../naxus-compiler/AGENTS.md ../naxus-compiler/docs/README.md ../naxus-lsp/AGENTS.md ../naxus-benchmarks/AGENTS.md ../naxus-kickstart/README.md
python3 scripts/test-links.py
```
