---
name: naxus-architecture-review
description: Naxus のアーキテクチャ、VSA の責務分離、依存方向、公開 API、コンパイラ・ランタイム・標準ライブラリの境界を評価します。構成比較、設計変更、工程の節目、全領域の定量レビューで使います。
---

# Naxus のアーキテクチャレビュー

1. 対象の AGENTS.md と [入口](../../../architecture/README.md) を確認します。差分依頼では担当領域と利用側、全体依頼では表の 11 領域を対象にします。関連する active だけを開きます。archive は履歴比較や再発確認に限ります。
2. [原則](../../../architecture/principles.md)に従い、対象版、実装段階、公開契約と一つの具体的な変更を固定します。仕様・ADR、入口から出力への実装経路、試験の期待値を照合します。業務機能、処理系、OS 境界で評価単位を変えます。
3. [測定](../../../architecture/metrics.md)と [確認項目](../../../architecture/checklist.md)を使い、直接・推移的な依存と実行時の影響を分けます。比較では同じ責務を持つ製品の一次資料を参照し、現状の利点、差、移行コスト、再測定条件を示します。設計だけの対象や欠測をゼロにしません。
4. 重要度、版とパス、確認した事実、仮説、未実行の検証、改善候補、解決条件を報告します。関連する防御上の確認は [専用スキル](../naxus-security-review/SKILL.md) に渡します。実装・資料更新・コミットは依頼範囲を守ります。
5. 記録を更新する場合は [並行作業](../../../development/parallel.md) と [課題運用](../../../issues/README.md) に従います。同一原因は既存 ID に集約し、解決時は根拠と終了日を記録して同じ変更で archive へ移します。全体評価は旧版を退避して最新版を一つに保ち、領域別資料には再利用する基準だけを残します。
6. docs 直下で `python3 scripts/issues.py sync`（課題更新時）、`python3 scripts/issues.py check`、`python3 scripts/check-links.py`、`git diff --check` を実行します。測定処理を変更した場合は `python3 -B scripts/test-architecture-metrics.py` と固定版での再測定も行います。
