# PostgreSQL

同期 Pg と QueryDb に加えて[非同期プール](../adr/dbms/0005-async-pool.md)を利用できます。トランザクション中は同じ接続を保持し、終了時に返却します。SQL と libpq の処理はパッケージが担当します。接続のキャンセルと結果の解放を検証します。[ORM の行型](orm.md)も参照してください。

[ADR 0024](../adr/compiler/0024-pg-datasource-lifecycle.md)
