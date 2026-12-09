# コンパイル時デコレータ基盤

Status: Accepted

repos:

- naxus-compiler#e716134

Nest / Spring は**実行時**に注釈と DI を解釈する。naxus は compile-time DI・AOT のため、デコレータの**効果**もコンパイルパイプラインで扱う。一方で **Nest 風の見た目**（`@Foo(...)`）と **stdlib / ユーザーによる定義 class** は許可する。

## 決定

| 項目 | 内容 |
|------|------|
| 組み込みメタ | **`@decorator()` のみ**（`()` 必須・引数なし）。識別子 `decorator` は予約 |
| 定義 | `@decorator()` が付いた **class** がデコレータ定義。ctor の型が適用時引数のスキーマ |
| 適用 | class / method 直前の **`@Name(...)`**（`()` 必須）。`Name` は定義 class 名と一致し、import 推移閉包に含むこと |
| 効果 | **`.nx` では実行しない**。`compile-time decorator handler`（Rust）が `resolve` 時に副作用モデルを生成 |
| handler 未登録 | **warning**（コンパイルは継続。効果なし） |
| DI | デコレータは **provider グラフを変えない**（[0001](0001-compile-time-di.md)） |

定義 class の ctor に `string` / `double` / `int` / `boolean` だけ書ける（スキーマ用。[0018](0018-int-boolean-primitives.md)）。通常 class の ctor 制約（クラス型 DI）とは別扱い（`load` で除外）。

## パイプライン

`load` → `resolve`（DI 閉包）→ **`process_decorators`**（定義収集・適用検証・handler 実行）→ `check` → codegen。

成果物は `ResolvedDi.decorator_artifacts` と `ResolvedDi.warnings` に載せる。warning は `naxus compile` が `>?` で表示。

## handler レジストリ

`naxus-syntax` の `sem/decorators/registry.rs` に handler 一覧を置く（当面は同梱のみ）。公式 HTTP の `Get` / `Controller` は [0017](0017-http-route-decorators.md)。

**将来**: 別 crate から registry に登録する形へ切り出し、サードパーティ拡張の第一歩とする（ランタイム反射は採用しない）。

## 採用しないもの

- `@Injectable` / `@Module` によるランタイム DI（[0001](0001-compile-time-di.md)）
- ユーザー定義デコレータの **`.nx` 内での効果実行**（コンパイル時 VM は別 ADR）
- struct / トップレベル関数へのデコレータ（MVP）

## 関連

- 意味解析の所在: [0004](0004-semantics-in-naxus-syntax.md)
- LSP 診断は `naxus-syntax` 追従（構文ハイライトは `naxus-lsp` の TextMate で `@` / `@decorator()`）