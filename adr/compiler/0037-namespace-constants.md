# コンパイル時定数は namespace に宣言する

Status: Accepted

repos:

- naxus-compiler#de7acbc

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

## 文字列リテラルの定数（2026-12-30 追記）

```nx
namespace ErrorCode {
  const Unauthorized = "UNAUTHORIZED";
  const Missing = "項目なし";
}
```

利用側は宣言元から ErrorCode を import し、`let message = ErrorCode.Missing;` と書けます。文字列リテラルを直接書いた場合と同じ規則で値を読み出します。固定文字列を得るための DI サービスは不要です。空文字を含む文字列リテラルだけを追加し、一般の呼び出し式には広げません。同一名前空間の重複名、未定義の項目、定数への再代入を拒否します。

## スカラー値の読み出し（2026-12-26 追記）

Naxus 製コンパイラの Native 経路では、定数の初期化を検査した後、コンパイル時に値が確定するスカラーフィールドの参照を同じ型のリテラルに置き換える。定数の型を具体化する際に保持した名前、または `mapFields` が各フィールドに与えたキー・宣言順の添字・リテラルを利用できる。対象は既存の初期化式で扱う `string`、`int`、`double`、`boolean` とする。

```nx
let users = Tables.users;
console.log(Tables.users.sqlIdentifier); // users
console.log(users.sqlIdentifier);        // users
```

- 参照先の探索は使用ファイルの import から始める。初期化式の中の名前と型は宣言元ファイルの import で解決する。別名にも同じ規則を適用する。
- 引数・戻り型・展開元・変換先を照合し、欠けたフィールドや重複、型の不一致、副作用を伴う初期化式を拒否する。たとえ読み出す値が一つでも、初期化式全体の検査を省かない。
- 定数全体や変換で作った構造体を実行時の値として取り出すことはできない。`console.log(users)`、`console.log(users.id)`、別名の再代入はエラーになる。定数と別名のための実行時ストレージは不要である。

この追記は Naxus 製コンパイラでの決定である。旧 Rust 版はスカラーの直接参照も拒否する。[実装範囲と試験](../../compiler/self-hosting.md#構造体のフィールド展開とモジュール定数)を参照。

## 移行と検証

`examples/pg/schema/users.nx` を `schema/tables.nx` に移し、`examples/pg` と `examples/projection` の利用箇所を更新した。旧構文には namespace と const への書き換えを案内する。利用例は [dbms 0003](../dbms/0003-schema-catalog-query-builder.md) を参照。

修飾参照とローカル別名の型・生成 SQL の一致、別 namespace の同名定数、同一 namespace の重複定義、import 漏れ、別名のスコープ外参照、再代入を回帰テストに含める。
