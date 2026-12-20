# std Map 検証 — 所有権と struct 参照

Status: Accepted

repos:

- naxus-compiler#194d3f4

**目的**: [0011](0011-struct-method-params-by-ref.md) の **参照渡し** と **組み込み Map 内データの所有** を両立する規則を固定する（spike 名称の「std」は検証時の呼び方。**製品方針は組み込みのまま** — [0015](0015-http-surface-map-builtin.md)）。

## 規則（spike 時点）

| 操作 | 規則 |
|------|------|
| `lengthSq(p: Point)` など | **`p` は呼び出し元のスタック `alloca` への `ptr`**。メソッド中のみ有効（`run()` 戻りで無効） |
| `getPointInto(key, dest: Point)` | **Map → `dest` へフィールドコピー**。`dest` もスタック参照 |
| `setPoint(key, p: Point)` | **読み取り + Map 内へコピー**。`p` のスタック寿命と Map 内値は独立 |
| `getString` / `let s = …` | Map 内は所有文字列；**ローカルへは `naxus_string_dup`**（0009 と同型） |
| Map 内部ポインタを Nx に返す | **NG**（`Kv.get` 型の悬空参照を std では採用しない） |

## シナリオ表

| シナリオ | 判定 |
|----------|------|
| `let p = Point{…}; geo.lengthSq(p)` | OK（スタック参照） |
| `map.setPoint("k", p);` 後も `p` を読む | OK（Map はコピー所有） |
| `getPointInto("k", q); geo.lengthSq(q)` | OK（コピーアウト + 参照） |
| `getString` の返りを `dup` せず `del` 後に使う（Kv 型） | NG → **dup 必須** |
| `getPoint` が内部 `ptr` を返す案 | NG |
| メソッド仮引数に Map エントリ内部を直接渡す | NG |

メソッド名と欠落時の扱いは [0034](0034-map-list-copy-api.md) に置き換わった。以下はこの検証時点の記録である。

## spike API

組み込み **`Map`**（`new Map<K,V> { (key, value), … }` で生成、`this` `ptr` 単位の表。`import` 不要。MVP: `K` は `string`、`V` は `string` または struct）。実装 [`runtime/naxus_map.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_map.c)、例 [`examples/map/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/map)。

- `setString(key: string, v: string)` / `getString(key: string) -> string`
- `setPoint(key: string, p: Point)` / `getPointInto(key: string, dest: Point)`

`mise run aot-map` — Point 経路で **exit 25**（`GeometryService.lengthSq`）。

**次フェーズ**: ジェネリクス `Map<K,V>`、組み込み `Kv` deprecated、明示 `free` / LRU。