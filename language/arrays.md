# 固定長配列とスライス

仕様と判断の理由は [ADR 0050](../adr/compiler/0050-arrays-and-slices.md) を参照。

## 異なる長さの入力を読む

`Slice<u8>` を受け取れば、呼び出し側の配列長に依存せず、同じメソッドで区間を読み取れます。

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
- 名前のある配列やスライスから区間を借ります。[読み取り専用の view](../adr/compiler/0065-nll-reference-returns-and-views.md) に保持できます。通常の所有フィールドと区別します。

## 借用中の変更

**借用の終了時点**　引数に直接渡した一時スライスは呼び出し終了まで、変数に保持した場合は[最後に使う文](references.md)まで元の配列を読み取り専用にする。

```nx
let data = [1, 2, 3];
let part = data.slice(0, 2);
// data[0] = 9; ここでは後続の借用と競合します。
console.log(part[0]);
data[0] = 9; // part の最終使用後なので変更できます。
```

## 範囲外アクセス

定数で判定できる範囲外の添字、負の位置、逆転した区間はコンパイル時に拒否する。実行時の違反は `BoundsError` として扱う。添字の違反は `code == 1`、区間の違反は `code == 2` で判別できる。
