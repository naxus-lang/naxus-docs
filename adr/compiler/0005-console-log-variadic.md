# console.log の複数引数

Status: Accepted

repos:

- naxus-compiler#ad32438

**`console.log(e1, e2, …)`** — 組み込み。引数は **1 個以上**、各要素は **`double`**。同一行にスペース区切りで出力し、最後に改行する（`naxus_console_log_many` / 1 引数のみのときは `naxus_console_log`）。

意味解析で引数個数 0 を拒否する。`console.*` の他メソッドは未対応。