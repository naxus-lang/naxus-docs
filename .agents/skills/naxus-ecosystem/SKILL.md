---
name: naxus-ecosystem
description: Naxus の仕様調査、設計変更、実装担当と関連 ADR の特定に使います。
---

# 担当を絞る

[GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) から対象領域と関連工程の未解決課題を確認します。[運用](../../../issues/README.md)と[領域別のレビュー基準](../../../architecture/README.md)を参照します。

1. compiler で `mise run structure -- <feature>`。整数 numeric、再開 async_flow、並列数 parse_jobs、生成物 artifact、オーバーロード overload。引数なしで一覧、未登録なら[索引](../../../compiler/features.md)。
2. `--package` は naxus-syntax（構文・型・診断）、naxus-codegen-llvm（命令）、naxus（CLI）、naxus-self（Naxus 製コンパイラ）。必要なら `--implementation`、`--tests`、`--adr` で絞ります。表示・通信は LSP、公式パッケージは compiler の `packages/@naxus/` です。
3. 役割名で実装と直接の試験を選び、分岐と期待値を確認します。診断文・上限などを変えるときは旧表記や定数名で言語を限定せず参照先を一度検索します。影響範囲を説明でき、結論を左右する疑問がなければ直ちに調査を終えます。
4. 追加検索の前に未解決点を一つ定め、該当ファイルと行に絞ります。境界をまたぐ場合は両側を照合します。[仕様](../../../README.md)・ADR は規則の確認や変更に必要な節だけを読みます。Proposed は未採用、新しい公開仕様は合意後に扱います。

必要な場合だけ[自己ビルド](../naxus-bootstrap/SKILL.md)・[検証](../naxus-verify-change/SKILL.md)・[測定](../naxus-benchmark/SKILL.md)・[資料更新](../naxus-update-docs/SKILL.md)へ進みます。
