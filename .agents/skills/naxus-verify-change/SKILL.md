---
name: naxus-verify-change
description: Naxus の変更や不具合に対する単体、仕様、CLI・SDK・LSP 横断試験を選び、実行結果を報告します。
---

# 変更の検証

[GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) で関連する解決条件と回帰試験を照合し、未検証の課題は Open に残します。[課題運用](../../../issues/README.md)に従い、原因分類と解決方法を合意した本人レビューの結果も照合します。

機能や境界を変更する時は[構造の確認項目](../../../architecture/checklist.md)と担当領域の回帰条件も参照します。

差分と期待動作を確認します。調査だけの場合は実装の分岐、直接の試験の期待値、影響範囲を確認し、判断に必要な疑問が解消したら終了します。追加検索は未解決点に絞ります。実装・検証の依頼では必要な試験を続けます。compiler では `mise run structure -- <feature>` の implementation と tests を担当別に組み合わせます。候補がなければ[機能別索引](../../../compiler/features.md)と対象 README を確認します。

| 影響 | 最初の確認 | 追加条件 |
|---|---|---|
| 数値・シフト | `numeric` の型エラーは syntax の primitives、命令は LLVM の numeric | 共通診断なら CLI と LSP |
| 再開情報 | `async_flow` の生成側と復号側の resume 単体試験 | 実行順・失敗経路に影響すれば実行試験 |
| 並列数 | `parse_jobs` の上限は loader、CLI・SDK 境界は `scripts/architecture/test-jobs.py` | help・通常・分割・SDK の上下限を照合 |
| キャッシュ・出力 | `artifact` の無効化・失敗時の公開 | 依存変更ならクリーン生成と比較 |

試験の記述言語で候補を除外しません。対象の assertion と実行条件を読んでから選びます。Rust は Cargo.toml の登録名、Python は mise.toml の事前ビルドと実行順を確認します。上の Python 試験は `mise run check-architecture` に含まれます。Naxus は[単体と仕様試験](../../../packages/testing.md)を区別します。

[現行コンパイラの確認と旧版との比較](../../../development/testing.md#コンパイラの検証)を分けます。現行版の通常確認は `mise run check-compiler-current` で実行できます。旧版が現行のワークスペースをビルドできることは前提にしません。

障害は再現入力を固定し、直接の試験から必要な範囲に広げます。性能計測と[自己ビルド](../naxus-bootstrap/SKILL.md)は対象に含まれる場合だけ実行します。コマンド、成否、失敗箇所、未実行範囲と理由を示します。
