# LLVM コード生成

### LLVM の状態を保持する範囲

| 所有者 | 管理する情報 | 状態が有効な範囲 |
|---|---|---|
| `ModuleEmitter` | シンボル、宣言、文字列定数、出力順、分割先 | 一つのモジュールの生成中 |
| `FunctionEmitter` | 引数、ローカル変数、基本ブロック、一時変数とラベルの採番 | 一つの関数の生成中 |
| 関数内の各処理 | 解放対象、非同期の再開位置、トランザクションの開始・終了、Interceptor の順序 | 対応するスコープや呼び出しの間 |

`ModuleEmitter` は各出力単位に本文と文字列定数の一覧を持たせます。`FunctionEmitter` の `Body` は一つの関数の基本ブロックと採番を保持し、後から分岐内で必要になった確保命令も関数の入口に出力します。`builtin/json.rs` から使うメモリ確保の命令は同じ crate の `memory.rs` で生成します。早期 return、例外、非同期再開が関わる解放の順序は実行試験で確認します。

整数命令は `mise run structure -- numeric` の LLVM 側、再開点の復号は [非同期処理](async.md) を確認します。

[ADR 0003](../adr/compiler/0003-compiler-no-llvm-link.md) · [ADR 0082](../adr/compiler/0082-compiler-boundaries.md)
