# M23・M23.5 のイベント配信と購読の寿命

Status: Accepted（初版の範囲）。[ADR 0070](0070-concurrency-async-and-observables.md) のイベント配信案を以下の範囲で具体化する。

repos: [naxus-compiler#880ba61, naxus-lsp#191f1df, naxus#c7e8f35]

実装前の基準は compiler `2ddd451`、LSP `74023d2`。

## M23 の同期配信

```ts
let s = new Subject<int>();
let values: Observable<int> = s;
let first = values.subscribe(x => console.log(x));
values.map(x => x * 10).take(2).subscribe(x => console.log(x));
s.next(1);
first.unsubscribe();
s.next(2);
s.complete();
```

出力は 1、10、20。発行権限を外部へ渡さずに購読を提供できるよう、暗黙の一方向の借用と `s.asObservable()` を認める。購読専用の値への next、complete、error はコンパイルエラー。ローカル変数と後述の Provider の公開メソッドに限定し、任意の引数・戻り値・コンテナへの保存は対象外。

- 戻り値を受け取らない場合も購読したブロックの終了まで有効。最後に変数を参照した位置で解除しない。`let b = first` は同一ブロックでの移動。解除は何度でも安全。自己解除は `s.subscribe((x, sub) => sub.unsubscribe())`。外部の購読ハンドルや発行元の捕捉を禁止する。
- next の値を一度評価し、登録順に実行する。同期コールバックの throw は以後の配信を中断し既存の例外経路に従う。明示的な終了は `subscribe({next: x => ..., complete: () => ..., error: e => ...})` で受け取れる。complete または error 後は値を配信せず、新しい購読者には終了を通知する。error には `stdlib/reactive/reactive-error` の ReactiveError を import する。保持するのは code。未処理のエラーは throw で伝播する。
- int、double、boolean、string の捕捉は読み取り専用の値。解除で配信を止め、捕捉の記憶域はブロックの解放規則に従う。struct のスカラー項目と List の長さ・スカラー要素は同期的に参照できる。所有者の保存・変更や非同期への持ち越しは認めない。借用イベントの演算子は take のみ。
- ローカルの登録地点をコンパイラで展開する。動的登録表やワーカーは不要。`Subject.fixed<int>(n)` の容量は字句的な登録地点数で検査する。先に解除しても登録地点は減らない。展開量は発行地点と購読地点の組み合わせで増えるため、大規模な生成コードのサイズは継続測定する。

## M23.5 の演算子と待機

map、filter、定数の take をチェーンできる。数値と boolean の distinctUntilChanged は先頭に置く。Observable.merge で同型の発行元を合成する。Observable.combineLatest は数値・boolean の最新値が全てそろってから通知し、名前付きまたは配列の分割代入で受け取る。直後は take と subscribe に対応する。

```ts
let updates = new Subject<int>();
let sub = updates.mergeMap(x => this.load(x), 3).subscribe(x => console.log(x));
for await (let id of this.ids()) {
  await updates.nextAsync(id);
}
updates.complete();
```

[ADR 0074](0074-async-io-and-cancellation.md) の協調実行を使用する。concatMap と幅省略または 1 の mergeMap は直列。幅 2〜1024 の mergeMap は先頭に置き、int を受け取る同一クラスのメソッドからスカラーの Future を得て同期購読へ渡す。空きがあれば新しい処理を最初の中断まで進める。満杯なら 1 件の完了を待って空いた枠へ次の入力を入れる。結果は完了順。処理中の値と再開位置は購読ごとの固定長領域に保存する。1 購読の領域は最大 256 KiB。保存できる値は既存の可変長 Task と同じく int、double、boolean に限る。

`switchMap(x => this.load(x))` は同じ制約のもとで 1 件だけを保持する。次の入力で直前の中断中の処理を取り消し、最新の処理を開始する。別の購読が同じメソッドで走っていても、その待機は解除しない。いずれも発行と join・complete が実行を進める。最後の待機中の処理を回収するには `await sub.join()` または `s.complete()` を呼ぶ。

```ts
let sub = s.subscribeAsync(x => this.save(x), {
  capacity: 8, concurrency: 2, overflow: Overflow.DropOldest
});
s.next(1);
await sub.join();
```

- バッファなしの subscribeAsync は Future を返す関数を取り、発行側が nextAsync を await する。for await で AsyncStream から明示的に転送できる。
- 未変換の int のみ容量 1〜1024 の固定長リングに保持できる。同期 next は格納し、join、complete、または次の nextAsync で処理する。concurrency は既定 1、最大で容量まで。2 以上は空き枠を再利用しながら同一クラスの非同期メソッドを実行する。
- DropOldest は最古、DropNewest は新着を捨てる。Latest は最新 1 件だけを保持。Wait は nextAsync を要求する。既定の Error は ReactiveError の import が必要で、満杯時に code 1 を送出する。
- unsubscribe と await unsubscribeAsync は待機列を破棄し、購読に紐付くタイマーや I/O を解除する。保留中の結果は通知しない。既にワーカーが処理中のシステムコールは終了を待ってから記憶域を解放する。完了済みの副作用は巻き戻さない。

## 時間・ストリーム・スレッド間転送

- async 内で数値・boolean の発行元に `debounce(ms)` または `throttle(ms)` を先頭に置く。定数は 0〜2147483647 ミリ秒。単調時計を使用し、後続演算子と購読は同期に限定する。throttle は区間の最初の値を通知する。debounce は次の入力で期限を確認する。join では残り時間を待ち、complete では直ちに最後の値を通知する。発行が途切れたまま join も complete もない場合に、独立したタイマーコールバックは走らない。
- `let xs = s.toAsyncStream({capacity: 8, overflow: Overflow.DropOldest});` は int の未変換の通知を所有する。for await で現在の待ち行列が空になるまで消費し、break で残した値は次回に読める。終了後も保留値を読める。Wait と複数の並行消費者には対応しない。
- M21 のスレッドには `Channel<int>` を渡す。所有側は同期の `s.nextFrom(channel)` を呼ぶたびに 1 件受信し、登録順に配信する。受信はブロッキングなので async 内では拒否する。別スレッドに Provider や Subject のアドレスは渡さない。

## DI と Lifecycle

```ts
private updates = new Subject<string>({arena: 32});
updated(): Observable<string> { return this.updates; }
async publish(value: string): Future<void> {
  await this.updates.nextAsync(value);
}
```

アプリ共有の発行元は int、double、boolean、string に対応する。購読側は `this.events.updated().subscribe(this, x => this.record(x))` または `this.events.updated().subscribeAsync(this, x => this.save(x))` と書く。第 1 引数の Provider が所有者で、直接のインスタンスメソッドが T を受け取る。同期は void、非同期は Future<void>。発行側は各ハンドラーの終了を登録順に待つ。文字列の借用はその呼び出し内で完結する。Provider 購読には任意の演算子チェーン、個別の手動解除や終端通知は提供しない。

- 購読ごとに登録枠の番号と世代を保存する。空き枠と登録順の双方向リストを分け、登録は償却 O(1)、個別の無効化は O(1)、全員への通知は O(n)。配信開始時の末尾までを対象とし、解除済みの枠は飛ばす。配信中の回収は配信終了時まで延期し、再入を拒否する。
- 子スコープでは領域解放前に所有する購読を外す。アプリは開始途中の失敗時も解除と発行元の停止を行い、開始済み Provider の close に進む。close からの発行は届かない。同期配信専用で非同期 close は要求しない。
- 容量を指定しない動的登録はヒープで拡張する。`{arena: n}` は 1〜65536 件の固定容量。最初の登録で M18 のアリーナを作り、登録表と解除用のハンドルを一括で確保する。解除後は再利用する。容量不足や確保失敗は既存の確保エラー経路に流す。発行元と同じ寿命のアリーナが必要なため、子スコープのアロケータは渡せない。ベアメタルではローカルの固定容量を使用する。

## 整数フィールドと未使用時のコスト

クラスの private int は開発版では 32 ビットの 0 で初期化し、同じ型で読み書きと値の返却ができる。コンストラクターから注入された依存の書き換えは引き続き禁止する。整数イベントの集計で毎回 double に変換する必要がなくなる。

同期のローカル配信、動的な Provider、並行演算子は個別に生成する。動的登録表・並行再開用のランタイムは到達するシンボルから別々に選ぶ。通常の非同期プログラムには購読ごとの識別子や解除処理を追加しない。

## 自己ホスト開発 SDK での分担（M32.7.2）

[課題 17](https://github.com/naxus-lang/naxus-docs/issues/17) の案 C を採用する。配信時の判断は `@naxus/reactive` の Naxus ソース `reactive-policy.nx` に置く。コンパイラ自身がこのパッケージを読み、対象の API と演算子に応じて必要な分岐を生成する。実行時に方針名を比較したり、全ての購読に動的な表を持たせたりする必要はない。

- 型、発行権限、借用、引数、購読ハンドルの移動、ブロックの終端は意味解析で検査する。画面の所有者は `this` に限り、基底メソッドから受け取る `this` もその派生実体を指す。通常引数として借りた画面は所有者にできず、通知先にも持ち出せない。状態のない単一サービスでも、購読の所有者なら破棄時に照合できる識別子を持たせる。`close()` に入る前に自身の購読を外し、同型の他の実体には通知を続ける。
- 登録順に配信開始時点の末尾まで進み、各呼び出しの直前に解除を確認する。同期の変換や通知が失敗したら後続へ進まない。非同期の演算子で既に待機中の結果は、完了時に従来どおり登録の逆順で各グループを回収する。グループ内の実行順は協調スケジューラが管理する。解除は待機を取り消し、保留結果を通知しない。
- Native は展開可能なローカル同期購読を発行地点に展開する。動的に増減する登録と中断のある購読には実行時の記憶域を用いる。JS は到達する同期配信にだけ登録時点の一覧と解除の確認を生成する。Store の初回通知、同値抑制、確定は Store 側で扱う。
- ローカルと Web のストリームは共通のリング操作を使う。Web では完了済みのキューを応答側に渡す。切断時にはリクエスト側から生成した取消処理を呼び、残りを破棄してから解放する。SSE の行や WebSocket フレームの処理は通信側に属する。

| C に残す操作 | 残す理由と確認方法 |
|---|---|
| `naxus_reactive.c` の領域確保、世代付きスロット、走査中の解放延期 | コールバック中に表が再配置されるため、再取得できる添字と有効な世代が必要になる。走査方向と失敗時の停止は生成側から渡す。順方向で失敗時に停止する通常の送信には同じ走査を特殊化した `nx_rx_forward` を使い、各スロットで方向や旧 ABI を判定せずに済ませる。旧 Rust 向けの `nx_rx_emit` は従来の呼出規約を維持する。再登録、解除済みの世代のハンドル、再入、途中解除を `scripts/test-reactive.c` で検査する。 |
| `naxus_observers.c` のハンドル、所有者との対応、保留グループの保持と解放 | 生成した関数が中断している間も所有者と登録の対応を保つ。`Subscription` の先頭を生成側の `%rx.slot` と合わせ、C の静的検査と実行試験で確認する。個別解除後の再解除、ブロック脱出、実体破棄、失敗時の解放を検査する。 |
| `naxus_tasks.c` のスタック、待機、再開、取消の実行 | 中断したスタックを解放する前に必要な後始末を実行する。どの待機を置き換えるかは Naxus 側が決める。`switchMap` は先行処理を取り消し、親スタックに戻ってから同じ領域で次の処理を開始する。固定の1件だけを管理する場合はグループ内に制御情報を置き、128 KiB のスタックと別に管理して常駐ページを減らす。タイマー中の解除、同期的に完了した後の再登録、単発と連続時の確保回数、別の購読への配信を照合する。 |
| `naxus_service_queue.c` のリクエスト領域、切断確認、取消関数の呼び出し | リクエスト失敗時に応答のフレームを越えて巻き戻るため、領域をリクエストに結び付ける。容量 2 の入出力、切断後の通知抑止、取消と解放の順を実通信で確認する。 |

`compiler/scripts/bootstrap/test-reactive.py` は実行結果、生成 IR、確保と解放、方針の定義元を検査する。Web 側に先頭を捨てる分岐を仮に戻した文字列も検査し、拒否を確認する。`test-http-responses.py` は実際に生成したサーバーの応答と切断を検査する。開発 SDK の対象範囲は[購読と解除](../../language/reactive.md)を参照する。
