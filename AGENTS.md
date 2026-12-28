# Naxus の開発

未公表の脆弱性が疑われる場合は[非公開の窓口](SECURITY.md)と[Security Advisory の運用](security/README.md#記録先)を優先します。公開の Issue、Project、コミット、CI ログには詳細を残しません。

対象リポジトリの AGENTS.md を確認し、依頼に合うスキルだけを直接開きます。

**Naxus 全体の実装方針**　すべてのリポジトリ・工程で[共通原則](architecture/principles.md#naxus-で実装する原則)を適用します。Naxus の不足機能は判明した時点で利用者に報告します。Python、Node.js、手書き JavaScript などによる代替には、利用者の明示的な事前承認が必要です。新しい言語仕様が必要な場合は、必要性・選択肢・現行仕様で可能な範囲を実装前に説明し、利用者の回答を待ちます。完了報告の前に[実装と実行の確認](development/testing.md#naxus-単体での完了判定)を行います。

**共通経路の不足**　共通経路で実現できない機能が判明したら、利用者に報告し、[共通経路自体を改善します](architecture/principles.md#共通経路の不足に対処する)。Naxus で書く場合も、特定のアプリや例だけが共通経路を迂回する分岐を追加しません。

並行作業の開始時・再開時は、書き込み前に[並行作業の手順](development/parallel.md)を読みます。他のセッションの差分や所有者が不明な変更は保持します。

開始・再開時は [共通の GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) で既存の Issue 番号・対象領域・工程を確認します。[運用手順](https://github.com/naxus-lang/naxus-docs/blob/main/issues/README.md) と [Naxus Development](https://github.com/orgs/naxus-lang/projects/1) を参照します。新規課題は naxus-docs に集約し、管理する課題には `[Compiler] Short English title` のように領域名を付け、英語の要約、日本語の詳細、英語のラベルを使います。番号は GitHub が付けます。外部報告の領域名は受付後に補い、移行済みの旧 ID は本文に残します。公開できない内容を転記しません。

[課題運用](issues/README.md)を正本に、GitHub Issue に解決条件と検証結果を記録します。Project は Milestone と Phase を分け、分類・解決方法の合意と実装状態を区別します。ローカルの旧台帳を手で更新しません。設計課題とバグは独立に検証し、同じ設計違反の再発では元の Issue を再開します。

**バグ修正の前**　[原因判定](issues/README.md#バグの原因判定)に従います。AI が原因を切り分けられない場合は例外なく[本人レビュー待ち](https://github.com/orgs/naxus-lang/projects/1/views/2)に登録し、判断材料を利用者本人に示して明示回答を待ちます。再現と調査は継続できます。回答前の分類確定・修正・終了、別の AI による代行は禁止します。アーキテクチャ由来は根本原因と同じ構造の他経路を調べ、設計の見直しと構造検証を行います。

**本人との課題レビュー**　[設計課題とアーキテクチャ由来のバグ](issues/README.md#設計課題とアーキテクチャ由来のバグの本人レビュー)は分類済みでも解決方法の本人レビューに登録します。継続中の課題を優先し、それ以外は GitHub の番号が小さい順に 1 件ずつ扱います。分類だけの合意では次の課題に進みません。本人が選んだ具体的な解決方法と検証方法を各 Issue に記録します。レビュー完了後も実装と検証が済むまで課題は未解決です。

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
