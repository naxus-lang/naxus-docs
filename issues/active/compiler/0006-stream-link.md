# COMPILER-0006 SSE 単独でも WebSocket 実装と libcrypto がリンク対象になる

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #5](https://github.com/naxus-lang/naxus-docs/issues/5) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 関連課題 | PACKAGES-0006 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 不要な外部依存 |
| 関連工程 | M32.7.4・M24・M25.6・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

`compiler/examples/web` の `FeedController` に `@Sse("/events")` のみを残し、WebSocket の import とハンドラーを除きました。macOS arm64 で `NAXUS_BOOTSTRAP_TRACE=1 naxus build --release` を実行すると `naxus_ws.c` と `naxus_sse.c` の両方が選ばれ、`otool -L` に `libcrypto.3.dylib` が残りました。ストリームを除いた対照例にはありません。

## 原因の仮説と影響範囲

`compiler/src/native/linker/clang-linker.nx` の `app:sse` と `app:ws` は同じ入力を選び、`compiler/runtime/naxus_service_web.c` は SSE も `NX_WS_BINARY` の条件内に置いています。SSE だけの配布先にも追加依存が生じます。

## 改善案

両機能の使用判定と C の有効化条件を分けます。共有する通信処理と各プロトコルの境界は PACKAGES-0006 で扱います。

## 解決条件と検証方法

- 通常 HTTP、SSE のみ、WebSocket のみ、両方の 4 例を Debug・Release でビルドし、リンク入力と動的依存を照合します。他に必要な機能がない SSE 単独例から WebSocket 実装と libcrypto を外します。
- [WebSocket と SSE](../../../packages/websocket.md)の送受信、切断時の待機解除と資源解放を確認します。既存の照合試験の中断は COMMON-0002 で追跡します。

## 対応履歴

- 2026-12-26　M27.2（`naxus` の `9d86742`）で同じ IR から、`NX_WS_BINARY` を維持して WebSocket 実装と libcrypto を除いた再リンクに成功しました。両方の `__text` は 16,412 バイトでした。マクロも外すと `nx_app_emit` 等が未定義になり、通信の同等性は未検証です。
