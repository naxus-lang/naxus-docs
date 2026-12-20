# 非同期の再開処理

`mise run structure -- async_flow` で共有解析器と LLVM の両方を確認します。解析側で各タスクの再開点を作り、入れ子のグループには親の継続を対応付けます。LLVM 側はこれを復号してキューと失敗時の解放経路を生成します。項目の変更時は両側の resume の試験と[入力順](../language/async.md)を確認します。

[ADR 0073](../adr/compiler/0073-lexical-functions-and-async.md) · [ADR 0074](../adr/compiler/0074-async-io-and-cancellation.md)
