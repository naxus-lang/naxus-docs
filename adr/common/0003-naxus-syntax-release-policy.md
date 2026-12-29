# naxus-syntax のリリース方針

Status: Accepted

repos:

- naxus-compiler#6745cec
- naxus-compiler#bd83577
- naxus-lsp#f296930
- naxus#44e3ed9

## 決定

[M32.2.3 の解析方針](../lsp/0001-diagnostics-from-naxus-syntax.md)に従い、CLI と LSP は同じ SDK の Naxus 解析器を使います。`naxus-lsp` は Rust コンパイラや `naxus-syntax` に依存しません。言語機能の試験も実際の SDK と LSP を通します。

- **互換**　破壊的変更はタグの minor 以上で示します。診断文言・AST の変更は LSP に影響するため、CHANGELOG または ADR に記録します。
- **非目標（当面）**　コミットごとの crates.io 公開は行いません。

### 開発 SDK での共有

[配布候補の作成時](../../development/release.md#開発版の起点と導入検査)に LSP の Cargo 依存とソースを検査し、旧解析経路の混入を検出します。Release の Stage 3 で同じソース一式から単発版と常駐版をビルドします。作成時と隔離導入後の両方で、解析器のハッシュ、[CLI と LSP の診断](../../tooling/lsp.md#m3223-の解析と所属)、解析器欠落時のエラーを確認します。

## M25.4 当時の共有方法

旧 Rust 版は LLVM に依存しない `rust-compiler/crates/naxus-syntax` で構文解析、ロード、DI 解析を共有していました。

- SDK の CI では LSP のコミットを固定し、CLI と LSP が同じ checkout のクレートを path 依存で参照することを確認していました。
- LSP 単体の CI では対応するコンパイラを隣接リポジトリに配置し、共有解析器、LSP、SDK の LSP 参照の順に更新していました。SDK と共有解析器のタグは別に管理していました。

## Considered Options

- LSP が parser を複製する — 却下。診断とコンパイラのズレが必ず起きる。
