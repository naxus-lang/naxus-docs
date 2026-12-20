# M25.2 プロジェクト CLI と mise 配布試験

[公開計画](m25-release.md) · [ADR 0077](../adr/compiler/0077-mise-project-cli.md)

## 条件

macOS Apple Silicon、mise 2026.12.10、Rust 1.88.0。比較元は M25.1 compiler `eeaec57`。
対象はローカル版 `0.1.0-preview.1`。GitHub Releases の取得、公式レジストリ登録、他 OS の導入は未検証。

## 配布物

`mise run package-mise` で out/dist に macOS arm64 向け tar.gz と SHA-256 ファイルを生成する。今回のローカル検証に使ったアーカイブの SHA-256 は `fb4d62340f3b1bab0c1bb431cd86edab5ed14da00dbb21cbdb5d94c6e2e60fb0`。ツールチェーンやビルド条件で値は変わる。発行時は当該資産のチェックサムを使う。

- `mise run check-m25` が成功。空の HOME と専用の mise データ領域で、ローカルアーカイブを file URL で指定した。誤った SHA-256 ではインストールが拒否され、正しい値では成功した。別の一時 HOME で README の `mise use -g` とバージョン表示も確認した。
- 開発リポジトリ外の空白入りパスで new、check、run、build、clean を確認。Debug と Release が `Hello, Naxus!` を出力した。編集後の再実行、終了コード 7 の伝搬、管理外ファイルの保護、外部 C ソースのリンクを確認した。
- 同梱の packages と runtime で Web サンプルをビルドし、GET /api/health が HTTP 200 と本文 `ok` を返した。WebSocket のためホストの OpenSSL 3 を使用した。CLI 自身の動的リンク先は libSystem のみ。
- 既存の正常系54例は開発用 CLI で examples をリポジトリ外へコピーし、各 main.nx を entry にして Release ビルドした。全例でリンク成功。FFI は demo.c を明示し、DB 連携にはホストの pg_config と libpq を使用した。全例の実行を保証する試験ではない。

## 回帰と性能

- compiler の通常試験は234件成功、通常除外の5件も個別に成功。LSP 40件、check-examples、check-m24、aot-web-pg-isolated、aot-pg-isolated が成功。DB は一時クラスタのみ。
- M25.1 と正常系54例の IR がバイト単位で一致。bench と compiler-mini は、M25.1 の scripts/build-web.py と mise 導入版の build --release でリンク時の出力名を app に揃え、実行ファイル全体が一致した。
- `mise run perf-compare -- eeaec57 --quick --runs 11` では35項目 OK、1項目 REVIEW、2項目 RECHECK。bench のプロセス起動を含む時間が 2.030 ms から 2.229 ms に増加した（測定 ID 20261219T010313.851669Z）。
- 同条件の31回測定では34項目 OK、4項目 RECHECK（測定 ID 20261219T010407.933418Z）。bench は起動込み 1.810 → 1.891 ms、反復 55.306 → 55.552 ms。compiler-mini は起動込み 2.045 → 2.092 ms、反復 7.537 → 7.544 ms。時間の差は残っており、全項目 OK とは判定していない。全入力比較と GitHub Actions 上での新しい配布試験は未実施。
