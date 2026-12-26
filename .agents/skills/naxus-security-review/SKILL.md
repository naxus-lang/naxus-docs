---
name: naxus-security-review
description: Naxus の防御設計、既存の安全性試験、依存の公開アドバイザリ、配布判定を確認します。セキュリティレビュー、依存更新、工程完了、リリース前に使います。
---

# Naxus のセキュリティレビュー

1. 対象リポジトリの AGENTS.md と[運用](../../../security/README.md)、[未解決課題](../../../issues/README.md)を確認します。変更時は関連領域、月次または横断依頼では[全 11 領域](../../../security/checklist.md)を対象にします。archive は再発調査時だけ参照します。
2. 対象の HEAD、未コミット差分、SDK、配布候補を区別します。[防御設計の原則](../../../security/principles.md)に沿って設計と既存の制御を照合し、[試験選択](../naxus-verify-change/SKILL.md)から隔離環境で実行できる既存の回帰試験を選びます。実データや本番環境は使いません。
3. [依存照合手順](../../../security/dependencies.md)に従い、対象ファイル数と各データベースの読込結果を確認します。照合の失敗は未確認です。依存名・版の一致と配布物への影響を分け、詳細は公開資料に書きません。
4. 実行した試験、コード確認、過去の記録、未確認を分けて報告します。配布依頼では[配布判定](../../../security/release.md)も参照します。レビューを理由に配布や外部通知を行いません。
5. 記録を更新する場合は[並行作業の手順](../../../development/parallel.md)を守ります。公開可能な改善だけを関連 ID に結び付け、終了時は終了日・根拠を記録して docs 直下で `python3 scripts/issues.py sync` を実行します。移動先の参照を確認し、`python3 scripts/check-links.py` と `git diff --check` を通します。
