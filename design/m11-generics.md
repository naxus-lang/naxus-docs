# M11 ジェネリクスの拡張

[ADR 0051](../adr/compiler/0051-generic-methods-and-inference.md) に言語規則と判断の理由をまとめた。

## 使う側から見た変更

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

## M10 からの変更

`naxus-compiler#0fdf3db` の `naxus check` で確認した。各行の `Box` は `struct Box<T> { value: T; }` とする。

| 式・宣言 | M10 | M11 |
|---|---|---|
| `new Box<int> { value: 7 }` | 成功 | 互換性を維持 |
| `new Box<Box<int>> { value: new Box<int> { value: 7 } }` | 成功 | 内側も外側も推論できる |
| `new Box { value: 7 }` | 型引数が不足 | `Box<int>` を推論 |
| `new Box<Array<u8, 2>> { value: [u8(1), u8(2)] }` | `Array` を struct として探し失敗 | 長さを含む配列型を保持 |
| 通常の `first<T>(xs: List<T>): T` | 実行時のジェネリックメソッドは未対応 | 具体型ごとに本体を検査して生成 |

[式内で完結するファクトリ](../adr/compiler/0035-expression-generic-object.md) や ORM の型推論は既にある。通常のメソッドには分岐、反復、例外、別メソッドの呼び出しもあるため、具体化した本体を通常の解析に通す。

## コンパイルの流れ

1. `sem/generics.rs` が struct の宣言と正規化した型引数を記録する。`int` と `i64` は同一で、`u64` は別の型になる。`Box<Array<u8, 2>>` と `Box<Array<u8, 3>>` は異なる。生成名が既存の型と衝突したときは別の名前を割り当てる。
2. `sem/specialize.rs` が仮引数と実引数を外側から照合する。`List<Box<T>>` と `List<Box<int>>` からは `T = int` と決まる。`new Box { value: 7 }` の推論ではフィールド名を使う。明示した型引数も照合し、暗黙の数値変換は行わない。
3. `sem/check.rs` が呼び出されたメソッドの型引数ごとに本体を具体化する。型注釈、コンストラクタ、委譲先の型引数を置換し、既存の型検査と所有権検査に通す。同じ具体型での再帰では検査済みの情報を共有する。相互再帰で型引数が変わる場合も診断する。
4. 検査が終わると呼び出し先を具体化済みのメソッドに置き換える。実引数の式は呼び出し元に残り、1 回だけ評価される。`src/json_ir.rs` は具体化済みの本体を走査して必要なデコーダを収集する。

## 業務処理での検証

`examples/cqrs-strict` では Command と Query の各 Repository に次のメソッドを置いた。DI の依存関係は維持している。

```nx
decodeRows<T>(text: string, operation: string): List<T> {
  let rows = Json.decode<List<T>>(text);
  if (Json.peekDecodeOk() == false) {
    throw new DatabaseError { operation: operation };
  }
  return rows;
}
```

`this.decodeRows<Article>(text, "create")` のように行型を明示する。文字列引数だけでは行型が決まらない。0 件のときの 404・409、作成時の件数確認は呼び出し元に残す。更新後の値は従来の `RETURNING` から取得し、追加 SELECT を発行しない。別の具体型 `ArticleRow` でも復号し、デコーダの生成漏れを検出する。

## トークンの所有権

`examples/compiler-mini` の通常版は、成功時には `tokens[index].kind` だけを読む。`checkedAt<T>(items: List<T>, index: int): T` は文字列を所有する `Token` 全体をコピーするため、比較用の実装は `scripts/test-values.py` の一時プロジェクトに限定した。正しい入力、構文エラー位置 12、空のリストでの例外位置 0 を検証する。

## 再検証

`naxus-compiler` で `mise run aot-generic-methods` を実行する。両 DI 設定で LLVM IR を検証し、`-O0` と `-O2` で AddressSanitizer と割り当てカウンタを有効にして実行する。

- 冒頭の実例の出力は `42`、`-1`、`20`。別ファイルの呼び出しでも同じ型引数なら関数定義を共有し、未使用の本体は出力しない。
- `List<Box<T>>`、`Map<string, T>`、配列長、同一型での再帰、副作用のある引数を検査する。
- `Article` と `ArticleRow` のデコーダを同時に生成し、不正な JSON では `DatabaseError` が Interceptor に届くことを確認する。構文解析器のエラー経路を含めて未解放数はゼロ。

PostgreSQL、CLI、LSP を含む[全体の検証結果](compiler-next.md#再検証)も参照。
