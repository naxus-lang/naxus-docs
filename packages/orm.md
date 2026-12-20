# PostgreSQL のクエリと行型

[非同期プール](postgres.md)とクエリの型検査は別の責務です。実例は `naxus-compiler/examples/pg/` にあります。

## 現在の実装と残る制約

- スキーマ専用の登録処理とテーブル・列の専用型は廃止した。モジュール定数から具体的な struct を作り、メソッド名は宣言から解決する。列の選択順に匿名行型を構成し、`List<UserRow>` とはフィールド名・型・順序を照合する。
- `namespace` は定数を作る `return new` に限る。ジェネリック `object` は実行時の値にはせず、ファクトリの戻りを同じ式で読む（[0035](../adr/compiler/0035-expression-generic-object.md)）。クエリ以外の任意のメソッドや、`new` したジェネリック object の保存は未対応。
- [フィールド展開](../adr/compiler/0068-record-fields.md)を使って投影行を生成する。トランザクションの開始と終了はデコレータ定義が名指す依存とメソッドである。
- アプリから unsafe を使用する必要はない。パッケージが列の長さと借用期間を確認し、必要な文字列を複製する。

## リグレッション

- `mise run nx-pg` — `examples/pg/main.nx` のコンパイル。`mise run aot-pg-isolated` は一時 DB で検証する。
- `mise run build` 後の `mise exec -- target/debug/naxus compile examples/pg-http/main.nx` — スカラー SQL + HTTP（別経路）

[クエリ構築の判断](../adr/dbms/0003-schema-catalog-query-builder.md) · [型付きの行変換](../adr/dbms/0004-direct-libpq.md)
