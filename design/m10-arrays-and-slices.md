# M10 固定長配列とスライス

仕様と判断の理由は [ADR 0050](../adr/compiler/0050-arrays-and-slices.md) を参照。

## 何を可能にするか

[M9 のパケット例](https://github.com/naxus-lang/naxus-compiler/blob/c397800/examples/numeric/main.nx) では 48 ビットの値を `u64` に入れている。M10 では受け取った 6 バイトをそのまま保持し、先頭 2 バイトと後続 4 バイトをコピーせずに別々のメソッドに渡せるようにする。

```nx
class App {
  readSequence(bytes: Slice<u8>): u32 {
    let value = u32(0);
    for (let i = 0; i < bytes.length(); i = i + 1) {
      value = (value << 8) | u32(bytes[i]);
    }
    return value;
  }

  run() {
    let packet: Array<u8, 6> = [u8(42), u8(129), u8(0), u8(0), u8(0), u8(7)];
    let sequence = this.readSequence(packet.slice(2, 6));
    console.log(sequence); // 7
    packet[5] = u8(8); // 呼び出しに渡した一時スライスの借用は終了済み
    return 0.0;
  }
}
```

## 型と所有権

| 型 | 用途 | 値を別の変数に束縛したとき |
|---|---|---|
| `Array<T, N>` | 要素数がコンパイル時に決まる連続領域 | 独立した値。片方を変更してももう片方は変わらない |
| `Slice<T>` | 既存の領域の一部を読み取る | 同じ範囲を借用。要素のコピーや解放は行わない |
| `List<T>` | 要素の追加・削除が必要なデータ | [現行の所有権規則](../adr/compiler/0032-lexical-ownership-and-cleanup.md) を維持 |

- `[1, 2, 3]` から `Array<int, 3>` を推論する。`new Array<u8, 256> {}` は全要素をゼロで初期化する。長さ 0 も許可する。要素型の暗黙変換は行わない。
- 初版の要素は固定幅の整数、浮動小数点数、`boolean` とする。`Array<u8, 6>` の要素領域は 6 バイト。配列はローカル、引数、戻り値、struct フィールドで使える。引数は読み取り専用で渡し、返却先に直接構築できる場合は中間コピーを省く。
- `slice(start, end)` は開始位置を含み、終了位置を含まない。スライスからも切り出せる。`slice(0, 0)` と `slice(length, length)` は空のスライスになる。
- スライスはローカルと引数に限定する。戻り値、フィールド、コレクションへの保存は、参照元の寿命を保証できるまで保留する。保持できるスライスの起点は名前のある配列またはスライスとする。
- `List<u8>` の現行の格納幅は 1 バイトではない。再確保で参照先が変わるため、List からの直接の借用は別途設計する。可変スライス、所有値を含む要素、文字列の切り出しも初版から分ける。

## 借用中の変更

**借用の終了時点**　引数に直接渡した一時スライスは呼び出し終了まで、変数に保持した場合は宣言ブロックの終了まで元の配列を読み取り専用にする。

```nx
let data = [1, 2, 3];
let view = data.slice(0, 2);
console.log(view[0]);
data[0] = 9; // コンパイルエラー。view のブロックを抜けてから変更する
```

## 範囲外アクセス

定数で判定できる範囲外の添字、負の位置、逆転した区間はコンパイル時に拒否する。実行時の違反は `BoundsError` として扱う。添字の違反は `code == 1`、区間の違反は `code == 2` で判別できる。

## 検証手順

`naxus-compiler` で次のコマンドを実行する。

| コマンド | 確認内容 |
|---|---|
| `mise run aot-arrays` | `examples/arrays/main.nx` の分解と再構築、配列・struct のコピー、空区間、64 KiB の配列、境界違反と初期化途中の解放。両方の DI 設定で `-O0` と `-O2` を検証する |
| `cargo test -p naxus-syntax --test errors` | 長さと型の違い、借用中の書き込み、再スライス、分岐・反復、寿命を超える返却と保存 |
| `mise run check-examples` | ORM の `select([...])` を含む既存サンプルと LLVM IR |
| `mise run aot-compiler-mini` | Naxus 製字句解析器・構文解析器の正常系とエラー位置 |
| `mise run aot-pg-isolated` | 一時 PostgreSQL での記事作成と更新、挿入後の範囲外アクセスによる rollback |

`naxus-lsp` では `cargo test` でパケット例の診断と、長さ違い・異種要素・範囲外・借用中の変更のエラー位置を検証する。
