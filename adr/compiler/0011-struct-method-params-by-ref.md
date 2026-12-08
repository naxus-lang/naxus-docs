# struct メソッド仮引数（参照渡し）

Status: Accepted

repos:

- naxus-compiler#194d3f4

メソッド仮引数に型注釈を導入する。**`lengthSq(p: Point)`** のように struct を受け取り、呼び出しでは **既存インスタンスへの参照**（LLVM `ptr`、コピーしない）を渡す。名前だけの仮引数 **`sum(a, b)`** は従来どおり暗黙 **`double`**。

被呼び出し側の `p.field` は参照先を読む（MVP 例は読み取り中心。フィールド代入は呼び出し元に反映されうる）。**出力先**の struct 参照（例: [0012](0012-std-map-ownership-and-struct-refs.md) の `getPointInto(key, dest: Point)`）も同じく **`dest` のスタック `alloca` への `ptr`** のみ。

**所有権・ムーブ・明示 borrow** は本 ADR では定めない。[0010](0010-struct-mvp.md) と同様、std **`Map`** 化や KV 置き換えを設計するときに寿命・コピー方針をまとめる。組み込み `Kv` とは独立。

スモーク: [`examples/struct/`](https://github.com/naxus-lang/naxus-compiler/tree/main/examples/struct) の `GeometryService.lengthSq(p: Point)` + DI。