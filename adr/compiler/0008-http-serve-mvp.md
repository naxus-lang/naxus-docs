# Http.serve MVP（builtin）

Status: Superseded by [0014](0014-http-request-response-handler.md)（`handle()` 無引数 API）

repos:

- naxus-compiler#d588924

組み込み **`Http.serve(port, this.<field>)`** — `import` 不要。`port` は **`double`**。第2引数は ctor の **クラス型**フィールド（`this.x` のみ）。レシーバクラスの **`handle()`**（戻り **`string`**）が **GET `/`** の `text/plain` 本文。他パスは **404**。単一スレッド・ブロッキング。

ランタイムは [`runtime/naxus_http.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_http.c)。境界はおおよそ `double naxus_http_serve(double port, void *inst, const NaxusString *(*handle)(void *))` — 成功時はリクエスト処理ループで戻らない想定。失敗時のみ **非ゼロ `double`** を返す。式の型は **`double`**。

大きなサンプル・curl 手順は **`naxus-kickstart`**。コンパイラ側は builtin + runtime + [`examples/http/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/http) のスモークのみ。後続でメソッド名の第3引数化・std 移行可。