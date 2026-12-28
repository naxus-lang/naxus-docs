# CONCURRENCY-0001 自己ホスト版が Channel.close を拒否する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #15](https://github.com/naxus-lang/naxus-docs/issues/15) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | 実装由来 |
| 判定根拠 | ADR 0072 とランタイムにある close を自己ホスト版の既存の受信型別処理が扱わず、send の検査へ進みます。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 仕様との不一致 |
| 関連工程 | M32.7.2・M21・M25 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

M26.5.2 抽出後の保存 SDK（naxus-compiler SHA-256 先頭 3aeb4695b33b、ソース基準 e129b0b） の Native で `let q = new Channel<int>(1); q.close();` が expected send になります。compiler/src/semantic/body/calls/receiver-plan.nx の Channel:int 分岐は receive と send に限られます。ADR 0072 と compiler/scripts/check-m21.py は close を扱い、runtime/naxus_threads.c にも close 処理があります。

## 原因の仮説と影響範囲

待機を解くための終了操作を開発版で書けません。旧コンパイラの試験だけではこの差を検出できません。

## 改善案

自己ホスト版の型検査から実行時呼び出しまでを接続し、共通の互換試験に加えます。

## 解決条件と検証方法

正常終了、残値を順に受け取る場合、空の受信・満杯の送信の待機解除、閉鎖後の失敗を時間制限付きで検査します。
