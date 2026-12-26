---
name: naxus-review
description: Naxus の実装・設計・試験をレビューし、領域横断の技術課題を確認、登録、整理します。
---

# 技術課題のレビュー

責務分離・依存方向・他製品との構成比較は[アーキテクチャレビュー](../naxus-architecture-review/SKILL.md)、防御設計・依存の照合は[セキュリティレビュー](../naxus-security-review/SKILL.md)で確認します。

1. [課題一覧](../../../issues/README.md)から対象領域と関連工程の既存課題を確認します。通常検索では archive を除きます。
2. [担当の特定](../naxus-ecosystem/SKILL.md)に従い、現行実装、試験、仕様、採用条件を照合します。観測結果、仮説、未検証の条件を分けます。
3. 資料更新を伴う依頼では[並行作業の手順](../../../development/parallel.md)に従い、同一原因なら既存課題を更新します。新規なら[テンプレート](../../../issues/TEMPLATE.md)に根拠、影響、解決条件を記録します。
4. [検証](../naxus-verify-change/SKILL.md)後に[正式資料の更新](../naxus-update-docs/SKILL.md)を行います。終了した課題は同じ変更で archive に移し、未解決のものだけを索引に残します。
