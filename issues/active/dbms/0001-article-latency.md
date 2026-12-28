# DBMS-0001 記事取引の PostgreSQL 比較に未達条件が残る

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #18](https://github.com/naxus-lang/naxus-docs/issues/18) です。

| 項目 | 内容 |
|---|---|
| 種別 | 性能 |
| 状態 | Open |
| 重要度 | High |
| 分類 | 性能 |
| 関連工程 | M29.5・M29.7 |
| 関連リポジトリ | naxus-dbms |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

development/dbms/article-commit.md の入替試験では 36 条件中 35 条件が未達でした。development/dbms/operations.md でも M29.5 の追加性能検証は休止中です。

## 影響と未確認事項

過去の試作の比較です。後続の実装全体の性能はこの数字から判断できません。

## 解決条件と検証方法

再開時に対象版を固定し、development/dbms/architecture.md の採用条件に沿って規模・操作・指標ごとに再測定し、全条件の達成を確認します。
