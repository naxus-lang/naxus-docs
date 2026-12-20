# HTTP サーバー

同期の Http.serve と非同期サーバーは生成経路が異なります。非同期サーバーは既定で 4 ワーカーです。接続ごとに同じワーカーで再開し、同一接続の要求は順番に処理します。要求スコープと [DB 接続](postgres.md)の返却を確認します。

[ADR 0076](../adr/compiler/0076-web-application.md)
