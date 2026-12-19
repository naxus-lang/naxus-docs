# naxus.toml とライブラリ事前コンパイル（提案）

Status: Partially accepted（[ADR 0077](0077-mise-project-cli.md) でプロジェクト定義を採用。依存管理・事前コンパイルは提案段階）

エントリ `main.nx` 以外の `.nx` を **プロジェクト manifest** で束ね、import 解決と（将来）キャッシュされた `.ll` / オブジェクトを扱う **`naxus.toml`** を導入する案。

内部モジュールの別名と外部依存を分ける設計は [ADR 0080](0080-hierarchical-manifest.md) で採用した。

検討事項（メモ）:

- プロジェクト root と `examples/` の扱い
- import パスと manifest の優先順位
- AOT（`clang` + runtime）との接続