# 最適化と比較条件

DI の定数伝播では呼び出し先の選択と生成結果を確認します。Debug と Release はともに LLVM を利用します。IR の再現性と実行性能は別々に検証します。[測定条件](../development/benchmarks.md)を揃えます。

[ADR 0053](../adr/compiler/0053-deterministic-ir-and-timings.md) · [ADR 0071](../adr/compiler/0071-di-constant-folding.md)
