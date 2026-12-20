# 購読と解除

購読の戻り値を保持しない場合も、購読したブロックの終了まで有効です。同じブロック内の代入では購読を移動します。解除は複数回呼び出せます。配信中の自己解除には `s.subscribe((x, sub) => sub.unsubscribe())` を使います。

[ADR 0075](../adr/compiler/0075-reactive-subscriptions.md)
