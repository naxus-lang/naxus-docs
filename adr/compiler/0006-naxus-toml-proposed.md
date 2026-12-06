# naxus.toml とライブラリ事前コンパイル（提案）

Status: Proposed

エントリ `main.nx` 以外の `.nx` を **プロジェクト manifest** で束ね、import 解決と（将来）キャッシュされた `.ll` / オブジェクトを扱う **`naxus.toml`** を導入する案。

**非目標（本 ADR 採用前）**: 実装・スキーマ固定。意味解析・LSP 準備が一段落してから Accepted に昇格する。

検討事項（メモ）:

- プロジェクト root と `examples/` の扱い
- import パスと manifest の優先順位
- AOT（`clang` + runtime）との接続