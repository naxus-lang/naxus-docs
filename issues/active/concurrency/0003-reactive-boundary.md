# CONCURRENCY-0003 Reactive の購読管理とストリームのあふれ処理の担当範囲を見直す

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #17](https://github.com/naxus-lang/naxus-docs/issues/17) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Open |
| 重要度 | Medium |
| 分類 | 非同期処理とライブラリの責務分離 |
| 関連工程 | M32.7.2・M23・M23.5・M24 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

`compiler/packages/@naxus/reactive/` の Naxus ソースは `reactive-error.nx` のみです。`compiler/runtime/naxus_reactive.c` が購読、通知、解除を実装し、`naxus_service_web.c` はキュー満杯時に先頭を捨てます。`compiler/src/semantic/application/service-body.nx` は対応する経路で `DropOldest` を要求します。

## 原因の仮説と影響範囲

キューの意味が Web 用の処理とコンパイラにまたがり、利用先を増やす際に規則が分かれる可能性があります。購読やメモリ管理の移管可能性は未確認です。

## 改善案

[Reactive の規則](../../../language/reactive.md)に沿い、あふれ時の選択、完了、通知順をライブラリで管理する案を検証します。スコープ、寿命、スケジューラーに必要な操作は残す根拠を明記します。

## 解決条件と検証方法

- 通常利用と Web の共通対応範囲で、容量到達時の順序、完了、購読解除、待機中のキャンセルと解放を比較します。
- 共有可能な方針を集約し、専用処理が必要な場合は根拠と回帰試験を残します。Reactive 未使用時の出力も照合します。

## 対応履歴

- 2026-12-26　M27.2（`naxus` の `9d86742`）で購読処理と Web 用キューの実装を確認しました。経路による動作差は未確認です。
