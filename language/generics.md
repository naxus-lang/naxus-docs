# ジェネリクス

[ADR 0051](../adr/compiler/0051-generic-methods-and-inference.md) に言語規則と判断の理由をまとめた。

## メソッドの型パラメータ

同じ処理を複数の型に適用したい場合、通常のメソッドに型パラメータを書ける。例えば次の処理は、空のときの扱いを呼び出し元が指定できる。

```nx
class App {
  firstOr<T>(items: Slice<T>, fallback: T): T {
    if (items.length() == 0) { return fallback; }
    return items[0];
  }

  run() {
    let bytes = [u8(42), u8(7)];
    let numbers = [10, 20];
    console.log(this.firstOr(bytes.slice(0, 2), u8(0)));   // 42
    console.log(this.firstOr(numbers.slice(0, 0), -1));    // -1
    console.log(this.firstOr<int>(numbers.slice(1, 2), 0)); // 20
    return 0.0;
  }
}
```

上の 3 呼び出しに対して、生成するメソッド本体は `u8` 用と `int` 用の 2 本。スライスを作るときに要素をコピーせず、読み取った数値だけを返す。`u8(0)` を `0` に変えると、最初の引数が要求する `u8` と第 2 引数の `int` が衝突したことを診断する。

## 型引数と推論

各行の `Box` は `struct Box<T> { value: T; }` とする。

| 式・宣言 | 現行の動作 |
|---|---|
| `new Box<int> { value: 7 }` | 明示した `Box<int>` として生成 |
| `new Box<Box<int>> { value: new Box<int> { value: 7 } }` | 内側も外側も推論できる |
| `new Box { value: 7 }` | `Box<int>` を推論 |
| `new Box<Array<u8, 2>> { value: [u8(1), u8(2)] }` | 長さを含む配列型を保持 |
| 通常の `first<T>(xs: List<T>): T` | 具体型ごとに本体を検査して生成 |

[式内で完結するファクトリ](../adr/compiler/0035-expression-generic-object.md) や ORM の型推論は既にある。通常のメソッドには分岐、反復、例外、別メソッドの呼び出しもあるため、具体化した本体を通常の解析に通す。

## コンパイルの流れ

1. 解析器が struct の宣言と正規化した型引数を記録します。[開発版の整数型](types.md)では `Box<int>` と `Box<i32>` が同じ型になり、`Box<i64>`、`Box<u64>` はそれぞれ別の型になります。旧 Rust 版では `int` と `i64` が同じ型でした。`Box<Array<u8, 2>>` と `Box<Array<u8, 3>>` は異なります。生成名が既存の型と衝突したときは別の名前を割り当てます。
2. `sem/specialize.rs` が仮引数と実引数を外側から照合する。`List<Box<T>>` と `List<Box<int>>` からは `T = int` と決まる。`new Box { value: 7 }` の推論ではフィールド名を使う。明示した型引数も照合し、暗黙の数値変換は行わない。
3. `sem/check.rs` が呼び出されたメソッドの型引数ごとに本体を具体化する。型注釈、コンストラクタ、委譲先の型引数を置換し、既存の型検査と所有権検査に通す。同じ具体型での再帰では検査済みの情報を共有する。相互再帰で型引数が変わる場合も診断する。
4. 検査が終わると呼び出し先を具体化済みのメソッドに置き換える。実引数の式は呼び出し元に残り、1 回だけ評価される。JSON の生成処理は具体化済みの本体を走査して必要なデコーダを収集する。
