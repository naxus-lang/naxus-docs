# M25.5 SDK・公式サイトの配布検証

[公開計画](m25-release.md) · [共通 ADR 0008](../adr/common/0008-alpha-site-and-installation.md) · [M25.4 の検証](m25-4-verification.md)

初回検証は 2026-12-19。Apple M4、macOS 27.2.1、LLVM 20.1.8、Apple clang 21、Node.js 24.21.0。比較元は compiler `bd83577`、LSP は `f296930`。以下の初回検証では compiler のローカルコミット `ad528d7` と、その後の作業ツリーを使用した。公開用ビルドについては後段の再検証を参照。

## SDK とアプリケーション

M25.4 と同じ配置で compiler から実行する。HTTP テンプレートには 8080 番の空きが必要。

```sh
mise exec -- cargo test --workspace --locked
mise run check-examples
mise run check-m24
mise run aot-web-pg-isolated
mise run check-m24-linux
mise exec node@24.21.0 -- mise run check-release
(cd out/dist && shasum -a 256 -c naxus-0.1.0-alpha.1-macos-arm64.tar.gz.sha256 naxus-0.1.0.vsix.sha256)
python3 -B ../naxus-lsp/scripts/test-editor.py \
  out/dist/naxus-0.1.0-alpha.1-macos-arm64.tar.gz \
  out/dist/naxus-0.1.0.vsix
```

- Rust は 243 件成功、既定で除外の 5 件は未実行。54 例で LLVM O0・O2 のオブジェクト生成に成功。M25.4 の SDK と Alpha SDK の出力 IR は全 54 例でバイト一致。
- `mise run check-release` で配布を模擬し、隔離した mise から CLI と LSP を確認。`naxus new my-api --template http` で作ったプロジェクトでテストとビルドを実行し、`GET /api/health` が HTTP 200 と `ok` を返すことを確認した。VS Code 1.107.0 と Cursor（API 1.150.0）で VSIX の文法定義と LSP の動作を確認した。
- 公式パッケージ移動後の `packages/@naxus/orm/async/pool.c` からのヘッダー参照を修正。通常の HTTP・TLS・WebSocket・SSE 検査、隔離した PostgreSQL 試験が macOS と Linux AArch64 コンテナで成功した。
- サイトの日本語導入ページからコマンドを抽出し、一時 HOME、専用の mise 設定、オフラインで実行。CLI・LSP の版、doctor、Hello を確認した。SDK 単体で `examples/web-pg` を別ディレクトリのプロジェクトにしてビルドし、`scripts/test-web-pg.py` で接続プール、ロールバック、過負荷、キャンセル、復旧、停止を検証した。ロケール未設定の一時環境では PostgreSQL 19 の起動が失敗し、`LC_ALL=C` を指定して成功した。

### ローカル成果物の SHA-256

| ファイル | SHA-256 |
|---|---|
| `naxus-0.0.1-preview.1-macos-arm64.tar.gz` | `5f1a4ace9a93727360525d6ce91465910271f8b2ed421601cbe600751071585d` |
| `naxus-0.1.0-alpha.1-macos-arm64.tar.gz` | `9697ac5b1b54b9e063fa79a860e881534d29324a2c3db3702dffa8595d62b98c` |
| `naxus-0.1.0.vsix` | `786eb732d2e29b84e3780ff00c4fc2d580e1867f111c39fb7dd4bbcac1a04f5c` |

Preview は `ad528d7` に上記ヘッダー修正だけを重ねた隔離コピーで再作成し、導入試験を再実行した。`ad528d7` 単独にタグを付けると修正が抜ける。公開時の照合には後段のタグから生成した成果物を使用する。

## HTTP の同時接続

[負荷試験](m25-connections.py) の 256 クライアントを段階開始と一斉開始で各 12 回試した。Linux は Alpine 3.22 AArch64 コンテナで、同じ Go ドライバーを Linux 向けにビルドして持ち込み、サーバーと同じコンテナで実行した。

| 環境 | 段階開始の失敗回数 | 一斉開始の失敗回数 |
|---|---:|---:|
| macOS | 0/12 | 1/12 |
| Linux | 0/12 | 0/12 |

macOS は 5 回目に接続確立時の reset を検出。失敗を再試行で隠していない。原因は未確定。Linux で再現しなかったことから OS 固有の問題とは断定できない。

## 実行性能

`mise run perf-compare -- bd83577 --quick --runs 31` と `--runs 61` を実行した。記録は compiler の `out/perf/results/` にある `20261219T140258.879203Z` と `20261219T140609.251649Z`。各 36 件 OK、2 件 RECHECK。後者の中央値を示す。

| 入力 | 指標 | M25.4 | Alpha 候補 | 判定 |
|---|---|---:|---:|---|
| bench | 反復処理 | 53.217 ms | 53.182 ms | OK |
| compiler-mini | 反復処理 | 7.553 ms | 7.511 ms | OK |
| bench | 起動込み | 1.911 ms | 1.937 ms | RECHECK |
| compiler-mini | 起動込み | 2.012 ms | 2.107 ms | RECHECK |

起動込みの 2 項目はばらつきがあるため、後段の追加測定で切り分けた。

## サイト

`naxus-website` で `npm ci --ignore-scripts`、`npm test`、`npm run build`、`npm run test:browser` が新しい作業ディレクトリでも成功。英日 26 ページの静的 HTML、タイトル、言語、リンクを検査した。Chrome で幅 1440 / 390 px のナビゲーション、コード切り替え、コピー、検索、言語と配色の変更を検証。`NAXUS_BIN` に展開した SDK の CLI を設定して `npm run test:sdk` を実行し、トップページの 5 例とテスト結果を照合した。

## 2026-12-20 再検証

Preview は [8b7aec9](https://github.com/naxus-lang/naxus-compiler/commit/8b7aec9)、Alpha は [1991c10](https://github.com/naxus-lang/naxus-compiler/commit/1991c10)。両方とも [LSP f296930](https://github.com/naxus-lang/naxus-lsp/commit/f296930) のソースと、各 SDK に対応する compiler 内の解析器を使用した。VSIX の版はどちらも `0.1.0`。

- Rust は通常の 243 件、除外されていた 4 件、隔離 PostgreSQL を使う 1 件が成功した。全 54 例で IR 検査と LLVM O0・O2 のオブジェクト生成に成功した。
- macOS と Linux AArch64 コンテナで HTTP、WebSocket、SSE、TLS と PostgreSQL プールのテストに成功した。上記の 256 同時接続に関する制限は引き続き追跡する。
- 両 SDK の隔離インストールとリリース模擬試験各 10 件が成功した。配布物のホームパス、Gmail アドレス、Git 履歴の作成者・確定者のアドレスと、公開対象の 2 コミットの署名を検査した。第三者の著作権表示にある連絡先は保持する。SDK 内の実行ファイル 2 点と LLVM ライブラリはアドホック署名を検証し、Developer ID 署名や公証は使用しない。
- ローカルの Alpha SDK と VSIX で VS Code 1.107.0 と Cursor（API 1.150.0）の文法定義・言語サーバー試験に成功した。

### 性能の追加測定

`mise run perf-calibrate -- --quick --runs 31` で同じバイナリを交互に測定した。37 項目 OK、差分編集 1 項目 RECHECK。次に `mise run perf-compare -- bd83577 --quick --runs 61 --strict` と `--runs 101` で、Alpha のコードと M25.4 を交互に測定した。閾値は変更していない。

| 入力 | 指標 | 61 回の中央値（M25.4 → Alpha、ms） | 101 回の中央値（M25.4 → Alpha、ms） |
|---|---|---:|---:|
| bench | 起動込み | 1.923 → 1.918 | 1.980 → 2.022 |
| compiler-mini | 起動込み | 2.198 → 2.069 | 2.299 → 2.316 |
| bench | 反復処理 | 53.009 → 52.957 | 55.208 → 55.215 |
| compiler-mini | 反復処理 | 7.491 → 7.508 | 7.609 → 7.601 |

61 回では compiler-mini の反復処理のみ RECHECK。101 回では上表の先頭 3 項目が RECHECK、残り 35 件は OK。WARN、REVIEW は両方とも 0 件だった。101 回の 3 項目についてペア差の中央値は順に 0.0069、0.0328、0.0160 ms、ペア差の中央値絶対偏差は 0.0701、0.1701、0.3790 ms。増加したペアは 55、55、52 件で、一貫した低下は確認できなかった。

生成物も別に比較した。全 54 例の IR が一致し、bench と compiler-mini ではオブジェクト、直接リンクした実行ファイル、分割リンクした実行ファイル、動的ライブラリ一覧、反復計測用の実行ファイルまでバイト単位で一致した。測定の揺れは残るが、これらの実行時間差を生む生成コードの変更は見つからなかった。ローカルのレポートは順に `20261220T074001.499069Z`、`20261220T074032.525671Z`、`20261220T074617.464144Z`。比較は Alpha のコミット前で、記録された HEAD と作業ツリーの差分を含む。

### M25.6 の比較基準

Alpha の確定コミット `1991c10` で `mise run perf` を実行し、8 入力で計 108 項目を測定した。測定 ID は `20261220T075006.456025Z`。単独測定のため回帰判定は行わない。Apple M4 の release ビルドでネイティブ生成は O2、予熱 2 回後に 11 回測った中央値を示す。RSS は最大 5 回。

| 入力 | ビルド（ms） | 反復処理全体（ms） |
|---|---:|---:|
| bench | 37.367 | 53.158 |
| compiler-mini | 169.092 | 7.433 |
| article | 159.588 | 11.067 |
| allocators | 226.125 | 1.285 |
| cqrs-strict | 208.241 | — |
| di-100 | 40.184 | — |
| di-1000 | 86.741 | — |
| di-5000 | 322.201 | — |

リファクタリング時は [測定リポジトリ](dev-setup.md#性能測定) から同じ環境で `mise run perf-compare -- 1991c10 --strict` を実行する。上表は参考値で、比較時に基準版も再ビルドする。

## GitHub Releases からの導入

### [Developer Preview v0.0.1-preview.1](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.0.1-preview.1)

[main の CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50597826933) と [タグの CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50598462581) が成功した。タグは `8b7aec9` を指す。2026-12-20 07:58 UTC にプレリリースとして公開した。

| ファイル | 公開版の SHA-256 |
|---|---|
| `naxus-0.0.1-preview.1-macos-arm64.tar.gz` | `33eee50c2cb2f9aaadff1843a3b91ff4dd6d31d41b4dabef41fe5bffe71d8bf5` |
| `naxus-0.1.0.vsix` | `1a4ed49edd7469e1bfb5b59abae65719eb26e44299b201143d4216203558b8d7` |

下書きを取得し、タグと SDK のソース、版、署名、権利表示を含むアーカイブの構成、VSIX の内容を検査した。VS Code 1.107.0 と Cursor（API 1.150.0）の一時プロファイルに導入し、色分けと言語サーバーを確認した。公開後、SDK・VSIX・各 SHA-256 ファイルを認証なしでダウンロードし、検証済みの下書きと全バイトが一致した。

mise 2026.12.10 を空の HOME・設定・データ・キャッシュで起動し、公開ノートのコマンドで導入した。CLI と LSP の版、実行ファイルの一致、`naxus doctor`、Hello の検査・実行・単体テストと仕様テスト・release ビルドに成功した。`examples/web` を SDK 単体でビルドし、`GET /api/health` が HTTP 200 と `ok` を返して正常停止した。別の一時環境で SHA-256 を誤った値に変更すると mise はインストールを拒否した。

### [Alpha v0.1.0-alpha.1](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.1.0-alpha.1)

[main の CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50598486746) と [タグの CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50599215879) が成功した。タグは `1991c10` を指す。Preview の匿名導入後、2026-12-20 08:08 UTC にプレリリースとして公開した。

| ファイル | 公開版の SHA-256 |
|---|---|
| `naxus-0.1.0-alpha.1-macos-arm64.tar.gz` | `2b3231fbf07c95f7dcb9b52fa2d0a6399595b33168bc0340ba09835c0d1993d7` |
| `naxus-0.1.0.vsix` | `246cbeb55ad3084bd941bece1dea7daf99ec6ccae26eefdf605d10138c97b694` |

- 両リリースのコミット・タグの署名を検証した。両 SDK の CLI、LSP、LLVM は `codesign --verify --strict` に成功し、署名がアドホックであることを確認した。開発者 ID や公証は使用していない。ブラウザで取得したファイルの Gatekeeper による判定は未検証。
- Preview と同様、公開ファイル 4 点を匿名取得し、すべて下書きと一致した。VSIX は両方とも `0.1.0`。アーカイブの SHA-256 はリリースごとに異なるため、必ず同じリリース内の値で検証する。展開後の各ファイルはローカルで検証したものと一致した。
- 公開用の SDK と VSIX で VS Code と Cursor の動作、サイトの 5 例、単体テストと HTTP 仕様テストを確認した。別途、認証情報のない環境で新規導入と Preview からの更新を試し、両方で CLI・LSP・doctor・Hello・HTTP API の検証に成功した。
- `naxus new my-api --template http` で生成したプロジェクトで `naxus check`、`naxus test --all`、`naxus build --release` が成功した。生成バイナリを起動し、`http://127.0.0.1:8080/api/health` が HTTP 200 と `ok` を返すこと、正常に停止することを確認した。

## 本番サイトの検証

[website 87964a0](https://github.com/naxus-lang/naxus-website/commit/87964a0) に Alpha の公開版の SHA-256 を設定し、[GitHub Actions](https://github.com/naxus-lang/naxus-website/actions/runs/50600178846) と Cloudflare Workers Builds が成功した。公式サイトには Node.js 26.15.1 を使用した。

- `npm test`、`npm run build`、`npm run test:deploy`、`npm run test:browser` が成功。静的生成した英日 26 ページ、リリースへのリンク、PC とモバイルでの導入コマンドの表示とコピーを検証した。
- 本番の英日トップ、リリース、導入ガイドの 6 ページで公開版への切り替えを確認した。[日本語](https://naxus-lang.org/ja/docs/start) と [英語](https://naxus-lang.org/docs/start) の mise コマンドはリリースノートと一致した。
- 反映後に `npm run test:published` を実行した。両言語のコマンドと VSIX リンクを照合し、実際の VSIX のハッシュ、匿名での SDK 導入、CLI・LSP の版、doctor、公式サンプル 5 件と HTTP 試験が成功した。もう一つの空の一時環境でも、掲載コマンドによる導入から release ビルド、HTTP 200 と本文 `ok` まで確認した。普段の mise 設定やキャッシュは使っていない。
