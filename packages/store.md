# Store と都市検索

M26.2.4 以降の Naxus 製開発 SDK で、[マウントする JS アプリケーション](browser.md#browserapplication)から使えます。[都市検索の例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/store)では、外部 HTML、コンポーネント、状態、試験を `features/search/` に置きます。M26.2.5 から検索語と件数を画面に表示します。M26.2.6 からは都市名を[キー付き一覧](../language/templates.md#条件分岐と一覧)にも表示します。

[M31.1.1 の実証版](../adr/compiler/0088-common-ui-ir.md#m3111-m311-と-m2652-の成果を使う実証)では、macOS 開発 SDK の Native 入口でも同じ宣言を使います。対象は1マウントに1つのスコープを持つ都市検索の範囲です。子だけを破棄するとその購読と出力接続を解除し、親と Store は残ります。Web 固有のフォーム連携、ルーティング、任意のサービスは Native での対応範囲に含めません。

## 依存と共有範囲

コンポーネントが使う型を宣言元から直接 import します。`Store<SearchState>` は `SearchState` を対象にする操作の窓口です。App はルートコンポーネントをマウントするだけです。機能内で State を追加しても App の import や登録一覧を編集する必要はありません。

```typescript
import { Store } from '@naxus/store/store';
import { SearchState } from './search-state.nx';
import { SetQuery } from './set-query.nx';
import { SearchScope } from './search-scope.nx';

@Component({
  selector: "app-search",
  scope: SearchScope,
  templateUrl: "./search.html"
})
class SearchComponent {
  constructor(private store: Store<SearchState>) {}

  onInit(): void {
    this.store.select(SearchState.count).subscribe(this, n => this.showCount(n));
  }

  search(value: string): void {
    this.store.dispatch(new SetQuery { value: value });
  }

  clear(): void {
    this.search("");
  }

  showCount(n: int): void {
    console.log(n);
  }
}
```

- コンパイラは型引数から対象の宣言を確定します。送信だけを行うコンポーネントでも Selector の参照は不要です。import だけで State の実体は生成されません。
- `@Scoped(SearchScope)` が付いた State とその導出値は、最も近い [SearchScope の境界](../compiler/dependency-injection.md#ブラウザの画面スコープ)で共有します。子の再生成で値は残り、画面の再生成で初期値に戻ります。
- `@Scoped` のない State はアプリで共有します。画面を閉じて開き直しても値は残ります。アプリ共有のサービスが画面限定の State を保持するとコンパイルエラーになります。
- 購読の所有者は常に購読したコンポーネントです。破棄時はそのインスタンスの購読を解除します。再生成した子には現在値を渡します。

## Action と State

`set-query.nx` に `struct SetQuery { value: string; }`、`search-model.nx` に `struct SearchModel { query: string = ""; }` を宣言します。モデルに初期値を書き、`new SearchModel {}` で作れるようにします。

```typescript
import { State } from '@naxus/store/state';
import { Action } from '@naxus/store/action';
import { Selector } from '@naxus/store/selector';
import { Scoped } from '@naxus/di/scoped';
import { SearchScope } from './search-scope.nx';
import { SetQuery } from './set-query.nx';
import { SearchModel } from './search-model.nx';

@State(SearchModel)
@Scoped(SearchScope)
class SearchState {
  @Action(SetQuery)
  setQuery(ctx: StateContext<SearchModel>, action: SetQuery): void {
    ctx.setState(patch({ query: action.value }));
  }

  @Selector()
  keyword(model: SearchModel): string {
    return model.query;
  }
}
```

[検索例の State](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/store/features/search/search-state.nx)は、さらに `City` を直接 import し、`results(model: SearchModel): List<City>` と `count(model: SearchModel): int` を宣言しています。都市名に検索語を含むものを元の順に返し、`count` は `this.results().length()` で導出します。同じ State の Selector を呼ぶときは、現在のモデルが自動的に渡されます。

- `@State` と `@Action` は `StructRef` で直接 import した構造体を指定します。モデルは入れ子の構造体、`List<string>` や `List<Profile>` も保持できます。初期値のない必須項目はコンパイル時に診断します。
- `@Action(T)` はモデルに対応する `StateContext` と構造体 T を受け取り、同期的に処理して `void` を返します。一回の dispatch は一つの State を対象にします。同じ Action 型を別の State でも扱えます。
- `@Selector()` はモデルを引数に取り、スカラー、一覧、構造体を返します。状態への書き込み、外部サービス呼び出しや循環参照はできません。
- State の直接注入、対象不明の Store、未対応または重複した Action、ペイロードの型不一致、別の State の Selector、戻り値や購読引数の型不一致は診断されます。

## 部分更新

Action 内で `ctx.setState(patch(...))` を使うと、指定した項目だけが変わります。たとえばモデルが `current: Profile` と `rows: List<Profile>` を持つ場合は、次のように名前を更新できます。

```typescript
ctx.setState(patch({ current: patch({ name: action.value }) }));
ctx.setState(patch({
  rows: updateItem(row => row.id == 7, patch({ name: ctx.getState().current.name }))
}));
```

二つ目の更新は一つ目の結果を読み取れます。`ctx.getState()` の戻り値は独立しており、その値への代入や一覧の変更は Store に反映されません。`ctx` は Action 内だけで使います。通知は Action が成功した時点でまとめます。途中で失敗すると更新をすべて取り消します。

モデルに `address?: Address;` がある場合、初期値を省略すると `null` です。住所を作るときは `new Address` で必要な項目を渡します。すでに住所があるときは、次のように市だけを変更して他の項目を維持できます。

```typescript
if (ctx.getState().address != null) {
  ctx.setState(patch({ address: patch({ city: action.city }) }));
} else {
  ctx.setState(patch({ address: new Address { city: action.city, code: action.code } }));
}
```

`ctx.setState(patch({ address: null }))` で住所を消せます。子への `patch` で住所を自動生成することはありません。子を読み書きする前に、Action では `ctx.getState().address`、Selector では `model.address` を `null` と比較します。住所を置き換えた後は再度確認します。

| 一覧の更新 | 動作 |
|---|---|
| `append(["a", "b"])` | 末尾に順に追加します。 |
| `insertItem("a", 1)` | 位置 1 に挿入します。位置を省略すると先頭に挿入します。 |
| `updateItem(0, "a")` | 先頭の値を置き換えます。位置の代わりに条件を渡せます。 |
| `removeItem(row => row.id == 7)` | 条件に合う先頭の 1 件を削除します。位置も指定できます。 |

条件による更新・削除は最初の 1 件に限ります。一致なしや範囲外の操作は値を変えず、通知も発生しません。挿入は一覧の長さと同じ位置にも行えます。

## 導出と通知

`store.snapshot(SearchState.keyword)` は現在値を一度取得します。`store.select(SearchState.keyword).subscribe(this, q => this.showQuery(q))` は登録時に現在値を同期的に一度渡し、その後は値の変化だけを通知します。構造体とその中の一覧も取得先ごとに複製し、購読側で変更してもキャッシュや他の購読に影響しません。

1. 初回生成時に依存順で Selector を評価します。Action は作業用の状態に適用し、各フィールドの値を変更前と比較します。
2. 入力が変わった Selector だけを依存順で一度ずつ評価します。前回と同値ならキャッシュを維持します。配列と構造体は長さ、順序、各フィールドの値で比較します。同内容の別インスタンスも同値です。都市一覧の比較は最悪で件数に比例します。
3. 全結果を一括で確定してから、変わった値の購読を登録順で通知します。最初の通知中に他の Selector を取得しても、同じ時点の値になります。
4. 配信中に解除された購読は飛ばします。追加された購読は現在値を一度だけ受け取ります。初回通知を含め、同一 Store への再入 dispatch はエラーです。
5. Action・Selector の失敗時には確定前の変更を破棄します。通知先が失敗した場合は確定済みの値を維持し、その配信を中止して例外を伝えます。次の dispatch は可能です。

## 検索、表示設定、コード例の共有範囲

[統合例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/site)は、ホームに 6 件の記事と 3 つのコード例を表示します。機能ごとに外部 HTML、コンポーネント、State、Action、試験をまとめます。App は外枠をマウントし、ルート表はホームと紹介ページを画面に結び付けます。

| 操作 | 確定値と寿命 | 購読先 |
|---|---|---|
| `FilterDocs` | `@Scoped(SearchScope)` の `SearchState` が検索語を保持します。検索画面を作り直すと空文字に戻ります。 | 検索画面が `keyword` の初回通知と変更通知で検索します。 |
| `SetLight` | `AppearanceState` がライト表示の真偽値をアプリで共有します。初期値は偽です。 | 外枠が `theme` で属性を変更し、ボタンが `isLight` で文言を更新します。 |
| `SelectExample` | `ExamplesState` が選択 ID をアプリで共有します。初期値は 1 です。 | コード例の画面が `current` から表示行を作ります。1〜3 以外は現在の選択を維持します。 |

検索入力は `[value]="query" (valueChange)="filter($event)"` で確定値を受け取ります。変換途中の入力は DOM に残ります。画面は初期化時に索引を 1 回作り、購読先からコンストラクター注入した `DocumentSearch.find` を呼びます。検索処理は状態を持たないアプリ共有サービスです。画面限定の索引や Store、DOM 参照を保持しません。検索結果と件数は同じ呼び出しの結果から求めます。

「Store 一覧」ではタイトルが優先され、ID 2、1 の順になります。「一覧 Store」では同順位のため 1、2 に戻ります。配色とコード例の変更では検索を呼びません。クリアは検索だけに作用し、該当なしでも他の機能を操作できます。

「紹介」に移動すると、検索とコード例の購読は破棄されます。[戻る・進む](router.md#画面の寿命)でホームが再生成されると全記事を表示し、コード例は共有 State の現在値を受け取ります。検索語や選択を URL とストレージに保存しないため、ページ全体の再読み込みではダーク表示、基本構文、全件表示に戻ります。

## 検証例

固定データは 1 東京、2 京都、3 大阪です。各 Selector に購読が一つある場合の通知回数を示します。

| 操作 | 結果 ID | 件数 | 検索語通知 | 一覧通知 | 件数通知 |
|---|---|---:|---:|---:|---:|
| 初回購読 | 1、2、3 | 3 | 1 | 1 | 1 |
| 京 | 1、2 | 2 | 1 | 1 | 1 |
| 京 | 1、2 | 2 | 0 | 0 | 0 |
| 東京 | 1 | 1 | 1 | 1 | 1 |
| 大阪 | 3 | 1 | 1 | 1 | 0 |
| 札幌 | なし | 0 | 1 | 1 | 1 |
| 名古屋 | なし | 0 | 1 | 0 | 0 |
| クリア | 1、2、3 | 3 | 1 | 1 | 1 |

7 回の dispatch に対し、状態の実変更は 6 回です。初回を含む評価は検索語・一覧・件数の順に 7・7・6 回、通知は 7・6・5 回です。件数の通知回数と DOM への書き込み回数は別々に扱います。「東京 → 大阪」では一覧が変化するので件数を再評価し、値が 1 のままなので件数を通知しません。親が検索語を受け取って表示を更新するときも、[件数テキストには書き込みません](../compiler/template-ir.md#固定-dom-の更新処理)。一覧の親要素を保ち、ID 1 の行を破棄して ID 3 の行を生成します。
