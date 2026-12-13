# コンパイル時定数は namespace に宣言する

Status: Accepted

repos:

- naxus-compiler#pending（9c60cd0 をベースに作業ツリーで検証）

従来の `let users = Schema.table(...);` では全ファイルの定数を単一の名前で管理していたため、別ファイルの同名定数が衝突した。定数の所属と利用できる範囲を明示する。

## 宣言と参照

```nx
// schema/tables.nx
import { Schema } from 'packages/naxus-db-orm/schema.nx';

namespace Tables {
  const users = Schema.table("users", {
    id: Schema.integer(),
    name: Schema.text(),
  });
}
```

利用側では `import { Tables } from './schema/tables.nx';` と書く。次の 2 通りの式は同じ型と SQL に解決する。

```nx
let a = this.pg.from(Tables.users).select(Tables.users.id, Tables.users.name).many();

let users = Tables.users;
let b = this.pg.from(users).select(users.id, users.name).many();
```

- モジュール直下の `let` を廃止し、直下の `const` と namespace 内の可変変数も許可しない。通常のメソッド内の `let` は維持する。
- ファイルごとに import した namespace を解決し、定数を宣言元・namespace・メンバー名で識別する。別の namespace に同名の定数を置ける。他のファイルが import しただけの定数や、修飾のない `users` は参照できない。
- 初版の初期化式は既存のモジュール定数で評価できる範囲に限る。外部呼び出しや DI の実体に依存する式は拒否する。ローカルの `let users = Tables.users;` はブロック内だけの別名で、再代入や実行時の値としての取り出しは認めない。
- [0031](0031-struct-field-expansion.md) の型推論と [0035](0035-expression-generic-object.md) の定数評価を維持する。定数や別名のための実行時ストレージは生成しない。

## 移行と検証

`examples/pg/schema/users.nx` を `schema/tables.nx` に移し、`examples/pg` と `examples/projection` の利用箇所を更新した。旧構文には namespace と const への書き換えを案内する。利用例は [dbms 0003](../dbms/0003-schema-catalog-query-builder.md) を参照。

修飾参照とローカル別名の型・生成 SQL の一致、別 namespace の同名定数、同一 namespace の重複定義、import 漏れ、別名のスコープ外参照、再代入を回帰テストに含める。
