# WebSocket と SSE

WebSocket は双方向のメッセージを扱い、受信は `for await` で処理します。SSE はサーバーからのイベント配信に使います。[HTTP](http.md) の通常応答に加え、切断時の待機解除とスコープの終了を検証します。

[ADR 0076](../adr/compiler/0076-web-application.md)

## 自己ホスト開発版の配信

`HttpServer` で `@Sse` と `@WebSocket` を利用できます。同期の `Http.serve` には配信用の待機処理がありません。

- SSE では `yield Sse.event("1", "ready", text, 2000);` の順に ID、イベント名、本文、再試行間隔を渡します。送信時は id、event、retry、data の順です。本文の CR、LF、CRLF ごとに data 行を作り、末尾の改行による空行も残します。イベントの最後に空行を送ります。
- WebSocket はバージョン13で、Origin があるときは Host と照合します。`messages()` と `send` は受信した種類で応答します。`binaryMessages()` と `sendBytes(message.bytes)` の組ではテキスト受信時に1003で閉じます。上限は1メッセージあたり1 MiB です。分割受信の途中の Ping にも Pong で応答し、受信途中のデータを保持します。継続の順序や終了コードが不正な場合は1002、テキストの UTF-8 が不正な場合は1007、上限超過は1009で閉じます。
- 自己ホスト開発版の `send` は文字列を1つ受け取ります。`sendBytes` は `binaryMessages()` で受け取った現在の `message.bytes` を送信中だけ借用します。メッセージ全体や文字列を `sendBytes` に渡すと、コンパイル時に拒否します。
- 通常の完了では購読済みの値を順に読み切れます。待機中の切断では要求を中止し、購読を取り消して保留値を破棄してから記憶域を解放します。配信開始後に通常の HTTP 応答を重ねて送りません。

[購読の寿命](../adr/compiler/0075-reactive-subscriptions.md)と[通信側の処理](../adr/compiler/0076-web-application.md#開発版の経路と配信の責務)を参照してください。

## Native の依存

自己ホスト開発版の標準 SDK では、平文の SSE だけを使う場合に WebSocket と `libcrypto` は不要です。キュー付きの SSE でも同じです。WebSocket だけを使う場合は SSE を含めず、接続時に使う `libcrypto` をリンクします。

[TLS を設定したリスナー](http.md#開発版の-https)には `libssl` と `libcrypto` が必要です。TLS 上の SSE だけなら WebSocket の実装は含めません。WSS では TLS と WebSocket が使う `libcrypto` を一度だけリンクします。

[配信の実装を選ぶ仕組み](../adr/compiler/0076-web-application.md#開発版の配信とリンク入力)を参照してください。
