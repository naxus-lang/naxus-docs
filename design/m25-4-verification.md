# M25.4 SDK とエディタ拡張の検証記録

[公開計画](m25-release.md) · [LSP ADR 0003](../adr/lsp/0003-sdk-and-vsix.md) · [利用者向け手順](https://github.com/naxus-lang/naxus-compiler/blob/bd83577/README.ja.md)

2026-12-19、Apple Silicon、macOS 27.2.1、mise 2026.12.10、Rust 1.88.0、LLVM 20.1.8、Node.js 24。対象は [compiler bd83577](https://github.com/naxus-lang/naxus-compiler/tree/bd83577) と [LSP f296930](https://github.com/naxus-lang/naxus-lsp/tree/f296930)。LSP 単体の CI は共有解析器を導入した [compiler 7fcfdb2](https://github.com/naxus-lang/naxus-compiler/tree/7fcfdb2) を参照する。

## ローカルでの再現手順

[開発レイアウト](dev-setup.md) で上記の compiler と LSP を同じ親ディレクトリに配置する。コンパイラの開発環境を準備し、Node.js 24 を有効化して `naxus-compiler` で実行する。

```sh
rustup component add rust-docs --toolchain 1.88.0
npm --prefix ../naxus-lsp/editors/vscode ci --ignore-scripts --no-audit --no-fund
mise run check-release
(cd out/dist && shasum -a 256 -c *.sha256)
python3 -B ../naxus-lsp/scripts/test-editor.py \
  out/dist/naxus-0.1.0-preview.1-macos-arm64.tar.gz \
  out/dist/naxus-0.1.0.vsix
```

最後のコマンドは macOS の Applications にある VS Code と Cursor を使用する。試験ごとに mise の導入先、プロジェクト、エディタのユーザーデータ、拡張機能ディレクトリを一時作成する。自動試験用のプロジェクトのみ、信頼確認を省略して起動する。

## 配布物

SDK と VSIX の SHA-256 を照合した。以下はローカルで試験したファイルの値。タグから生成する公開版は、その実行ごとに検査と照合を行う。

| ファイル | バイト数 | SHA-256 |
|---|---:|---|
| `naxus-0.1.0-preview.1-macos-arm64.tar.gz` | 19,809,892 | `40cab49671c65e5323d2b744138a67e0856ecdd695015e361183fdaf3c47002e` |
| `naxus-0.1.0.vsix` | 126,230 | `eb756cc1c66508ec58033ae0fcd09127ab5109c7789bc770abfd6af5d4a58530` |

- 隔離した mise が `naxus` と `naxus-lsp` を同じ SDK から取得し、両方が `0.1.0-preview.1` を返した。開発リポジトリ外で `@naxus/http` の定義位置がインストール済みの SDK 内にあることを検査した。
- VSIX の同梱物を 10 ファイルに限定し、言語設定、文法、起動スクリプト、権利表示を検査した。
- SDK と VSIX に対応するチェックサム、差し替えの拒否、下書きの添付物 4 件の照合を含め、公開処理の模擬試験 7 件が成功した。リリースタグ、実際の下書き作成、公開後の匿名ダウンロードは未実施。

## エディタでの検証

| 試験 | 結果 |
|---|---|
| VS Code 1.107.0 | VSIX 導入、TextMate の色分け、補完、定義ジャンプ、ホバー、引数ヒント、保存後のエラーと修正後の解除、再起動後の再検索が成功 |
| Cursor 3.35.4（互換 API 1.150.0） | 同じ項目が成功。初回は試験の完了を確認できず、失敗位置の記録を追加した再試験と最終配布物での試験は成功。初回の原因は未特定 |
| stdio の結合試験 | 複数ファイルの診断保持、テスト修正、設定変更、DI、型推論、UTF-16 の位置、パス別名、公式パッケージを確認 |

`naxus new` が生成するアプリ、サービス、単体テスト、仕様テストを同時に開き、両テストに別々の構文エラーを入力した。片方を閉じても他方の診断が残り、修正後に解除されることを確認した。拡張の起動条件はエディタ API を模擬して追加検査し、制限モードでの起動抑止、PATH へのフォールバック、設定したパスの優先、旧 SDK の検出、連続した再起動と終了を確認した。

## LSP の応答時間

SDK の LSP を起動し、`examples/web-pg/db-controller.nx` の `this.pg.scalar(...)` に対する JSON-RPC の往復を計測した。各処理の初回を除く 30 回の値で、p95 は昇順の 29 番目。エディタの描画、サーバー起動、DB への接続は含まない。

| 処理 | 中央値 | p95 |
|---|---:|---:|
| 補完 | 1.92 ms | 2.42 ms |
| 定義へ移動 | 1.87 ms | 2.02 ms |
| ホバー | 1.84 ms | 1.98 ms |
| 引数ヒント | 1.86 ms | 2.07 ms |

編集中は構文とカーソル付近の宣言を扱い、プロジェクト全体の意味解析には保存済みファイルを使う。間接参照と不完全な式では補完や定義が得られない場合がある。テスト実行 UI は M25.4.5 の範囲。

## GitHub Actions

- [LSP と VSIX](https://github.com/naxus-lang/naxus-lsp/actions/runs/50489552277) は macOS と Linux での LSP 試験、Linux での VSIX 作成・検査を実施する。
- [共有解析器](https://github.com/naxus-lang/naxus-compiler/actions/runs/50489414749) と [SDK の配布試験](https://github.com/naxus-lang/naxus-compiler/actions/runs/50489691178) は Apple Silicon 向けに実施する。エディタの実機試験はローカルで実施する。

## 回帰試験

- compiler の `cargo test --workspace --locked` は 242 件成功。通常は除外される 5 件も、`-- --ignored --skip pg_handle_lifecycle` と `mise run aot-pg-isolated` に分けて成功した。
- editor feature を有効にした `naxus-syntax` は 210 件、LSP は 41 件成功。共有解析器の件数は compiler と一部重複する。
- 全 54 サンプルで LLVM O0 と O2 のオブジェクト生成が成功した。同じ入力を M25.3 の compiler `2429de5` と今回の SDK でコンパイルし、全例の LLVM IR がバイト単位で一致した。
- mise 導入後のプロジェクト作成、ビルド、差分編集、単体テスト、仕様テスト、モック、カバレッジ、HTTP 200、外部 C 連携が成功した。
