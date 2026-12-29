# コンパイル時デコレータ基盤

Status: Accepted

repos:

- naxus-compiler#98cd6e0

Nest / Spring は**実行時**に注釈と DI を解釈する。naxus は compile-time DI・AOT のため、デコレータの**効果**もコンパイルパイプラインで扱う。一方で **Nest 風の見た目**（`@Foo(...)`）と **stdlib / ユーザーによる定義 class** は許可する。

## 決定

| 項目 | 内容 |
|------|------|
| 組み込みメタ | **`@decorator()` のみ**（`()` 必須・引数なし）。識別子 `decorator` は予約 |
| 定義 | `@decorator()` が付いた **class** がデコレータ定義。ctor の型が適用時引数のスキーマ |
| 適用 | class / method 直前の **`@Name(...)`**（`()` 必須）。`Name` は定義 class 名と一致し、import 推移閉包に含むこと |
| 効果 | 定義 class の `describe()` が文字列定数で効果の種別を宣言し、同梱の consumer が解釈する。前後の呼び出しは [0038](0038-compile-time-call-composition.md) の `compose(target: MethodRef)` で指定できる |
| handler 未登録 | handler、`describe()`、`compose` による適用や参照がいずれもないとき **warning** |
| DI | [0040](0040-class-composition.md) の ClassRef による明示的な inject はコンストラクタに依存を追加できる。[0041](0041-optional-dependency-policies.md) の制約はデコレータ定義にも合成できる |

定義 class の ctor はリテラル用の `string` / `double` / `int` / `boolean`（[0018](0018-int-boolean-primitives.md)）と、宣言された class 名を受け取る `ClassRef`（[0028](0028-di-scope-dependencies.md)）、`Class.method` を受け取る `MethodRef`（[0038](0038-compile-time-call-composition.md)）に対応する。通常 class の ctor 制約（クラス型 DI）とは別扱い。

[#145 で採用した Store の設計](https://github.com/naxus-lang/naxus-docs/issues/145)では、struct の宣言をコンパイル時に参照する `StructRef` を追加します。`@State(ProfileModel)` と `@Action(Rename)` がその利用例です。型名を宣言元まで解決し、class や object が指定された場合は拒否します。実行時にモデルを DI で注入する機能は追加しません。

## パイプライン

`load` → `resolve`（定義の収集、クラス合成、オーバーロードの準備、適用検証・handler 実行、依存制約と DI スコープの検査、起動時の DI 閉包の解決）→ `check` → codegen。

成果物は `ResolvedDi.decorator_artifacts` と `ResolvedDi.warnings` に載せる。warning は `naxus compile` が `>?` で表示。

## handler レジストリ

`naxus-syntax` の `sem/decorators/registry.rs` に、名前では決まらない consumer を置く（当面は同梱のみ）。HTTP とトランザクションは定義 class の `describe()` を読む（[0017](0017-http-route-decorators.md)）。`Get` という名前だけではルートにならない。

**将来**: 別 crate から registry に登録する形へ切り出し、サードパーティ拡張の第一歩とする（ランタイム反射は採用しない）。

## 採用しないもの

- `@Injectable` / `@Module` によるランタイム DI（[0001](0001-compile-time-di.md)）
- 任意の `.nx` コードをコンパイル中に実行する VM
- struct / トップレベル関数へのデコレータ（MVP）

## 関連

- 意味解析の所在: [0004](0004-semantics-in-naxus-syntax.md)
- LSP 診断は `naxus-syntax` 追従（構文ハイライトは `naxus-lsp` の TextMate で `@` / `@decorator()`）
