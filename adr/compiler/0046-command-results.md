# Command の戻り値と記事更新の整合性

Status: Accepted

repos:

- naxus-compiler#951f656

## 決定

Command の戻り型は Handler が決める。生成 Bus も同じ型を返す。更新後の ID、作成日時、更新日時、バージョンが必要な場合は同じ SQL の RETURNING を使う。[読み取り接続](../dbms/0002-pg-request-transaction.md) から未確定の更新を再検索する必要はない。戻り行を使わない更新には CommandDb.execute を使える。

記事の例は作成・更新の入力を JSON にして PostgreSQL のパラメータにバインドする。更新対象は slug と version で指定し、更新できた場合に version を 1 増やす。更新が 0 行なら 409、単件取得の欠落は 404、データベースの失敗は 500 とする。トランザクションの境界は HTTP または CLI の入口に置く。

Json.encode は基本型の必須フィールドだけで構成された struct とその List を借用し、文字列を返す。入れ子の JSON や nullable フィールドは初版の対象外とする。

## 検証

`mise run aot-pg-isolated` は専用の PostgreSQL 上で記事を作成・更新し、返された日時とバージョン、競合、単件・一覧、同じトランザクションに含まれる複数更新の取り消しを検証する。
