---
name: naxus-bootstrap
description: Naxus 製コンパイラの自己ビルドを再現し、Stage 2・3 の生成物や共通試験の差を調査します。
---

# 自己ビルドの検証

mise タスクは `naxus` 直下で実行します。コンパイラのソースは `compiler/src/` にあります。世代の定義は [ADR 0084](../../../adr/compiler/0084-compiler-bootstrap.md)、対応範囲は[セルフホスティング](../../../compiler/self-hosting.md)で確認します。

1. macOS arm64 で `mise run check-bootstrap-stages`。表示された Evidence ディレクトリの `report.json` に入力ハッシュ、環境、実行引数、各段階の結果が残ります。隔離が拒否された場合は実行権限を確認します。隔離を外した結果は別扱いです。
2. Debug と Release の各組で Stage 2・3 の `main.ll`、`main.o`、`naxus` をこの順に比較します。最初の差から追います。IR は `mise run structure -- llvm --package naxus-self`、LLVM のロード、最適化、リンク対象と比較試験は `bootstrap` で絞ります。
3. 実行ファイルだけ違えば `cmp -l` と `otool -l` で差の位置、UUID、署名範囲を照合します。元のハッシュを残し、原因未確認の差を除外しません。
4. 共通例の出力、終了状態、診断、生成物とファイルの副作用を確認します。[現行コンパイラの検証](../../../development/testing.md#コンパイラの検証)には `mise run check-compiler-current`、旧 Rust 版との比較には `mise run check-bootstrap`、構文変更には `mise run check-self-hosting-generated` を使います。

基点と未コミット差分の有無、世代・プロファイル別の一致範囲、最初の不一致または未検証項目を報告します。
