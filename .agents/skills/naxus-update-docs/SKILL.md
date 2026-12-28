---
name: naxus-update-docs
description: Naxus の実装差分や作業メモから確定した仕様を機能別の正式資料に反映し、古い記述、リンク、コミット対象を確認します。
---

# 正式資料への反映

[課題運用](../../../issues/README.md)に従い [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) に記録します。仕様・設計・工程表は docs に残し、課題本文と進捗は GitHub に集約します。終了日と検証根拠を Issue に記入してから Close します。

1. 対象 repo ごとに `git status -sb`、`git diff --stat`、`git diff --cached --stat` を確認します。コミット済みなら対象の基点と比較します。未追跡の仕様・テストと依頼範囲を確認し、既存の手元変更を保持します。
2. 変更したシンボルとテストの期待値から、利用者に見える動作、内部の制約、設計理由を分けます。`.work/` の該当箇所は実装・実行結果と照合します。提案や未確認の結果は現行仕様に含めません。
3. 下表で担当を選び、同じ機能の既存ファイルを優先します。関連語と旧名称で逆参照も検索し、重複説明はリンクにします。

| 内容 | 更新先 |
|---|---|
| 構文・型・制約 | [言語](../../../language/README.md) |
| 解析・生成・依存方向 | [コンパイラ](../../../compiler/README.md) |
| API・CLI・SDK | [パッケージ](../../../packages/README.md)・[ツール](../../../tooling/README.md) |
| 試験・測定・配布 | [開発](../../../development/README.md) と担当 repo の README・mise |

4. 設計変更は[ADR の同期規則](../../../adr/common/0002-adr-and-implementation-sync.md)に従います。新語は用語集、達成状況は ROADMAP、ファイルの追加・移動は該当索引と旧リンクに反映します。障害修正だけなら既存仕様で説明できるか確認します。
5. docs 直下で `python3 scripts/check-links.py`、変更した各 repo で `git diff --check` を実行します。作業メモ・引き継ぎ・生ログを追跡対象に含めません。反映先、根拠となる試験、未確認事項、更新不要ならその理由を報告します。コミットや公開は別途指示に従います。
