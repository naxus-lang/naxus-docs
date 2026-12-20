# 所有者と振る舞いで class・struct・object・namespace を分ける

Status: Accepted（`namespace` の初版の範囲は [0031](0031-struct-field-expansion.md)、実行時の `object` は [0033](0033-runtime-object.md)）

repos:

- naxus-compiler#996192c

接続を共有する `Pg` と、クエリごとに状態が変わる `PgQuery` をどちらも `class` と書くと、どちらを DI で共有してよいか宣言から読み取れない。`struct` はデータ専用のままにし、所有者とインスタンスの有無で宣言を分ける。

## 決定

- **`class`** は DI が生成・所有するサービス。利用側の `new` は不可。`App` または子スコープの入口から必要になったものだけを、そのスコープで共有する。
- **`struct`** はフィールドだけのデータ。メソッドも DI 注入も持たない。データに `this` の借用や返却の規則を持ち込まない（[0010](0010-struct-mvp.md)）。
- **`object`** はコードが `new` し、状態とメソッドを持つ。DI の注入・解決対象にしない。所有者は一つで、移動後は元の所有者から使えない。所有者の寿命が終わると所有する資源を解放し、借りた資源は解放しない。継承・循環所有・暗黙の共有所有は認めず、GC を前提としない。
- **`namespace`** はインスタンスのない処理の集合。フィールド、コンストラクタ、`this`、`new`、DI 注入はなく、`Schema.table(...)` のように呼ぶ。メソッドに `static` や `function` は書かない。通常のトップレベル `function` は導入せず、`extern function` は FFI 宣言に限る。

`@decorator()` 付きの定義とスコープ名の参照は従来どおりコンパイル時の用途で、それだけで provider は生成しない（[0016](0016-compile-time-decorators.md)、[0028](0028-di-scope-dependencies.md)）。

## ORM への適用

列定義の集合 `ColumnDefs<Row>` とテーブル記述子 `PgTable<Name, Row>` はデータだけなので、ジェネリック `struct` で表す。このために型別名 `type` や交差型 `&` は導入しない。

`namespace Schema` が列定義からテーブル記述子を作る。`class Pg` は接続を所有し、`from<Name, Row>` が呼び出しごとに独立した `object PgQuery<Name, Row>` を返す。`select` の `return this` は同じクエリの連鎖であり、所有者を増やさない。クエリは `Pg` 自体を借用し、接続ハンドルを保持しない。最初は `from` から `many` までを一つの式に限定する。結果の寿命と解放は [0032](0032-lexical-ownership-and-cleanup.md) に従う。

[0025](0025-generics-monomorph-route-a-orm.md)〜[0027](0027-official-stack-third-party-route-a.md) のクエリに必要なジェネリクスは、`object` とメソッドの型引数で表す。コンパイラに ORM 固有の名前判定を追加しない。型の変換構文や借用検査の詳細はこの決定に含めない。具体例は [Postgres ORM 目標 API](../../design/pg-orm-target-api.md) を参照。
