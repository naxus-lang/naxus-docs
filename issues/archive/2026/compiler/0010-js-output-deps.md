# COMPILER-0010 JS のファイル出力から Native のコード生成に依存が及ぶ

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #91](https://github.com/naxus-lang/naxus-docs/issues/91) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | 出力先をまたぐ依存 |
| 関連工程 | M25.6・M26・M27 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-27 |
| 終了根拠 | JS の出力入口から LLVM 配下への到達が 36 件から 0 件になり、間接依存の検出と両出力の保護を確認しました。 |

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

2026-12-27　naxus 902bd45 を基点とする修正版（macOS arm64）で確認しました。compiler/src/project/build-output.nx に出力パス解決とディレクトリ検査を移し、JsBuild、ProjectBuild、ProjectCli が共有します。docs の scripts/architecture-metrics.py の dependencies で同じ相対 import をたどると、js-build.nx からの到達は 49 件中 LLVM 36 件から 5 件中 0 件になりました。scripts/architecture/check.py は共通処理経由で LLVM を参照させると拒否します。test-js.py と独立例で JS・Native の Debug、Release、clean、管理外出力への build・clean 拒否と内容保持を確認しました。自己ビルドの Stage 2・3 は両プロファイルで IR、オブジェクト、実行ファイルが一致しました。
