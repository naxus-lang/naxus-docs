# HTTP 表層 .nx + 床 C／Map は組み込み

Status: Accepted

repos:

- naxus-compiler#8c22567

## HTTP

| 層 | 方針 |
|----|------|
| **表層** | `.nx` — [`compiler/packages/@naxus/http/`](https://github.com/naxus-lang/naxus/tree/main/compiler/packages/@naxus/http)。**推奨**: `@Get` / `@Controller` でルート定義しコンパイラが `handle` を合成（[0017](0017-http-route-decorators.md)）。**代替**: 手書き **Router** + `HttpMatch` で `handle(req)` を自前実装 |
| **入口（当面）** | 組み込み **`Http.serve`**（[0014](0014-http-request-response-handler.md)）。**別 repo の std 化は急がない** |
| **床** | C — `runtime/naxus_http.c`、ABI で struct をやり取り |

将来 `Http.serve` を `.nx` の薄いラッパに移しても、**表層 nx・床 C** は変えない。

振り分け例: [`examples/http/health-controller.nx`](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/http/health-controller.nx)（`@Get`）。`mise run aot-http`（`/`・`/health`・404）。手書き Router パターンは `HttpMatch` / `HttpResponses` を継続利用可。

## Map

**TypeScript の組み込み `Map` と同様、言語組み込みのまま維持**（`new Map<K,V> { … }`、`import` 不要）。

- 実装: `runtime/naxus_map.c` + コンパイラの組み込み型（[0012](0012-std-map-ownership-and-struct-refs.md)）。
- **「std ライブラリ .nx に Map を書く」方向は採用しない**（検証 spike の名前に std が付いていたが、製品方針は builtin）。

## 関連

- インメモリ KV（[0009](0009-in-memory-kv-mvp.md)）は deprecated 方向のまま。新規は Map 優先。