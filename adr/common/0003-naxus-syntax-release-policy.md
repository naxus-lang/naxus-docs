# naxus-syntax のリリース方針

Status: Accepted

repos:

- naxus-compiler#6745cec
- naxus-compiler#bd83577
- naxus-lsp#f296930

`rust-compiler/crates/naxus-syntax` は **LLVM 非依存**のパース・ロード・DI 解析クレートで、コンパイラと **naxus-lsp** が共有する。

## 決定

- **M25.4 以降**　[SDK 同梱の LSP](../lsp/0003-sdk-and-vsix.md) と CLI は同じ checkout の `rust-compiler/crates/naxus-syntax` を path 依存で参照する。SDK の CI は LSP のコミットを固定し、パッケージ作成時に同じ解析器を使うことを確認する。
- **LSP 単体の CI**　対応する compiler のコミットを指定し、隣接リポジトリとして checkout する。共有解析器の変更を compiler、対応する LSP、SDK の LSP 参照更新の順に反映する。SDK のタグと共有解析器単体のタグは別に管理する。
- **互換**: 破壊的変更はタグの minor 以上で示す。診断文言・AST の変更は LSP に影響するため、CHANGELOG または ADR に一言残す。
- **非目標（当面）**: 毎 commit の crates.io 公開はしない。

### 開発 SDK での共有

自己ビルド版では CLI、エディタ専用版、常駐版を同じ Stage 3 とソース一式から生成します。開発 SDK の検査で実行ファイルのハッシュと[解析結果](../../compiler/self-hosting.md#エディタとの共通解析)を照合します。配布 SDK では標準版の移行条件を満たすまで従来の Cargo 依存検査を継続します。

## Considered Options

- LSP が parser を複製する — 却下。診断とコンパイラのズレが必ず起きる。