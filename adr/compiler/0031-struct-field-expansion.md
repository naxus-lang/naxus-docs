# ジェネリック struct のフィールド展開と型の逆推論

Status: Accepted

repos:

- naxus-compiler#996192c

## 背景

同じフィールド集合から、値の型だけが異なる複数の struct を作りたい。フィールドを二重に定義すると追加や変更を見落とす。特定のパッケージの型名をコンパイラに登録すると、別のパッケージから同じ仕組みを使えない。

## 決定

```nx
struct Wrapped<Row> {
  enabled: boolean;
  ...Row: Box<_>;
}
```

- `...Row;` は型パラメータ `Row` に渡した具体的な struct のフィールドを、書いた位置に宣言順で展開する。
- `...Row: Box<_>;` は同じ名前と nullable 属性を保ち、`_` を各フィールドの型に置き換える。`Row` が `{ id: int, name: string }` なら `enabled: boolean`、`id: Box<int>`、`name: Box<string>` の順になる。
- 変換先は `_` を一つ含むジェネリック struct。展開元が struct でない場合、重複するフィールド、型引数の不一致、循環する値の埋め込みはエラーとする。`List` / `Map` を `_` に渡す変換は初版の対象外。
- 展開後は通常の struct として単態化する。キーの改名や選別は行わず、型別名・交差型・`keyof`・`as` を必要としない。`mapFields` は値を作る式であり、struct にメソッドを追加する機能ではない。

## パッケージでの利用

`ColumnDefs<Row>` の宣言が `...Row: ColumnDef<_>;` だけなら、各 `ColumnDef<T>` から `T` を取り出して `Row` を逆推論できる。`PgTable<Name, Row>` は `sqlIdentifier: Name` と `...Row: Column<Name, _>;` を持つ。`Name` には文字列リテラルを保持し、実行時のフィールドは `string` とする。同じ行構造でも `"users"` と `"posts"` を区別でき、テーブル型自体を再帰的に渡す必要がない。別 DB の同名・同構造のテーブルはこの方式では区別できない。

列を選んだ結果は、選択順のフィールドからなる匿名 struct の `List`。名前付き struct の `List` 注釈とはフィールド名・順序・型を照合する。テーブルの変数名を型名として解決したり、専用の行型を登録したりしない。

## Native の通常メソッドへの引き渡し

`mapFields` から得た定数とその列を、型引数が確定した通常メソッドの引数としても渡せる。[式の子スコープ](0029-lexical-child-di-boundaries.md) の例では、`from` の引数は `PgTable<string, UserRow>`、`select` の引数は `Column<string, int>` と `Column<string, string>`。定数を値に展開するときに宣言の一致と行の名前・順序・型を検査する。列は引数ごとに宣言と値の型を検査する。

この例では名前の型を明示的に `string` に広げるため、個別の列が同じテーブルから来たことまでは保証しない。戻り値の型は通常のメソッド宣言から決まる。任意の列集合から戻り値を推論する仕組みはこの例に含めない。

## 初版の範囲

[0030](0030-class-struct-object-namespace.md) の `namespace` は、引数なしの記述子生成と、名前リテラル・フィールド集合を受け取る `return new` と `mapFields` に限定する。`object` は一つの式で完結するクエリビルダーのみ（実行時の `object` は [0033](0033-runtime-object.md)）。任意の関数のコンパイル時実行や汎用の所有権管理は含まない。

旧スキーマ登録と専用のテーブル・列型は廃止した。チェインの形の検査、SQL の畳み込み、JSON 取得と接続処理にはまだ Postgres 専用の実装が残る。これらを汎用機能へ移す方針は [0027](0027-official-stack-third-party-route-a.md) に従う。
