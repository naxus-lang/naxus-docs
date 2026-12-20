# int / boolean プリミティブ

Status: Accepted

repos:

- naxus-compiler#（マージ後に更新）

## 決定

| 型名 | LLVM | リテラル | 用途 |
|------|------|----------|------|
| **`int`** | `i64` | `42`（小数点なし） | 整数演算・struct フィールド・メソッドの仮引数/戻り |
| **`boolean`** | `i8`（0/1） | `true` / `false` | 条件・比較結果・struct フィールド |
| **`double`** | `double` | `3.14` など | 従来どおり（TS の `number` に相当） |
| **`string`** | `ptr` | `"…"` | 従来どおり |

- **`int` と `double` は混ぜない**（演算・代入は同型のみ）。JSON の「全部 number」は表層では分ける。
- **`App.run()` の戻りは `double` または `string` のみ**（`check` と codegen で検証）。
- **条件式**（`if` / `for` / 三項）: `double` / `int` / `boolean`（非ゼロ / `true` を真とする）。
- **struct フィールド**は `double` | `int` | `boolean` | `string`。
- **デコレータ定義 class の ctor** は `string` | `double` | `int` | `boolean`（[0016](0016-compile-time-decorators.md) 追従）。
- **所有権**: `int` / `boolean` は `double` / `string` と同様**コピー**（[0013](0013-ownership-static-check-mvp.md) 追従）。

## 演算（MVP）

- `int` 同士: `+ - * /` → `int`；比較 → `boolean`
- `boolean` 同士: `==` `!=` のみ → `boolean`
- `string` の `==` / `!=` は従来どおり（ルート合成は `double` 0/1 のまま）
- `double` 同士: 従来どおり

## 後続

- POST / JSON 時のフィールドマッピング
- 必要なら `number` エイリアス表記（意味は `double`）