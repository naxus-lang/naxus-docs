# 購読と解除

購読の戻り値を保持しない場合も、購読したブロックの終了まで有効です。同じブロック内の代入では購読を移動します。解除は複数回呼び出せます。配信中の自己解除には `s.subscribe((x, sub) => sub.unsubscribe())` を使います。

[ADR 0075](../adr/compiler/0075-reactive-subscriptions.md)

## JS のコンポーネントが所有する購読

[マウントする画面](templates.md#コンポーネントの生成と破棄)ではサービスの `private updates = new Subject<int>();` から `Observable<int>` を返し、コンポーネント内で所有者を指定して同期購読できます。

```typescript
onInit(): void {
  this.events.updated().subscribe(this, n => this.record(n));
}
```

この購読は `onInit()` の終了後も有効です。発行側が `this.updates.next(n)` を呼ぶと、配信開始時の登録順に通知し、途中で解除された購読は飛ばします。同じ発行元への再入はエラーです。破棄時にはそのインスタンスの購読だけを解除します。JS 開発版の対応範囲はこの同期経路です。ローカルの Subject、非同期購読や演算子列は含みません。

[Store の Selector 購読](../packages/store.md#導出と通知)も所有者の破棄時に解除します。Selector は初回に現在値を渡し、以後は同値の結果を抑制します。通常の Subject や子の EventEmitter の配信規則は変わりません。
