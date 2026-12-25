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

## フロントエンド共通試験

M26.4.1 では [測定側の共通試験](https://github.com/naxus-lang/naxus-benchmarks/blob/main/benchmarks/frontend/README.md)に入力、操作列、期待値を置きます。NAXUS_SDK に展開済みの開発 SDK を指定します。Playwright CLI は測定側だけで使用します。

- `mise run test-frontend` は Chrome で都市検索、一覧の並べ替えとフォーカス、フォーム、画面破棄と再生成、複数ホストとセッションを検査します。M26.4.1 では Chrome 156.0.8078.47、Playwright CLI 0.1.27 で Naxus、Angular 22.1.7 ＋ NGXS 22.0.0、手書き JavaScript が各6シナリオ・89項目に合格しました。
- `mise run test-frontend-debug` は Naxus の専用 Chrome で同じ89項目に合格しました。デバッガーの観測負荷と確認用の操作は通常アプリの計時から分離します。
- `mise run test-frontend-dom` は jsdom の補助試験です。性能比較には同じ Chrome で対象がそろって合格したケースだけを使います。生成物や条件を変更した場合は対応する動作を再検証します。

## フロントエンドのビルドと起動

M26.4.2 では[開発版の製品](https://github.com/naxus-lang/naxus/commit/83ea4222e64a5c490df2c2dc07c79bd02492d3c8)と[測定手順](https://github.com/naxus-lang/naxus-benchmarks/blob/94034b24280e48a497852d7476dc2687a978e053/benchmarks/frontend/README.md)を使いました。開発 SDK を NAXUS_SDK に指定し、測定側で `mise run perf-frontend-startup` を単独実行します。7方式・49構成の起動試験は91シナリオ・770項目に合格しました。追加4方式の検査範囲は共通試験の S01〜S04 の該当操作と起動用の検査です。S05・S06 は含みません。

### 統合アプリの測定結果

記事検索、行メモ、フォーム切替、テーマ共有を行う A04 を Apple M4、macOS 27.3.1 arm64、Chrome 156.0.8078.47 で測定しました。3巡の予熱後、ビルドは11巡、ブラウザは21巡の中央値です。時間は ms、配信量は HTML と JS などの HTTP 本文の合計バイト数です。全構成で画面切替時の追加取得はありませんでした。

| 方式 | 新規ビルド | 変更なし | 非圧縮 | gzip 9 | Brotli 11 | 初回 DOM 完成 | 初回 FCP | 再訪 DOM 完成 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Naxus | 25.07 | 10.11 | 43654 | 12913 | 10756 | 9.90 | 56 | 3.70 |
| Angular ＋ NGXS | 2740.25 | 1277.26 | 221954 | 67459 | 59927 | 26.80 | 68 | 5.80 |
| React ＋ Redux Toolkit | 156.18 | 140.44 | 250370 | 79400 | 68233 | 24.20 | 68 | 5.80 |
| Vue ＋ Pinia | 165.54 | 151.41 | 79278 | 31247 | 28106 | 13.80 | 60 | 4.00 |
| Svelte ＋ Runes | 211.95 | 207.35 | 51825 | 20705 | 18432 | 13.30 | 56 | 3.70 |
| SolidJS ＋ Store | 209.46 | 201.00 | 20587 | 8447 | 7396 | 10.10 | 60 | 3.60 |
| 手書き JavaScript | — | — | 4901 | 2377 | 1867 | 9.60 | 56 | 3.60 |

新規ビルドは新しいディレクトリで毎回 CLI を起動し、依存復元と試験用コピーを除きます。OS キャッシュは維持します。Angular は AOT、追加4方式は Vite 8.1.5 の本番ビルドで独立した TypeScript 型検査を含みません。別走行で6方式が各順番を2回ずつ担当した12巡では、表の順に 9.69、1483.03、134.49、144.00、202.38、187.18 ms でした。負荷やキャッシュも変わり得るため本測定と合算しません。

localhost の HTTP/1.1 で Brotli 配信し、ナビゲーション開始から必要な DOM 要素がそろうまでと、最初のコンテンツ描画（FCP）までを測りました。初回は新規コンテキスト、再訪は同一タブでキャッシュを使います。別走行の初回操作確認もナビゲーションが原点です。入力から描画までの時間は M26.4.3 で扱います。製品 CLI、開発サーバー、専用 Chrome を含むデバッグ起動は A04 で 458.22 ms でした。通常起動とは測定範囲が異なるため差し引きません。

### 最適化の効果と残課題

[未使用コード除去](../compiler/optimization.md#javascript-の未使用コード除去)により、都市検索に未使用フォームを import した U2 の JS は 31498 → 23225 B、続く補助処理の分割、Store の選択、番号の詰め直し、構文の短縮、生成処理の見直しを経て 21730 B になりました。都市検索単体（A02）、未参照ファイルを置いた U1、U2 の最終 JS はバイト単位で一致しました。除去直後から最終版までにフォーム単体（A03）は 31866 → 22513 B、A04 は 48222 → 43305 B になりました。

- 未使用 import の負荷は残ります。除去直後と最終版を交互に101組測ると U2 の新規ビルドは 8.81 → 8.82 ms、A02 は 7.33 → 7.49 ms でした。型エラーの診断を維持し、読み込み、型検査、生成の内訳を調べます。
- A04 と同時表示例 U3 の Brotli 転送量は SolidJS より大きく、U3 は 8918 対 6937 B でした。ランタイムの短縮余地と、実回線での転送時間への影響は未検証です。
- A04 の初回 DOM 完成で Naxus が SolidJS より早かったのは本測定で21組中7組、別セッションで21組中11組でした。再測定の中央値は 9.60 対 10.00 ms、FCP はともに 56 ms です。安定した優劣は判定できません。ブラウザ別の回帰判定は M26.4.4 に残します。

## 同一アプリを生成するコンパイラの比較

[perf-apps](https://github.com/naxus-lang/naxus-benchmarks/blob/main/README.md) は macOS arm64 で Rust 製と Naxus 製の両 SDK を指定し、同じ Naxus ソースの Release 生成物を交互に実行します。SDK 内のライブラリ、ランタイム、パッケージの一致を検査し、終了値と標準出力を固定の正解表と照合して標準エラーも検査します。ランタイムを変更した場合は両 SDK のアーカイブも同じソースから作り直します。

通常の実行ファイルを起動して終了するまでの時間と、共通の LLVM 最適化レベル 2 で再リンクした生成物の `main` の計時は別々に判定します。差を起動時間として扱いません。小差やばらつきの大きい結果は保留します。ビルド時間を反復比較する場合は `perf-compiler` を使います。

## HTTP の接続試験

[接続試験](https://github.com/naxus-lang/naxus-benchmarks/blob/main/benchmarks/http_connections.py)は同じサーバーを段階接続と一斉接続で別々に起動し、失敗を再試行せずに集計します。測定側で Go の負荷ドライバーをビルドします。`python3 benchmarks/http_connections.py --help` で実行ファイルと反復数・接続数の指定を確認できます。
