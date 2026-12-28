# WEB-0023 冪等性記録と期限切れセッションの定期処理が Python 起動に依存する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #81](https://github.com/naxus-lang/naxus-docs/issues/81) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | DB 保守・再送 |
| 関連工程 | M32.5.2・M27.4・M27.13 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

アプリ 714e99f の `tools/prune/main.nx` 7–30 行は一回 500 件までを処理します。`tools/tags_server.py` 264–269 行は Python から 60 秒ごとに起動します。`apps/server/articles/article-sql.nx` 31–49、76–116 行、`apps/server/articles/article-query.nx` 15–41 行と `apps/server/auth/session-query.nx` 10–23 行は既存の Naxus 経路です。

## 影響範囲

配信中継の撤去時に定期実行も失われます。旧 PostgreSQL API の重複は PACKAGES-0005 で扱い、標準の ORM と libpq 接続は維持します。

## 改善案

アプリで既存の保守処理を再利用し、無通信時も実行できる Native のタイマーまたは独立した Naxus コマンドの起動・停止・再開を設計します。実行主体と複数個体時の調停は事前に確認します。移行は要求処理と分けます。

## 解決条件と検証方法

隔離 DB で 10 種類の更新操作の同一キー再送・内容違い、成功結果 24 時間、キー 7 日、期限切れセッション、501 件以上、実行中の行、並行実行と再起動を検査します。Article-Version を使う変更・削除の 409、他人の拒否、権限分離、確定不明時の再照会も維持します。
