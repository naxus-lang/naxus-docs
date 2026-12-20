# 値と数値型

固定幅整数では符号と幅を区別し、異なる型には明示変換を使います。シフト量は 0 以上ビット幅未満です。`u8(1) >> 8` は診断対象です。右シフトの符号拡張は左辺の型で決まります。十進小数は `0.1m` と書き、有限小数にならない除算は DecimalError を送出します。[配列](arrays.md)・[文字列](strings.md)・[総称型](generics.md)。

[ADR 0048](../adr/compiler/0048-fixed-width-numbers.md) · [ADR 0049](../adr/compiler/0049-arbitrary-precision-decimal.md) · [ADR 0063](../adr/compiler/0063-value-layout.md)
