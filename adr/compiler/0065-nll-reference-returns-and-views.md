# 最後の使用までの借用、参照返却、view

Status: Accepted

repos: [naxus-compiler#4435c83, naxus-lsp#0cec59e]

## 目的

[ADR 0064](0064-lexical-references.md) の明示的な借用を、余分なブロックを作らずに終了できるようにする。大きな行やその一部を複製せずにヘルパーから返し、複数の借用値を同期処理にまとめて渡せるようにする。従来の引数渡しとコレクションの値コピーの意味は維持する。

## M17.5 の決定

```nx
x(p: MutRef<Position>): MutRef<int> {
  return &mut p.x;
}

first(rows: Ref<List<Position>>): Ref<Position> {
  return &rows[0];
}
```

```nx
let n = this.x(&mut p);
*n = 7;
console.log(p.x);

let row = this.first(&rows);
console.log(row.x);
rows.pop();
```

- 名前付きの Ref、MutRef、Slice、view を最後に使う文まで、その借用元を保護する。上の例で pop を row.x の前に移すとエラーになる。所有者の破棄や例外時の解放は従来のスコープ規則に従う。
- 明示的な参照引数自身や、そのフィールド、配列要素、List の struct 行への参照を返せる。MutRef の返却には可変参照の由来が必要。通常の値引数、ローカル所有値、一時値、view からの参照返却は禁止する。ヘルパーや参照ローカルを経由しても同じ規則を適用する。
- 呼び出し側は戻り値を使用する間、明示的な参照引数の候補をすべて保護する。例えば二つの行から片方を選ぶ処理では、どちらの所有者も移動できない。関数本体の解析結果を公開シグネチャに含めず、明示的なライフタイム引数を導入しないための保守的な選択である。参照経由の再借用では元の参照への競合するアクセスも禁止する。
- メソッド内で借用の保持が必要になった時点で、構文木を後ろから調べる。if と match は後続経路の集合を合併し、return と throw では通常の後続を切る。for は更新式と次の反復を含め、集合が変わらなくなるまで計算する。借用先から元へ依存関係をたどり、間接的に必要な借用も残す。
- 文の内部では引数の評価順を考慮し、入れ子の呼び出しが返す参照も後続引数の評価中に保護する。式の途中での最短の終了位置までは求めない。従来の暗黙の非コピー型フィールド借用や match の束縛には既存の制限が残る。

## M17.6 の決定

```nx
view PositionView {
  point: Ref<Position>;
  title: Ref<string>;
  data: Slice<int>;
  count: int;
}
```

```nx
let summary = new PositionView {
  point: &p, title: &title, data: values.slice(0, 2), count: 2
};
this.show(summary);
```

- view は読み取り用で、非 nullable の Ref、Slice、数値、boolean をフィールドに持つ。全フィールドを一度ずつ指定する。MutRef、生ポインタ、所有する string やコレクション、他の view は保持できない。
- ローカルで構築し、同期メソッドの引数に渡せる。フィールドを取り出した後も借用元を追跡する。view の再代入、返却、通常の struct・object・List・Map への格納は禁止する。長く保持する場合には所有する値を作る。
- 所有する struct と別に型を登録し、レイアウト公開や所有者の解放計画から分離する。LLVM 上では呼び出し元のスタックにフィールドを並べ、メソッドにはそのアドレスを渡す。参照は ptr 一つ、Slice は ptr と i64。借用管理用のヒープ確保や参照カウントは追加しない。

## 検証

naxus-compiler の `examples/views/main.nx` と [検証記録](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/compiler-next.md#m175m176-の検証) を参照。
