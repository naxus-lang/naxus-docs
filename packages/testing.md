# アプリケーションのテスト

単体テストは `src/**/*.test.nx`、外部仕様の試験は `spec/**/*.spec.nx` に置きます。private への特例はありません。単体ではコンストラクタ依存をモックに置き換え、実 SQL・DB は spec で確認します。カバレッジは単体テストが対象です。

[ADR 0081](../adr/compiler/0081-application-tests.md)
