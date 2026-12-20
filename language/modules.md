# import とパッケージ

公式パッケージは `@naxus/` から明示的に import します。`naxus.toml` の外部依存と内部用の `[paths]` は別に解決します。通常ビルドから[テスト](../packages/testing.md)は除外します。`mise run structure -- load` で探索処理を確認できます。

[ADR 0078](../adr/compiler/0078-official-packages.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)
