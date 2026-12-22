# JSON の List / Map と DB 部分更新

Status: Accepted（コレクション規則）/ DB 部分更新は **将来 API**

repos:

- naxus-compiler#9c60cd0

## List / Map の JSON 正規化（`sem/json.rs`）

struct フィールド例:

```nx
struct Row {
  tags?: List<string>;
  meta?: Map<string, string>;
}
```

| 状況 | `tags?: List<T>` | `meta?: Map<string, V>` |
|------|------------------|-------------------------|
| キー無し / JSON `null` | **null** | **null** |
| `[]` / `{}` | **空 List（要素 0）** | **空 Map（エントリ 0）** |
| 値あり | 配列を要素ごとに正規化 | オブジェクトを string キーで正規化 |

- **`[]` / `{}` を null にしない**（TypeScript の空配列・空オブジェクトに寄せる）。
- Map のキーは JSON 上 **常に string**（[0021](0021-nullable-struct-fields.md) と同じ）。
- 入れ子 `Map` / `List` を Map の値にするのは **未対応**（ADR 更新前に実装を増やさない）。

### `Json.decode` ランタイム（MVP）

| フィールド型 | ランタイム |
|--------------|------------|
| `List<string>` / `List<string>?` | `naxus_list.c` + `naxus_json_fill_list_string` |
| `Map<string, string>` / `Map<string, string>?` | `naxus_map.c` + `naxus_json_fill_map_string` |
| 入れ子 List/Map を Map の値にする | **未対応**（上表どおり） |
| `Json.decode<List<Struct>>(string)` | JSON 配列を要素 struct の所有 `List` にする。空配列は要素 0。途中の不正要素はそこまでの行と文字列を解放し、失敗を `Json.peekDecodeOk()` で示す。入力は `string` であり、extern の生バッファは呼び出し側が `string` にしてから渡す |

規則の正本は **`sem/json.rs` + テスト**。スモーク: [`examples/http/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/http)（`CreateUser.tags` / `meta`）、[`examples/json-list/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/json-list)、`mise run aot-http`。

## DB と「optional」— TS の `undefined` vs `null` と naxus

TypeScript / Nest / TypeORM ではおおよそ次の切り口がある:

| 意味 | TS 側のイメージ | JSON での表現 |
|------|-----------------|---------------|
| 列を触らない | `undefined` / フィールド省略 | キー **無し**（`JSON.stringify` が落とす） |
| NULL に更新 | `null` | キーあり・値 **`null`** |
| 値を更新 | 具体値 | キーあり・値あり |

**naxus に `undefined` はない**（[0021](0021-nullable-struct-fields.md)）。DB 連携では **操作モード** で分ける:

### 1. 全文置換（create / `PUT` 的な `Json.decode`）

今の **`Json.decode<Struct>(body)`** と同じ:

- struct に無いキー → **エラー**
- 無い nullable キー → **null**（「意図的に未設定」）
- `[]` / `{}` → **空コレクション**

→ **送信 JSON がその行の完全なスナップショット**。

### 2. 部分更新（将来: `Json.patch<Struct>` / repository API）

Nest の `PartialType` + PATCH に相当する **別 API** を用意する:

| JSON | DB 動作 |
|------|---------|
| キー **無し** | その列は **更新しない**（TS の omit / undefined に相当） |
| **`null`** | 列を **NULL** に更新 |
| 値あり | その値に更新 |
| `[]` / `{}` | **空コレクション**に更新（null ではない） |

**`Json.decode` に部分更新の意味を混ぜない**（create と patch でルールが逆になるため）。

## 関連

- [0021](0021-nullable-struct-fields.md) — `field?: T` とプリミティブの null 規則
- [0012](0012-std-map-ownership-and-struct-refs.md) — 組み込み `Map`