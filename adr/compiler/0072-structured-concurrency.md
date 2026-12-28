# M21 のスコープ付きスレッドと並列コレクション操作

Status: Accepted（M21〜M21.6 初版）

repos: [naxus-compiler#144049f, naxus-lsp#91472de]

## 決定

[ADR 0070](0070-concurrency-async-and-observables.md) の M21 部分を具体化する。アプリでは処理対象を分割し、個々の値に対する計算を書く。長時間動く専用の仕事や通信には OS スレッドを直接使える。実行基盤を暗黙に常駐させず、スレッドを使用しないプログラムへの影響を避ける。Rust の scoped thread に近い寿命管理と Go の容量付きチャネルの考え方を採り入れ、[構文の方針](../common/0006-language-design-principles.md)に従ってアロー関数を使う。

```nx
let values = [10, 20, 30, 40];
let total = values.parallelSum(v => v * v);
Thread.scope(scope => {
  let left = scope.spawn(() => values[0] + values[1]);
  let right = scope.spawn(() => values[2] + values[3]);
  console.log(left.join() + right.join());
});
```

## 所有権と実行順序

- 同じ場所に同期なしで複数のスレッドがアクセスし、少なくとも一方が書き込みなら競合となる。親の開始前の書き込みは子から、子の終了までの書き込みは join 後の親から見える。
- 数値と boolean は開始時にコピーする。string、固定長配列、`List<int>`、数値と boolean だけの非 nullable struct は読み取りを許す。複数の子で読み取れる。親からの直接使用は最後の関連する join まで保守的に禁止する。借用元が不明な射影を拒否する。
- `scope.spawnMut(point, p => { p.x = 1; })` は外側の所有値を排他借用する。子が実行中は同じ値への別のアクセスを拒否する。`scope.spawnOwned(rows, data => { return data; })` は親の変数を移動済みにする。join で所有値として取り戻せる集約型は初版では `List<int>` に限る。未回収なら元のスロットを通じて終了後に破棄する。
- スコープと同期型の生成は具体的なクラスメソッド直下に置く。spawn と明示 join はスコープ直下で行い、ハンドルの複製、二重 join、持ち出しを禁止する。Thread.scope のブロック内の return は外側のメソッドからの早期復帰となる。子の return は末尾に限定する。
- 子の処理はスカラーのローカル、演算、条件、ループ、検証済みのコレクション操作、同期 API と数値 struct の throw に限定する。this、DI Provider、任意のメソッド、FFI、Map、NativeHandle、領域、Ref、MutRef、view、Slice、Ptr の暗黙共有を拒否する。並行処理を含むメソッド内でも明示参照の保持や一部の構文に制限がある。通常のメソッドに分離できる。
- POSIX の子は個別のエラー状態を持つ。親の例外、早期復帰、起動途中の失敗でも、外側の所有値や DI の破棄前に全員を回収する。親または明示 join の失敗を優先し、暗黙 join では開始順に最初の失敗を採用する。待機のキャンセルは元の失敗を優先する。残りのエラーのペイロードは解放する。無限ループの強制停止や一般のデッドロック検出は行わない。

## 同期

- Atomic は int、i32、u32、i64、u64、boolean に対応する。自然アラインメントを満たす領域に LLVM の atomic load/store、atomicrmw、cmpxchg を生成する。exchange、fetchAdd/Sub/And/Or/Xor、compareExchange は操作前の値を返す。boolean は加減算を除く。同期型のコピーと再代入は禁止する。
- 既定は MemoryOrder.SeqCst。Relaxed は単独の集計向けで、別の場所の書き込みを公開する保証はない。公開側の Release store を読み手の Acquire load が観測すると同期する。通常の可変値の共有制限は緩和しない。load の Release・AcqRel と store の Acquire・AcqRel を拒否する。比較交換の失敗順序には成功より強い順序、Release、AcqRel を使えない。省略時は成功順序から Release 成分を除く。
- Mutex はスカラーまたは上記の struct を保持する。struct の所有権を移す。withLock のコールバックから戻るときは失敗時も解錠する。解錠後に同じロックを獲得した処理から更新が見える。ロックの入れ子や保持中の Channel 操作は禁止する。
- `Channel<int>` は正の容量の FIFO。満杯の send と空の receive は待機する。close は待機を解除し、残った値は受信できる。閉鎖後の送信と空になった後の受信は失敗する。子の失敗によるキャンセルは待機中も定期的に確認する。対応する操作がない通常の待機は利用者が解消する。

## プール

- parallelForEach、parallelMap、parallelFilter、parallelSum、parallelCount と Parallel.invoke を提供する。明示的な ThreadPool には forEach、map、filter、sum、count、invoke がある。すべて同期的に完了を待つ。専用構文の範囲を抑え、呼び出し元にループ分割やロックを書かせない。
- int の配列、`List<int>`、数値 struct の List を分割する。forEach は所有する入力の担当要素だけを変更できる。map は int、filter は int 入力に対する boolean、sum は int、count は boolean を要求する。map と filter は入力順の `List<int>` を返す。合計はワーカー別に計算して結合する。
- 既定はメソッド内で共有する最大 32 ワーカーのプール。明示指定は 1〜64。初回の並列実行時に起動する。1 ワーカーまたは 64 要素未満では呼び出し元が処理する。invoke は 2 件以上で並列化できる。静的な区間分割のため偏った仕事量には不利となる。ワーカーを使い切る待機を避けるため、並列操作の入れ子とプールからの Channel 操作は禁止する。

## 依存と検証

初版はコンパイラの組み込みと POSIX C 実装を組み合わせる。単独の Atomic はスレッドランタイム不要。OS 依存の処理は実行先で OS を利用できることが必要になる。[手書きの依存制約の廃止](0087-browser-rendering.md#依存制約の宣言)後もこの条件は変わらない。対象は LP64。AArch64 virt の単一 CPU では Atomic を検証し、複数 CPU の起動、ホストからの同時呼び出し、既存 HTTP・KV・DB 接続の共有には対応しない。async/await は M22 で扱う。

検証手順と結果は[ロードマップ](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/compiler-next.md#m21-の検証)に記録する。
