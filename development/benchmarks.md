# 性能測定

`perf`、`perf-*`、`test-perf`、`bench-*` は [naxus-benchmarks](https://github.com/naxus-lang/naxus-benchmarks) で実行する。`naxus/compiler` の `nx-bench` と `aot-bench` はサンプルのコンパイルと実行結果の検査に使う。

```sh
cd ~/Projects/naxus-lang/naxus-benchmarks
mise trust
mise install
mise run test-perf
mise run perf-quick
mise run perf-compare -- 1991c10 --quick --runs 11 --strict
```

既定の測定先は `../naxus/compiler`。別の作業コピーは `NAXUS_COMPILER` に指定する。比較元のコミットはその作業コピーの履歴から解決する。`out/perf/` は測定側の Git 管理外にある。以前の記録は `mise run perf-history -- --out ../naxus/compiler/out/perf` で参照できる。言語比較に必要な Go、Node.js、TypeScript、.NET、Java は測定側で選択した処理系だけを有効にする。

[比較条件の選び方](../.agents/skills/naxus-benchmark/SKILL.md) · [判定方針](../adr/common/0007-performance-measurement.md)

## 同一アプリを生成するコンパイラの比較

[perf-apps](https://github.com/naxus-lang/naxus-benchmarks/blob/main/README.md) は macOS arm64 で Rust 製と Naxus 製の両 SDK を指定し、同じ Naxus ソースの Release 生成物を交互に実行します。SDK 内のライブラリ、ランタイム、パッケージの一致を検査し、終了値と標準出力を固定の正解表と照合して標準エラーも検査します。ランタイムを変更した場合は両 SDK のアーカイブも同じソースから作り直します。

通常の実行ファイルを起動して終了するまでの時間と、共通の LLVM 最適化レベル 2 で再リンクした生成物の `main` の計時は別々に判定します。差を起動時間として扱いません。小差やばらつきの大きい結果は保留します。ビルド時間を反復比較する場合は `perf-compiler` を使います。

## HTTP の接続試験

[接続試験](https://github.com/naxus-lang/naxus-benchmarks/blob/main/benchmarks/http_connections.py)は同じサーバーを段階接続と一斉接続で別々に起動し、失敗を再試行せずに集計します。測定側で Go の負荷ドライバーをビルドします。`python3 benchmarks/http_connections.py --help` で実行ファイルと反復数・接続数の指定を確認できます。
