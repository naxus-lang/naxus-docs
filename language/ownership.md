# 所有権と解放

所有値の移動後は移動元を使用できません。返した所有値の解放責任は呼び出し側に移ります。通常のブロック終了と return・throw の各経路で未移動の所有値を解放します。[借用](references.md)の終了と所有者の破棄を区別します。

[ADR 0032](../adr/compiler/0032-lexical-ownership-and-cleanup.md) · [ADR 0042](../adr/compiler/0042-ownership-plan.md) · [ADR 0044](../adr/compiler/0044-owned-results.md)
