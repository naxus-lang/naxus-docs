# プロジェクト CLI

`naxus.toml` の entry 指定が優先です。main.nx と src/main.nx の両方が存在する場合は明示します。check は検査、compile はコード生成まで進みます。`mise run structure -- project` で設定解決、`parse_jobs` で並列数の検査を調べます。

[ADR 0077](../adr/compiler/0077-mise-project-cli.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)
