# M25.0〜M25.1 Developer Preview 検証記録

[compiler eeaec57](https://github.com/naxus-lang/naxus-compiler/tree/eeaec57) と [LSP 1e69b66](https://github.com/naxus-lang/naxus-lsp/tree/1e69b66) を既存の main に公開した。比較元は compiler `5f0ff06`、LSP `9aee722`。

## 公開版の確認

認証情報を使わずに GitHub から compiler を新しいディレクトリへ取得し、コミットを照合した。macOS Apple Silicon で README の手順を実行し、`doctor: OK`、`naxus`、終了0、正常系54例、依存23件の照合、HTTP 200 と本文 `ok`、サーバーの正常停止を確認した。ローカルでは既存のツールキャッシュを使用した。

[初回の CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50341665146) で Xcode の clang を直接起動すると SDK の標準ヘッダーが見つからず、HTTP サンプルのビルドに失敗した。[修正版の CI](https://github.com/naxus-lang/naxus-compiler/actions/runs/50342424665) では macOS の既定コマンドを `xcrun --sdk macosx clang` に変更し、明示した CC は維持した。修正版を再度匿名取得し、SDKROOT と CC を未設定にして HTTP 200 と本文 `ok` を確認した。

## 公開前の確認

- ローカルで検証した597ファイルは初回コミット `62e18be` と内容とモードが一致した。既存の AGENTS.md と docs/README.md も保持した。
- 公開前に機密情報のパターンと導入リンクを点検した。履歴の書き換えは行っていない。
- Rust 依存23件の版を Cargo.lock と照合。依存元 manifest のライセンスは MIT が1件、MIT または Apache-2.0 が21件、さらに Unicode-3.0 を要求するものが1件。オプションの比較用クレートは別記。依存ソースや外部バイナリは同梱しない。初期の Kaleidoscope JIT デモは履歴上 `71d7bf2` でテキスト IR 出力に移行した。第三者由来コードと著作権者の最終確認、将来のバイナリ配布時の権利表示は別途必要。

## 動作確認

macOS 27.2.1、Apple M4、Apple clang 21.0.0、Rust 1.88.0、LLVM 20.1.8。隔離した展開先で既存の mise・ツール・Cargo キャッシュを利用。まっさらなマシンへの初回ダウンロードは未確認。

| 検査 | 結果 |
| --- | --- |
| M24 再現 | nullable の再代入で check が終了0、compile は終了1 |
| 変更後 | 同じ例で check と compile がともに終了1。LSP は同じ診断を1件返し、対象ファイルも一致。文と入れ子の式を検査 |
| mise trust / install / run doctor / run build / run aot | doctor 成功、naxus、終了0 |
| scripts/build-web.py と scripts/preview-health.py | DB なしで GET /api/health が HTTP 200、本文 ok、停止成功 |
| mise exec -- cargo test --workspace --locked | 231件成功。通常除外の5件は別に実行し成功 |
| 除外分 | mise exec -- cargo test --workspace --locked -- --ignored --skip pg_handle_lifecycle と mise run aot-pg-isolated |
| mise run check-examples | 正常系54例と意図的な DI 違反。M24 と正常系全54例の IR がバイト単位で一致 |
| LSP の mise run test | 40件成功 |
| mise run check-m24 / aot-web-pg-isolated | HTTP、TLS、WS、SSE、隔離 DB の接続固定、取消、回復、終了処理が成功 |
| mise run check-m24-linux | Linux AArch64 コンテナで HTTP、TLS、隔離 PostgreSQL が成功。Linux での compiler 導入は対象外 |
| mise run test-perf | 21件成功 |
| mise run perf-compare -- 5f0ff06 --quick --runs 11 | bench と compiler-mini の38項目が OK。測定 ID は 20261218T163310.982398Z。全入力測定は未実施 |

## HTTP の未解決事項

同じ Go 負荷生成器（benchmarks/http-src/load.go）で 127.0.0.1 の health に256接続し、各接続の初回往復後に100 ms 負荷をかけた。試行間隔は550 ms。失敗は接続数ではなく、途中でエラー終了した試行数。再試行による置き換えは行っていない。

| 条件 | 失敗試行 |
| --- | --- |
| M24 一斉開始 | 7 / 12 |
| 公開候補と同じコードの段階開始（32接続ずつ5 ms間隔） | 0 / 12 |
| 同じバイナリで一斉開始 | 6 / 12 |
| 一時ビルドでワーカーの連続受付制限を緩和 | 1 / 12 |
| 最大32件ずつソケット設定前に受付 | 5 / 12 |
| 最大256件の先行受付と listen 引数4096（間隔400 ms） | 1 / 18 |

各試作は失敗が残り、接続上限やワーカー間の負荷配分にも影響し得るため採用していない。現行の C ランタイムは変更していない。ローカルの kern.ipc.somaxconn は128。段階開始と一斉開始の前後で netstat の listen queue overflow は0のままだった。追加の計測用ビルドでは12試行中7回失敗し、送信元ポートが分かった3件すべてで accept 成功記録がなかった。残る4件は対応不明。

切り分け用の最小 C サーバーと単発 Go クライアントでは、SIGPIPE 処理を加えた再試験で listen 引数256と4096の各8試行が成功した。負荷生成器と応答方式が異なるため直接比較はできない。原因は未確定。OS 全体の設定変更、暗黙のリトライ、段階開始への置き換えは行わない。

同じ Go 負荷生成器を使った追加試験では、受付と応答を分離した最小 C サーバーが合計24試行成功。Naxus の一時ビルドでメインスレッドから各ワーカーのパイプへ接続を振り分けると、初回18試行は成功したが、追加36試行で2回失敗した。この試作も未採用。受付の分離だけで解決したとは判断できない。

[一斉接続の再現スクリプト](m25-connections.py) は server を起動し、段階開始と一斉開始を個別に集計する。[naxus-benchmarks](dev-setup.md#性能測定) の Go 負荷生成器を使い、compiler のルートから次のコマンドで実行する。最終候補で各3回の動作確認を行い、段階開始0件、一斉開始2件の失敗を検出し、終了1を確認した。

```sh
mise exec go@1.26.12 -- python3 -B ../naxus-docs/design/m25-connections.py out/web/app
```

## 今後の検証

一斉接続は英日 README に記載した既知の制限として Alpha で調査する。[M25 公開計画](m25-release.md) に沿って、配布版の導入、外部依存と権利表示も確認する。
