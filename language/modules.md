# import とパッケージ

公式パッケージは `@naxus/` から明示的に import します。`naxus.toml` の外部依存と内部用の `[paths]` は別に解決します。通常ビルドから[テスト](../packages/testing.md)は除外します。`mise run structure -- load` で探索処理を確認できます。

現行版は、入口から import をたどって読み込んだプログラム全体でクラス名の重複を拒否します。[パッケージ単位で通常の型名を一意にする方針](../adr/compiler/0085-build-and-packages.md#型名の一意性)は未実装です。

[ADR 0078](../adr/compiler/0078-official-packages.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)
