# WebSocket と SSE

WebSocket は双方向のメッセージを扱い、受信は `for await` で処理します。SSE はサーバーからのイベント配信に使います。[HTTP](http.md) の通常応答に加え、切断時の待機解除とスコープの終了を検証します。

[ADR 0076](../adr/compiler/0076-web-application.md)
