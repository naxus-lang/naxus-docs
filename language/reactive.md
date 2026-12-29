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

## 開発 SDK のローカル購読とストリーム

Native の `Subject<int>` では、同期購読に加えて、未変換の通知を固定容量のキューに入れられます。次の例は 2、3 の順に表示します。最初の 1 は満杯時に取り除かれ、完了しても未読の 2 と 3 は残ります。

```typescript
class App {
  async run() {
    let s = new Subject<int>();
    let xs = s.asObservable().toAsyncStream({ capacity: 2, overflow: Overflow.DropOldest });
    s.next(1);
    s.next(2);
    s.next(3);
    s.complete();
    for await (let x of xs) { console.log(x); }
    return 0.0;
  }
}
```

`for await` は現在のキューが空になるまで進みます。`break` した後は次のループで残りを読めます。同時に複数のループで読み取ることはできません。`asObservable()` で渡した購読専用の値からは発行できません。

| 容量 2 に 1、2、3 を送った場合 | ローカルの toAsyncStream | バッファ付き subscribeAsync | Web の応答用ストリーム |
|---|---|---|---|
| DropOldest | 2、3 | 2、3 | 2、3 |
| DropNewest | 1、2 | 1、2 | 非対応 |
| Latest | 3 | 3 | 非対応 |
| Error | 満杯で失敗 | 満杯で失敗 | 非対応 |
| Wait | 非対応 | 1、2、3 を順に待機して発行 | 非対応 |

ローカルの容量は 1〜1024 の整数定数です。既定の `Overflow.Error` を使う場合は `import { ReactiveError } from '@naxus/reactive';` が必要です。満杯時には `ReactiveError` の `code` に 1 が渡ります。`Wait` では発行ごとに `await s.nextAsync(x)` を使います。バッファ付き購読は `await sub.join()`、次の `await s.nextAsync(x)` または完了時に保留値を処理します。`sub.unsubscribe()` と `await sub.unsubscribeAsync()` は保留結果を通知せずに解除します。

ローカルの同期購読では `subscribe({ next: x => console.log(x), complete: () => console.log(0), error: e => console.log(e.code) })` で各通知を受け取れます。最初の完了またはエラーで終了し、その後に登録した購読には該当する終了通知を一度だけ渡します。エラーを扱う場合も `ReactiveError` を import してください。処理されないエラーは発行側に伝わります。

この表は自己ビルドした開発 SDK での対応範囲です。JS のコンポーネント所有の同期購読や、旧コンパイラの時間演算子とは区別します。
