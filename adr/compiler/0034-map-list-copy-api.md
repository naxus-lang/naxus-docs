# Map と List はコピーで読み書きする

Status: Accepted

repos:

- naxus-compiler#81a1990

[0012](0012-std-map-ownership-and-struct-refs.md) の `setString` / `getPointInto` は値の種類ごとに名前が分かれていた。`List` の添字は [0032](0032-lexical-ownership-and-cleanup.md) で借用だった。要素を取り出す標準の形を、TypeScript の `Map` と C# の `List<T>.Add` / `Remove`、および `Stack<T>.Pop` と `Array.at` に揃える。既定はコピーとし、内部ポインタは返さない。

## 規則

要素型 `V` は `double` / `int` / `boolean` / `string` / struct のいずれか。`object`、`List`、`Map`、`class` は要素にできない。`Map` のキーは `string` のみ。

`Map<string, V>`:

- `size(): int`
- `set(key, value)` は値をコピーして格納する。同じキーがあれば古い値を破棄する。
- `get(key): V?` はコピー、または `null`。空文字は欠落ではない。
- `has(key): boolean`
- `delete(key): V?` は値を移動して取り出す。無ければ `null`。
- `map[key]` はコピー。無ければ停止する。
- `map[key] = value` はコピーして格納する。

`List<V>`:

- `length(): int`
- `add(value)` は末尾へコピーする。
- `remove(value): boolean` は最初に等しい要素を破棄する。struct は全フィールドで比較する。
- `pop(): V` は末尾を移動して返す。空なら停止する。
- `at(index): V?` はコピー。負の添字は末尾から数える。範囲外は `null`。
- `list[i]` はコピー。負の添字と範囲外は停止する。
- `list[i] = value` はコピーで置き換える。範囲外は停止する。

`let name = headers.get("content-type"); if (name == null) { return … }` のあと、同じブロックでは `name` を `V` として使う。条件が真の分岐が戻らないときは、`if` のあと再び `V?` である。`== null` の else でも `V` として使う。

`rows[i].name` の意味はコピーした行のフィールド読み取りだが、行全体は複製しない。読んだフィールドだけを複製する。

## Considered Options

- **欠落を `""` や `0` にする**: 呼び出し側が欠落と値を区別できない。
- **添字も `null` を返す**: C# のインデクサと Rust の `Index` は欠落を失敗として扱う。欠落を値にする経路は `get` と `at` に残す。
- **要素を借用で返す**: 後から `ref` を足せる。今の `get` と添字の意味はコピーのままにする。
- **`add` や `set` を移動にする**: 呼び出し側が値を使い続けられるよう、通常の名前はコピーのままにする。

## 初版の制約

最後に使った引数のコピーを省く最適化、明示的な `ref` / `refMut`、移動専用の `addMove` / `setMove`、参照だけを格納するコレクションはまだない。停止は例外ではなく実行の中断である。

## M7.5・M8 の追記

[コレクションを含む値の複製と借用](../compiler/0043-collection-value-copy.md) を参照。
