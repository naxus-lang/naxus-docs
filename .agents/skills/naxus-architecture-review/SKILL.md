---
name: naxus-architecture-review
description: Naxus のアーキテクチャ、VSA の責務分離、依存方向、公開 API、コンパイラ・ランタイム・標準ライブラリの境界を評価します。構成比較、設計変更、工程の節目、全領域の定量レビューで使います。
---

# Naxus のアーキテクチャレビュー

設計課題とアーキテクチャ由来のバグは、分類済みでも解決方法が未決なら [Owner Review](https://github.com/orgs/naxus-lang/projects/1/views/2) の Solution に登録します。[課題レビューの手順](../naxus-review/SKILL.md#本人と課題をレビューする場合)に従い、本人と具体的な解決方法を決め、変更する責務・依存方向と構造検証を各 Issue に記録するまで次の課題に進みません。

バグから設計を見直す場合は[原因判定](../../../issues/README.md#バグの原因判定)に従い、発生を許した構造、同じ構造を使う経路、既存原則での防止可否、変更の要否を記録します。原因を断定できない場合は本人レビューを必須とします。

1. 対象の AGENTS.md と [入口](../../../architecture/README.md) を確認します。差分依頼では担当領域と利用側、全体依頼では表の 11 領域を対象にします。関連する Open Issue だけを開きます。Closed Issue は履歴比較や再発確認に限ります。
2. [原則](../../../architecture/principles.md)に従い、対象版、実装段階、公開契約と一つの具体的な変更を固定します。仕様・ADR、入口から出力への実装経路、試験の期待値を照合します。業務機能、処理系、OS 境界で評価単位を変えます。
3. [測定](../../../architecture/metrics.md)と [確認項目](../../../architecture/checklist.md)を使い、直接・推移的な依存と実行時の影響を分けます。比較では同じ責務を持つ製品の一次資料を参照し、現状の利点、差、移行コスト、再測定条件を示します。設計だけの対象や欠測をゼロにしません。
4. 重要度、版とパス、確認した事実、仮説、未実行の検証、改善候補、解決条件を報告します。関連する防御上の確認は [専用スキル](../naxus-security-review/SKILL.md) に渡します。実装・資料更新・コミットは依頼範囲を守ります。
5. [並行作業](../../../development/parallel.md)と[課題運用](../../../issues/README.md)に従い、[GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) で同じ設計違反は元の Issue を再開します。バグは別の Issue として関連付け、構造検証と回帰試験を独立に判定します。各 Issue に終了日と検証結果を記録します。全体評価は旧版を退避して最新版を一つに保ちます。
6. docs 直下で `python3 -B scripts/check-links.py` と `git diff --check` を実行します。測定処理を変更した場合は `python3 -B scripts/test-architecture-metrics.py` と固定版での再測定も行います。
