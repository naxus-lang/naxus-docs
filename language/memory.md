# 配置と確保先

スコープ付き確保先は同期コールバック内で使います。`a.list<T>()` などを直接 let で初期化し、確保先より長く生きる領域に持ち出しません。ハードウェアとの境界で用いる配置の保証と、ヒープ・OS への依存制約は個別に確認します。

[ADR 0063](../adr/compiler/0063-value-layout.md) · [ADR 0066](../adr/compiler/0066-scoped-allocators.md) · [ADR 0069](../adr/compiler/0069-runtime-and-entry.md)
