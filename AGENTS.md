# Naxus の開発

対象リポジトリの AGENTS.md を確認し、依頼に合うスキルだけを直接開きます。

**Naxus 全体の実装方針**　すべてのリポジトリ・工程で[共通原則](architecture/principles.md#naxus-で実装する原則)を適用します。Naxus の不足機能は判明した時点で利用者に報告します。Python、Node.js、手書き JavaScript などによる代替には、利用者の明示的な事前承認が必要です。新しい言語仕様が必要な場合は、必要性・選択肢・現行仕様で可能な範囲を実装前に説明し、利用者の回答を待ちます。完了報告の前に[実装と実行の確認](development/testing.md#naxus-単体での完了判定)を行います。

**共通経路の不足**　共通経路で実現できない機能が判明したら、利用者に報告し、[共通経路自体を改善します](architecture/principles.md#共通経路の不足に対処する)。Naxus で書く場合も、特定のアプリや例だけが共通経路を迂回する分岐を追加しません。

並行作業の開始時・再開時は、書き込み前に[並行作業の手順](development/parallel.md)を読みます。他のセッションの差分や所有者が不明な変更は保持します。

開始・再開時に[未解決課題](issues/README.md)を確認し、担当領域と関連工程の本文だけを読みます。通常検索では `issues/archive/` を除外します。終了時は解決条件を照合し、解決・対応不要・重複の課題に終了日と根拠を記録して、同じ変更で `python3 scripts/issues.py sync` により archive に移します。移動後の参照を直し、`python3 scripts/check-links.py` で索引と配置も検査します。未検証・保留は active に残します。

機能や境界を変更する時は[領域別の入口](architecture/README.md)から担当領域の基準だけを確認し、完了時に[変更の確認項目](architecture/checklist.md)を照合します。旧評価は通常検索から除きます。

- [アーキテクチャ・責務分離・構成比較](.agents/skills/naxus-architecture-review/SKILL.md)
- [セキュリティレビュー・依存照合・配布判定](.agents/skills/naxus-security-review/SKILL.md)
- [技術課題をレビューする](.agents/skills/naxus-review/SKILL.md)
- [仕様・担当・実装を探す](.agents/skills/naxus-ecosystem/SKILL.md)
- [変更の試験を選ぶ](.agents/skills/naxus-verify-change/SKILL.md)
- [自己ビルドを再現する](.agents/skills/naxus-bootstrap/SKILL.md)
- [性能を測る](.agents/skills/naxus-benchmark/SKILL.md)
- [差分から正式資料を更新する](.agents/skills/naxus-update-docs/SKILL.md)

[現行仕様](README.md)は機能別です。用語は [GLOSSARY](GLOSSARY.md)、設計を変える場合は該当 [ADR](adr/README.md) も更新します。提案は採用済みと区別します。作業計画と引き継ぎは `.work/` に限り、完了時に確定事項を正式資料へ反映します。
