# PACKAGES-0006 HTTP のルーティング・応答規則とストリーム処理が複数の層に分散している

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #38](https://github.com/naxus-lang/naxus-docs/issues/38) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | プロトコルの責務分離 |
| 関連工程 | M32.4.1・M24・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

`compiler/src/semantic/application/service-calls.nx` が `Http.ok`、`badRequest`、JSON の Content-Type を判断します。`compiler/packages/@naxus/http/http-router.nx` と `compiler/runtime/naxus_service_http.c` にルート照合の分岐があり、`naxus_http.c` がパラメーターやクエリを解析します。SSE のイベント整形は `naxus_sse.c`、WebSocket の処理は `naxus_ws.c` にあります。

## 原因の仮説と影響範囲

[同期・非同期の HTTP サーバー](../../../packages/http.md)で同じ仕様を変更する際、確認箇所が分かれます。応答の不一致や規格違反の発生は未確認です。

## 改善案

ルート照合、クエリの解釈、ステータスや応答形式の選択、SSE・WebSocket のプロトコル規則を公式パッケージ側で管理できるようにします。ソケット、待機、キャンセル、所有権に関わる低レベル処理との境界を明記します。

## 解決条件と検証方法

- 同じ要求を同期・非同期の対応経路で検証し、正常応答、未一致、パラメーター、クエリ、JSON のステータス・ヘッダー・本文を比較します。
- [ストリーム](../../../packages/websocket.md)のイベント整形、テキスト・バイナリの送受信、切断処理を確認し、共通規則の変更箇所を一意にします。リンク対象の分離は COMPILER-0006、JSON の型変換は RUNTIME-0002 で検証します。

## 対応履歴

- 2026-12-26　M27.2（`naxus` の `9d86742`）でコンパイラ、公式パッケージ、C の実装を照合しました。通信試験は未実施です。

## RealWorld での確認範囲

WEB-0008 で Web と API が別プロセスから同じ HTTP SDK を利用し、それぞれの直接応答と同一オリジン経由の応答を比較します。ステータス、複数 Set-Cookie、Location、バイナリと本文長、拒否時の応答を同一入力で照合し、既存のストリーム試験も維持します。認証先を選ぶのは WEB-0009 です。
