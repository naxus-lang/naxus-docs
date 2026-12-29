# コンパイル時 DI

コンストラクタから依存関係を求め、スコープの制約と生成順を検査します。`mise run structure -- di` で解析と生成の担当を確認します。スコープの変更時は親から子への依存、子から親の参照、破棄順を検証します。

[ADR 0001](../adr/compiler/0001-compile-time-di.md) · [ADR 0028](../adr/compiler/0028-di-scope-dependencies.md) · [ADR 0029](../adr/compiler/0029-lexical-child-di-boundaries.md) · [ADR 0071](../adr/compiler/0071-di-constant-folding.md)

## 基底クラスと派生クラス

DI は継承元もたどって各クラスのコンストラクター引数を集めます。たとえば基底の `RowBase` が `ActionBar` を、派生の `Row` が `Store<PulseState>` を受け取るとき、`Row` のコンストラクターに `ActionBar` を再度書く必要はありません。

基底サービスに `@Scoped(BoardScope)` があれば、派生サービスも同じスコープに属します。派生で別のスコープは指定できません。派生を注入する画面までのすべての経路で `BoardScope` が必要です。基底と派生をそれぞれ注入すると、各宣言に対応する実体が作られます。

派生を画面として登録するには、その画面の `@Component`、セレクター、HTML を宣言します。`onInit` と `onDestroy` の上書きには `override` が必要です。基底の処理も使うときは、派生のメソッド内で `super.onInit()` や `super.onDestroy()` を呼びます。呼び出しの有無にかかわらず、画面の破棄でその実体の購読は解除されます。

## 通常の引数と所有

DI が生成した class を同期メソッドに渡すと、呼び先はその実体を操作します。引数の型には具体的な class、継承元、明示的に実装した interface を指定できます。呼び出し中に別の同期メソッドへ渡せます。保存、返却、破棄、非同期処理や購読への持ち出しは禁止です。

Native と Web では宣言されたメソッドと実引数の型から実行する処理を決めます。購読を所有する実体の指定には `subscribe(this, ...)` を使います。画面ごとの通知停止にはホストの寿命が必要なため、購読には専用の検査があります。

コンストラクターに注入できるのは class です。サービス自身が使う object は [フィールドで生成](../language/ownership.md#サービスが所有する-object)します。別名や List、コールバックを経由しても object から class や interface は参照できません。

## ブラウザの画面スコープ

JS の開発 SDK では、[コンポーネント](../language/templates.md#コンポーネントの生成と破棄)の生成時にスコープを開き、破棄時に閉じます。同期処理を囲む `withScope` の規則は変わりません。

1. `search-scope.nx` に `class SearchScope {}` を宣言します。
2. サービスは `Scoped` を `@naxus/di/scoped` から、`SearchScope` を宣言元から import して `@Scoped(SearchScope)` を付けます。
3. 画面側で同じ型を直接 import し、`@Component({ scope: SearchScope, templateUrl: "./search.html" })` と指定します。親と子は利用するサービスを直接 import してコンストラクターに書きます。登録用の配列は不要です。

同一の画面配下では、子だけが使うサービスも含めて同じスコープの実体を共有します。同じスコープを別の画面で開くと独立した実体になります。子で同じスコープを再度開くと、その内側では新しい実体を使います。継承元を含めてスコープ指定がないサービスはアプリ共有です。子自身のフィールドと購読は画面内でも子ごとに独立します。

コンポーネントから名前付きサービスを使う場合は、すべての親子経路で対応する境界が必要です。サービスがコンストラクターで保持できるのはアプリ共有または自分と同じスコープのサービスです。コンポーネント間は入力と通知で接続します。マウントするアプリの `App` からコンポーネントの実体を直接保持することはできません。循環 import は循環を閉じる import の位置で報告します。

[Store の型付き注入](../packages/store.md#依存と共有範囲)にも同じ寿命の規則を適用します。`Store<SearchState>` の型引数から直接 import した `@State(SearchModel)` 宣言を特定し、宣言側の Scope で共有します。型を指定するため、Action の送信だけを行う場合にも宛先が決まります。
