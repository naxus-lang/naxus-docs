# 所有権の静的チェック MVP

Status: Accepted

repos:

- naxus-compiler#194d3f4

コンパイル時に **コピー型** と **非コピー型** の扱いを区別し、[0011](0011-struct-method-params-by-ref.md) / [0012](0012-std-map-ownership-and-struct-refs.md) の参照ルールと併せて、よくある悬空参照を防ぐ。

## 型分類（MVP）

| 分類 | 型 | 引数・フィールド経由の `return` | ローカル `return` |
|------|-----|--------------------------------|-------------------|
| コピー | `double`, `string`（`Kv.get` の `dup` 後含む） | OK | OK |
| 非コピー | `struct`, 組み込み `Map` | **NG**（引数・`this.フィールド`・引数 struct フィールド） | 所有権 **ムーブ**（メソッド戻り型は `double`/`string` のみのため、実質ムーブ後参照の検出が主用途） |
| アプリ `class` | DI 注入（`this.フィールド`） | **`this.フィールド` の return は NG** | ローカルに class は置かない（MVP） |

## チェック実装

- モジュール: [`compiler/rust-compiler/crates/naxus-syntax/src/sem/ownership.rs`](https://github.com/naxus-lang/naxus/blob/main/compiler/rust-compiler/crates/naxus-syntax/src/sem/ownership.rs)
- `check()` パイプラインから呼び出し（`Stmt::Return`・式の変数参照）
- 回帰: [`compiler/rust-compiler/crates/naxus-syntax/tests/ownership.spec.rs`](https://github.com/naxus-lang/naxus/blob/main/compiler/rust-compiler/crates/naxus-syntax/tests/ownership.spec.rs)（ミニ KV・Map・struct）

## 未対応（後続）

- `if` / `for` 分岐をまたいだムーブ解析（現在は直列ブロック中心）
- 明示 `borrow` / `mut` 注釈
- class インスタンスのムーブと DI 寿命の一体モデル