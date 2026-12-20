# 非同期処理

`await Task.all(xs.map(x => this.work(x)))` は子ごとに異なる中断位置を扱います。結果は入力順に並び、完了順では並べ替えません。個別の再開、タイマー、I/O のキャンセルは[コンパイラの再開処理](../compiler/async.md)に関係します。

[ADR 0073](../adr/compiler/0073-lexical-functions-and-async.md) · [ADR 0074](../adr/compiler/0074-async-io-and-cancellation.md)
