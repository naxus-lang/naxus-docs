# インメモリ KV MVP（string → string）

Status: Accepted

repos:

- naxus-compiler#d588924

プロセス内 **シングルトン**の連想配列。**キー・値とも `string`**（`NaxusString` / IR 上 `ptr`）。組み込み **`Kv.set(k, v)`**（戻り `double` 0）、**`Kv.get(k)`**（戻り `string`、無いとき **空文字**）、**`Kv.del(k)`**（削除で `1`、無ければ `0`）。実装は [`runtime/naxus_kv.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_kv.c)。

C 境界（案）:

- `double naxus_kv_set(const NaxusString *key, const NaxusString *val)`
- `const NaxusString *naxus_kv_get(const NaxusString *key)` — テーブル内バッファ or 静的ビューへの参照（**上書き・`del` 前に使い切る**想定）
- `double naxus_kv_del(const NaxusString *key)`

`let s = Kv.get(...)` のようにローカルへ載せるときは codegen が **`naxus_string_dup`**（[`naxus_rt.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_rt.c)）で内容コピーし、`del` 後も `s` を参照可能にする。

**DI アリーナ**はオブジェクトグラフ用；KV は別レイヤの動的データ（寿命 MVP は **プロセス終了まで**・明示 `free` なし・リーク可）。分散・永続化・スレッド安全は後続。空キーは許可。

スモーク: [`examples/kv/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/kv) + `mise run aot-kv`（stdout `2`）。