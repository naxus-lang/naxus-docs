# コンパイル時 DI

コンストラクタから依存関係を求め、スコープの制約と生成順を検査します。`mise run structure -- di` で解析と生成の担当を確認します。スコープの変更時は親から子への依存、子から親の参照、破棄順を検証します。

[ADR 0001](../adr/compiler/0001-compile-time-di.md) · [ADR 0028](../adr/compiler/0028-di-scope-dependencies.md) · [ADR 0029](../adr/compiler/0029-lexical-child-di-boundaries.md) · [ADR 0071](../adr/compiler/0071-di-constant-folding.md)
