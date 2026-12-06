# naxus-syntax のリリース方針

Status: Accepted

repos:

- naxus-compiler#6745cec

`crates/naxus-syntax` は **LLVM 非依存**のパース・ロード・DI 解析クレートで、コンパイラと将来の **naxus-lsp** の共有境界になる。

## 決定

- **現フェーズ**: リポジトリ内 path 依存（`naxus-compiler` ワークスペース）。LSP リポジトリは同じ commit / tag を指す。
- **LSP 着手前に**: Git タグ `naxus-syntax-v0.x.y` を `naxus-compiler` で打ち、LSP の `Cargo.toml` は **tag または crates.io** で pin する。
- **互換**: 破壊的変更はタグの minor 以上で示す。診断文言・AST の変更は LSP に影響するため、CHANGELOG または ADR に一言残す。
- **非目標（当面）**: 毎 commit の crates.io 公開はしない。

## Considered Options

- LSP が parser を複製する — 却下。診断とコンパイラのズレが必ず起きる。