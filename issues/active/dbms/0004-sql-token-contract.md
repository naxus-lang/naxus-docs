# DBMS-0004 SQL 文の振り分けが C 側の列挙順と Naxus 側の数値に依存する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #21](https://github.com/naxus-lang/naxus-docs/issues/21) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | SQL の字句と実行の契約 |
| 関連工程 | M29.9 |
| 関連リポジトリ | naxus-dbms |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

naxus-dbms e442e96 の `src/sql/scanner.h` 2〜6 行は `SELECT_K=256` から列挙順で値を決めます。`src/sql/main.nx` の `execute` は 279〜281 を取引操作に割り当て、失敗中の取引で 281（ROLLBACK）を判定します。ALTER、DROP、INDEXES は 282、283、286 です。両側の値はこの版で一致しています。

## 原因の仮説と影響範囲

列挙途中への追加は後続の番号を変えます。更新の漏れが複数の文や失敗時の取引復帰に及ぶため High とします。現在の誤実行やデータ破損を観測したものではありません。

## 改善案

文の種別を一つの定義から両側で参照するか、境界で名前付きの判定を使います。外部プロトコルの版や保存形式と内部トークンの番号は区別します。

## 解決条件と検証方法

文ごとの種別の対応を自動照合します。列挙に文を追加した時のずれを検出し、取引失敗からの ROLLBACK、DDL、索引、従来の SQL 入口を `tests/server/check_sql_transactions.py`、`check_sql_alter.py`、`check_sql_indexes.py`、`check_sql.py` で再検証します。

## 対応履歴

2026-12-26　初回アーキテクチャレビューで登録しました。

2026-12-26　M29.9.7.1 で [文の振り分けの自動照合](../../../development/dbms/sql.md#m2997-権限中断復旧互換性)を追加しました。`tests.unit.check_sql_tokens` は App.execute の比較値と scanner.h の列挙値を照合し、ROLLBACK の直前に試験用の列挙子を挿入した場合のずれを検出しました。指定4本の回帰は Debug・Release とも合格しました。数値の二重管理は残ります。定義の一元化とその後の再検証は別工程とし、課題を継続します。
