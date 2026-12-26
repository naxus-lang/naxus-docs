# COMPILER-0010 JS のファイル出力から Native のコード生成に依存が及ぶ

| 項目 | 内容 |
|---|---|
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 出力先をまたぐ依存 |
| 関連工程 | M25.6・M26・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

naxus 9d86742 の `compiler/src/codegen/js/js-build.nx` が `driver/project-build.nx` から使う操作は `profile` と `tree` です。後者のファイルは `NativeBuild` と `codegen/llvm/emitter.nx` の `Emitter` を取り込みます。docs の `scripts/architecture-metrics.py` で JS ビルド入口から到達可能な 48 ファイル中 35 が LLVM 配下です。JS エミッタ単体からは 0 です。

## 原因の仮説と影響範囲

出力パスの決定と Native ビルドの取りまとめが同じクラスにあるため、JS 側だけの検査にも別の出力先の実装が関係します。JS 成果物への LLVM 混入やビルド時間の増加は示していません。

## 改善案

出力先の解決とディレクトリの検査を小さな共通操作に切り出し、JS と Native の両方から使います。公開前の所有権確認は保持します。

## 解決条件と検証方法

現行版と変更後で同じ依存測定を行い、JS ビルド入口から LLVM への到達を 0 にします。間接依存の再混入を検出する試験と両出力先の通常・Release・出力拒否・clean を確認します。

## 対応履歴

2026-12-26　初回アーキテクチャレビューで登録しました。
