# COMPILER-0008 文字コード変換を使わないファイル操作にも libiconv がリンクされる

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #7](https://github.com/naxus-lang/naxus-docs/issues/7) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 不要な外部依存 |
| 関連工程 | M32.7.4・M14・M25.6 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

macOS arm64 で `@naxus/io/files` の `Files` を注入し、`openRead` と `close` だけを使うアプリを `naxus build --release` でビルドしました。`otool -L` に `libiconv.2.dylib` が残りました。`compiler/src/native/linker/clang-linker.nx` は I/O の選択時に `-liconv` を追加します。

## 原因の仮説と影響範囲

`compiler/runtime/naxus_io.c` にバイナリ I/O と文字コード変換が同居しています。変換を使わない経路にもライブラリの準備が必要になる可能性があります。他の OS は未確認です。

## 改善案

変換の要否を判別し、必要に応じて変換処理のオブジェクトを分離します。配列のコード生成は COMPILER-0007 で扱います。

## 解決条件と検証方法

- 開閉のみ・バイナリコピー・文字コード変換ありの各例で Debug と Release のリンク入力と動的依存を照合します。変換不要な例から libiconv への直接依存を外します。
- [ファイル I/O](../../../packages/io.md)の UTF-8、UTF-16、CP932 の変換結果とエラー処理も検証します。

## 対応履歴

- 2026-12-26　M27.2（`naxus` の `9d86742`）で開閉のみの IR から `-liconv` を外した再リンクに成功しました。比較用のリンク結果では、`-liconv` の有無にかかわらず `__text` は 3,676 バイトです。変換時の動作は未検証です。
