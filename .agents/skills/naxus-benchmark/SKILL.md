---
name: naxus-benchmark
description: Naxus の性能測定、変更前や Alpha との比較、機能別・言語間比較、レポートの再判定に使います。
---

# 性能測定

[測定環境](../../../development/benchmarks.md)を確認します。実行場所は naxus-benchmarks です。対象は NAXUS_COMPILER または隣接する `naxus/compiler` です。対象の HEAD と差分、比較元の存在を確認します。既存レポートの説明だけなら計測しません。

| 目的 | 選択 |
|---|---|
| 現状 | `mise run perf-quick` で単独測定。回帰判定はしません |
| 未コミット差分 | `mise run perf-compare -- HEAD` |
| コミット済みの変更 | 変更前の SHA を特定し HEAD の位置に指定。無関係な作業差分を混ぜません |
| 長期比較 | `mise run perf-compare -- 1991c10 --strict`。固定基準は v0.1.0-alpha.1 |
| 機能追加・共通処理の変更 | [未使用時の回帰判定](../../../development/benchmarks.md#未使用時の回帰判定)で同じ入力を比較。macOS の SDK 比較は `perf-unused`、対象機能に固有の対照も追加 |
| 特定機能・言語 | [測定側 README](https://github.com/naxus-lang/naxus-benchmarks#readme) の該当節と mise タスクを確認。例は perf-async、perf-http-languages、bench-incremental |

同じ環境・入力で交互に比較し、並行ビルドを避けます。`out/perf/` の対象レポートから比較元、対象、環境、入力、反復数、中央値と差を示します。コンパイル時間、実行時間、メモリを分け、レポートへのパスを添えます。

[判定方針](../../../adr/common/0007-performance-measurement.md)と測定側の閾値に従います。RECHECK は条件を揃えて反復数を増やし再測定、WARN は警告、REVIEW は要調査です。終了コードが 0 でも未確定項目を明記し、必要な項目だけ生データを開きます。
