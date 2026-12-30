# ブラウザのルーティング

開発 SDK の Web アプリでは、[画面の登録と分割](#画面の登録と分割)で示す `pages` と `children` を使います。先に記載する単層のルート型と手動起動の例は移行前の比較用です。


M26.2.8 の Naxus 製開発 SDK で `target = "js"` のアプリに使えます。[動作例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/browser-routing)で `naxus dev` を実行し、表示された URL に `articles/45?from=home` を加えて開くと記事番号と参照元が表示されます。

## ルートと画面

各機能に URL を表す空のクラスを置きます。パスに変数がある場合は、同じ名前のフィールドを持つ構造体を直接 import します。次の例はファイルごとの抜粋です。

```typescript
// features/article/article-params.nx
struct ArticleParams { id: int; }
```

```typescript
// features/article/article-route.nx
import { Route } from '@naxus/router/route';
import { ArticleParams } from './article-params.nx';

@Route({ path: "/articles/:id", params: ArticleParams })
class ArticleRoute {}
```

固定パスは `@Route({ path: "/" })` のように書き、params を省略します。ルート型は表示先のコンポーネントを参照しません。画面が相互に移動するときも、遷移元は行き先のルート型を直接 import します。

[ルート表](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/browser-routing/app/app-routes.nx)では各ルート型と画面を直接 import します。次の例ではアプリ内の import を省略しています。

```typescript
import { Routes } from '@naxus/router/routes';

@Routes({
  HomeRoute: HomeComponent,
  ProfileRoute: ProfileComponent,
  ArticleRoute: ArticleComponent,
  notFound: NotFoundComponent
})
class AppRoutes {}
```

`/` と `notFound` を一つずつ指定します。必須 Input のあるコンポーネントは表示先にできません。外枠には直接 import したルート表を指定します。App が行う操作は従来どおり `this.ui.mount<AppComponent>("app")` です。

```typescript
import { AppRoutes } from './app-routes.nx';
import { HomeRoute } from '../features/home/home-route.nx';
import { ProfileRoute } from '../features/profile/profile-route.nx';

@Component({ templateUrl: "./app.html", routes: AppRoutes })
class AppComponent {}
```

```html
<nav>
  <a [routerLink]="HomeRoute">ホーム</a>
  <a [routerLink]="ProfileRoute">プロフィール</a>
</nav>
<main><router-outlet></router-outlet></main>
```

外枠の外部 HTML に空の `router-outlet` を一つ置きます。固定要素の中に置けます。`@if` や `@for` の内側、通常の子タグとして使うコンポーネントには置けません。リンクは遷移先の実際の href を持ちます。パラメーターが必要なリンクには、例えば `<a [routerLink]="ArticleRoute" [routerParams]="article">記事</a>` のように構造体型の式を指定します。`article` は `List<ArticleParams>` の行などで使用できます。

## 子画面の切り替え

開発 SDK の `target = "js"` では、`@WebApplication` に外枠と表を登録し、同じ外枠を `mount` で配置します。次の例ではファイルごとの import を省いています。登録例は[試験用アプリ](https://github.com/naxus-lang/naxus/tree/main/compiler/scripts/bootstrap/fixtures/nested-routing)にもあります。

```typescript
// main.nx
@WebApplication({ root: Shell, routes: AppRoutes })
class App {
  constructor(private ui: BrowserApplication) {}
  run() {
    this.ui.mount<Shell>("app");
    return 0.0;
  }
}

// app-routes.nx
@Routes({ pages: [
  { path: "/settings", component: SettingsLayout, children: [
      { path: "", component: Profile },
      { path: "security", component: Security }
  ] }
] })
class AppRoutes {}
```

`Shell` と `SettingsLayout` の HTML にそれぞれ固定の表示位置を一つ用意します。例えば `SettingsLayout` には次のように書きます。

```html
<nav>
  <a [routerLink]="/settings">プロフィール</a>
  <a [routerLink]="/settings/security">セキュリティ</a>
</nav>
<router-outlet></router-outlet>
```

- `children` には配列か直接 import した別の `@Routes` クラスを渡します。子は相対パスです。空のパスで同じ URL の既定画面を指定できます。`component` を省いた親は URL を組み立てるための区切りで、表示位置も DI の境界も増やしません。
- リンクと `this.router.navigate("/settings/security")`、`this.router.replace("/settings")` は合成したパスで検査します。引数は既存の `params` と同じ構造体を使います。プログラムからは `new Id { id: 5 }` のように型を明記します。
- `/settings` と `/settings/security` の間では設定メニュー、入力、親のスコープと購読が残ります。同じコンポーネントを異なる兄弟に登録した場合も、兄弟を移ると実体は交代します。同じ親でパスの引数が変わるとその親から作り直します。
- 初期描画は Client が既定です。Server を指定すると子に継承し、明示した子で上書きできます。`check --ssr-source` の出力に `renderPage2` のようなメソッドができます。番号はクライアント専用画面を含む末端の宣言順で 0 から始まります。初期値は末端、親の順に各テンプレートの初出順で渡します。生成物を更新するときは同じ入力でブラウザ用 JS も作り直します。
- 名前付きの表示位置には未対応です。画面を登録する Web アプリでは [遅延読み込み](#遅延読み込みと初期描画)を指定できます。開発 SDK の `check` と `build` は [描画設定の継承](#描画設定の継承)と `revalidate` の指定を検査し、`build` は各ルートの描画方式と再生成間隔を SDK 内部の経路表に記録します。SSG の HTML 生成や ISR のキャッシュ更新は未実装です。入口 HTML の自動配置と Native の配信を組み合わせる移行は [#55](https://github.com/naxus-lang/naxus-docs/issues/55) で扱います。

### Guard で遷移を判定する

`pages` では、直接 import したクラスを判定の種類ごとに配列で指定します。例えばプロフィールとセキュリティの両方で、同じ `DraftGuard` に未保存の入力があるかを確認させます。親の `SettingsLayout` は `scope: BoardScope` を持ち、両画面と Guard が同じホストの `Draft` を注入して使います。

```typescript
// settings-routes.nx の抜粋
@Routes({ pages: [
  { path: "", component: Profile, canDeactivate: [DraftGuard] },
  { path: "security", component: Security,
    canActivate: [SettingsGuard], canDeactivate: [DraftGuard] }
] })
class SettingsRoutes {}
```

```typescript
// draft-guard.nx
import { Scoped } from '@naxus/di/scoped';
import { RouteSnapshot } from '@naxus/router/route-snapshot';
import { BoardScope } from './board-scope.nx';
import { Draft } from './draft.nx';

@Scoped(BoardScope)
class DraftGuard {
  constructor(private draft: Draft) {}

  canDeactivate(route: RouteSnapshot): boolean {
    return this.draft.isSaved();
  }
}
```

各メソッドは共通の `RouteSnapshot` を一つ受け取り、同期的に `boolean` を返します。画面の継承や型引数は不要です。`path` は親を含む登録パターン、`url` はクエリとフラグメントを含む相対 URL です。どちらも文字列です。例えば `/teams/5?tab=members#top` に入るとき、`path` は `/teams/:id`、`url` は `/teams/5?tab=members#top` です。

| メソッド | 渡す情報 | `false` のとき |
|---|---|---|
| `canMatch(route: RouteSnapshot)` | 判定中の候補と移動先 URL | [次の候補](#同一パスの候補と-canmatch)を探す |
| `canDeactivate(route: RouteSnapshot)` | 離れる画面のパターンと現在の URL | 離脱を取り消す |
| `canActivateChild(route: RouteSnapshot)` | 親の下で新たに入る子と移動先 URL | 子への入場を取り消す |
| `canActivate(route: RouteSnapshot)` | 新たに入る画面と移動先 URL | 入場を取り消す |

ブラウザは候補を選び、離れる画面を子から親へ、入る画面を親から子へ調べます。各配列は登録順に判定し、最初の `false` で止めます。入場前と候補選択にはアプリ全体で共有するサービスを使います。離脱時は画面と親がまだ存在するので、そのスコープのサービスも使えます。離脱先やコンポーネントの実体は渡しません。

表示先が複数あれば、離脱は表示先ごとに判定します。一つでも拒否すれば全表示先の入力と画面が残り、戻る・進むの操作でも確定済みの URL に戻ります。初回の入場を拒否した場合はその画面の HTML を引き継ぎません。Guard はブラウザ側で動くため、サーバー側でも公開できる内容だけを初期 HTML に含めます。[試験例](https://github.com/naxus-lang/naxus/tree/main/compiler/scripts/bootstrap/fixtures/route-guards)に画面とサービスの実装があります。

## 初回描画と Platform（M26.2.9 試作）

初回の HTML を Native で用意する画面は、機能側の `@Route` に `render` を指定します。省略時は `RenderMode.Client` です。`@Routes`、コンポーネント、App の `mount` はそのまま使います。

```typescript
import { Route } from '@naxus/router/route';
import { RenderMode } from '@naxus/router/render-mode';
import { ArticleParams } from './article-params.nx';

@Route({ path: "/articles/:id", params: ArticleParams, render: RenderMode.Server })
class ArticleRoute {}
```

この試作では JS アプリで `naxus check --ssr-source` を実行すると、検査済みの外部 HTML から生成した Naxus のソースが標準出力に出ます。Native アプリにその出力を `server-views.nx` として置き、`ServerViews` を注入します。例えばテンプレートが順に `id: int` と `source: string` を表示する場合、`this.views.renderArticleRoute(id, source)` の結果をマウント先の内側に入れます。引数はテンプレートの初出順です。初期値も HTML に含まれるため、ブラウザに公開できる値だけを渡します。`naxus dev` による自動配信は試作の対象外です。

実行先によって処理を変える場合だけ、次の判定を使います。

```typescript
import { Platform } from '@naxus/platform/platform';

class Example {
  report(): void {
    if (Platform.isServer()) { console.log("server"); }
    if (Platform.isBrowser()) { console.log("browser"); }
  }
}
```

コンパイラは JS では `isBrowser()` を、Native では App からコンストラクター注入をたどって公式の `ServerRenderer` に到達する場合に `isServer()` を真にします。生成した `ServerViews` を経由する場合も対象です。それ以外の Native では両方とも偽です。両方の分岐を検査したうえで、直接の条件式で不要になる分岐を出力から除きます。出力先に対応しない import を分岐で隠すことはできません。

初回接続でもブラウザ内の遷移でも `isBrowser()` は真です。データを再取得するかは初期データの有無を別に確認して決めます。Native でコンポーネントの `onInit` を実行したり、通信結果を自動で共有したりする機能はありません。

### 本文、検索、コメントの接続

試作の例では、記事画面の外部 HTML に次のように書きます。コメント欄は既存の子コンポーネントです。

```html
<label>検索 <input [(value)]="query"></label>
<p>検索語 {{ query }}</p>
<article>東京から大阪までの旅を紹介します。</article>
<app-comments></app-comments>
```

本文は静的に表示し、検索欄は記事画面の生成時に接続します。初回 HTML に含まれる画面の子は、表示領域に入るか、先に操作されたときに接続します。`IntersectionObserver` が使えない場合は一括接続します。接続時期の指定や State の登録を App に書く必要はありません。

コメント欄は `[formGroup]` と `(submit)="save($event)"` を使います。Store を使う場合は `[storeForm]="CommentState.draft"` を加えます。保存メソッドは共通です。待機中は購読を開始せず、接続時に最新の下書きを受け取ります。先に入力した値が HTML の初期値と異なる場合、その欄の編集を優先します。

JS 読み込み前に行われたクリックや送信は記録しません。試作のフォームは読み込み前に外部へ送信されないようにします。JS 読み込み後の接続待ちでは、イベントが対象に届く前に接続して元の操作を処理します。読み込み前からフォーカス中の編集済みコメント欄は、変換途中の可能性があるので確定入力などを待ちます。この間に操作を伴わず `requestSubmit()` だけを呼んでも保存しません。

ここで説明した再開の対象は固定構造、単純な `int`・`string` の表示、テキスト入力、固定リンク、フォームの一部です。同型の子の反復、子へのバインディング、`@if`・`@for` などを含む[動的な初期 HTML](#動的な初期-html-の照合)は、JS の読み込み時に通常の描画で作り直します。構造不一致は子、画面、外枠のうち照合に失敗した範囲を作り直します。ルートや生成形式が一致しない場合は通常のマウントに戻ります。[接続と復旧の検証](../compiler/template-ir.md#初回-html-の再利用)も参照してください。

## プログラムからの操作

`Router` を `@naxus/router/router` から import してコンポーネントに注入します。次の例では `ArticleRoute`、`ArticleParams`、`HomeRoute` も直接 import します。

```typescript
constructor(private router: Router) {}

open(): void {
  this.router.navigate<ArticleRoute>(new ArticleParams { id: 123 });
}

home(): void {
  this.router.replace<HomeRoute>();
}
```

表示先では `ActivatedRoute` を `@naxus/router/activated-route` から、ルート型と構造体を各宣言元から直接 import します。

```typescript
id: int = 0;
source: string = "";

constructor(private route: ActivatedRoute<ArticleRoute>) {}

onInit(): void {
  this.id = this.route.params.id;
  this.source = this.route.query("from");
}
```

`ActivatedRoute<T>` は T だけから生成する画面に注入できます。複数のルートや通常の子タグからも生成されるコンポーネントでは使用できません。`query(name)` は呼び出した時点の先頭の値を文字列で、存在しなければ空文字を返します。クエリだけの変更で onInit は再実行されません。

## URL と履歴

- オリジン直下の絶対パスを使います。固定部分は ASCII 英数字、ハイフン、アンダースコアで、大文字・小文字を区別します。定義では `/` 以外の末尾スラッシュを省略します。アクセス時は末尾のスラッシュ一つを同じ画面として扱います。`/index.html` は `/` を表示します。
- `:name` は一つの区間です。名前と構造体のフィールドは一対一で、開発版では型は `int`、`i32`、`i64` または `string` です。整数は任意のマイナス記号と1～19桁の十進数字を受け付けます。`int` と `i32` は符号付き32ビット、`i64` は符号付き64ビットの範囲で検査します。string は UTF-8 でパーセント符号化します。空、区切り文字、制御文字、単独の `.` と `..` は使えません。文字列内のピリオドはリンク生成時に `%2E` にします。
- 同じ形の定義を重複させるとコンパイルエラーです。複数候補が一致するときは左から最初に異なる区間で固定部分を優先します。より優先される別ルートと同じ URL になるパラメーターでのリンク生成は失敗します。
- 初回は現在の URL で表示します。通常リンクと navigate は履歴を一つ追加し、replace は現在の項目を置き換えます。完全に同じ URL への遷移は何もしません。戻る・進むは `popstate` で表示を合わせ、履歴を追加しません。履歴には画面インスタンスや Store を保存しません。
- 照合対象はパスです。型変換できない値や未登録パスでは URL を維持して notFound を表示します。クエリとフラグメントだけの変更では画面を維持します。型付きリンクの生成先には以前のクエリやフラグメントを付けません。
- 通常の同一オリジンのクリックとキーボードによるリンク起動を処理します。変更キー、中クリック、別タブ、download、既に既定動作を抑止したイベントはブラウザ側の動作を保ちます。通常の固定 href と routerLink は併記できません。
- 通常の画面切り替えでは表示先にフォーカスを移し、先頭へスクロールします。初回と履歴移動では強制しません。遷移処理中のフックから別の遷移を開始するとエラーになります。

## 画面の寿命

外枠を維持し、選んだ経路とパスが一致する親の下で、変わった部分だけを破棄して生成します。画面の子、キー付き行、購読、イベント、更新予約も解放します。複数ホストは同じ URL を参照し、画面の実体は独立します。最後の外枠の unmount で履歴監視を解除します。

[スコープ指定のない State](store.md) はアプリで共有し、[画面スコープ](../compiler/dependency-injection.md#ブラウザの画面スコープ)は所有する画面の交代時に再生成します。[フォーム](forms.md)の保存は Store の有無で同じ `(submit)="save($event)"` を使えます。離脱時に保存や dispatch を追加しません。再接続時に残るのは存続する State の確定値です。dirty、touched、IME 変換中の文字列は引き継ぎません。ページ全体の再読み込みではアプリのメモリ上の状態も初期化されます。

[開発サーバー](../tooling/cli.md#ブラウザ開発サーバー)では `index.html` のスクリプトを `src="/out/debug/main.mjs"` と指定します。`/out` と `/__naxus` は配信用に予約されています。別の HTTP サーバーに配置する場合も、深い URL への画面要求に入口の HTML を返す設定が必要です。

## M32 のルート設計

以下は [M32.1.1](../ROADMAP.md#m321-アプリとモジュール) で決定した設計です。開発 SDK では画面登録からブラウザ向けの JS を生成します。ルート専用の描画処理は必要になった時点で読み込みます。`RenderMode.Server` の初期 HTML は[型付きメソッド](#動的な初期-html-の照合)で生成できます。登録した Web サーバーによる自動配信と動的な画面の再開は後続の作業です。例ではファイルごとの import を省略しています。

### 画面の登録と分割

`main.nx` の `@WebApplication` で `root` と `routes` を一度だけ登録します。[入口 HTML の描画先](browser.md#m32-の-web-画面の配置)は `root` の型に指定した `selector` で決まります。単画面なら `root` だけでも使えます。既存の静的ファイルを配信するだけなら、どちらも不要です。

```typescript
// main.nx
@WebApplication({ root: AppComponent, routes: AppRoutes })
class App {
    constructor(private web: WebServer) {}
    run() { return this.web.listen(8080); }
}

// app-routes.nx
@Routes({
    pages: [
        { path: "/", component: HomeComponent, render: RenderMode.Static },
        {
            path: "/articles",
            render: RenderMode.Server,
            revalidate: 60,
            children: ArticleRoutes
        },
        { path: "", children: AccountRoutes }
    ]
})
class AppRoutes {}

// article-routes.nx
@Routes({
    pages: [
        { path: "", component: ArticleListComponent, lazy: false },
        { path: "latest", component: LatestComponent, render: RenderMode.Server },
        { path: "ranking", component: RankingComponent, render: RenderMode.Server, revalidate: 300 },
        { path: "drafts", component: DraftsComponent, render: RenderMode.Client, lazy: true },
        { path: ":slug", component: ArticleComponent, params: SlugParams }
    ]
})
class ArticleRoutes {}

// account-routes.nx
@Routes({
    pages: [
        { path: "login", component: LoginComponent },
        {
            path: "settings",
            component: SettingsLayout,
            canActivateChild: [SettingsGuard],
            children: [
                { path: "", component: ProfileComponent },
                { path: "security", component: SecurityComponent }
            ]
        }
    ]
})
class AccountRoutes {}
```

- `pages` にパスと画面を直接記述します。画面ごとのキーや `@Route` クラス、未一致・権限エラー専用の画面登録は不要です。
- `children` には配列または別ファイルのルート表を指定します。分割用の `groups` は設けません。子は親からの相対パスです。`path: ""` は URL の区間を増やしません。例のログインは `/login`、記事一覧は `/articles` です。
- `AppComponent` と子を表示する `SettingsLayout` はそれぞれ固定位置に空の `<router-outlet></router-outlet>` を一つ置きます。`component` のない親は外枠を作りません。`/settings` から `/settings/security` へ移るときは設定メニューを残して本文だけを切り替えます。名前付きの表示先は保留です。
- リンクとプログラムからの遷移は合成後のパターンで検査します。例えば `SlugParams` が `slug: string` を持つ場合、`this.router.navigate("/articles/:slug", { slug: "intro" })` は `/articles/intro` に移動します。機能ごとにファイルを分けても呼び出しは同じです。
- Guard はルートに登録します。`canMatch` は候補の選択、`canActivate` は入場、`canActivateChild` は子への入場、`canDeactivate` は離脱を判定します。`canMatch` が false なら次の候補を探します。遷移を取り消した場合は表示中の画面と確定済みの URL を維持します。

### 画面でパラメーターを受け取る

引数の有無にかかわらず、画面のコンストラクターでは `private route: ActivatedRoute` と指定します。`ActivatedRoute` は `@naxus/router/activated-route` から、パス引数の構造体は宣言元から直接 import します。引数の型は登録したページの `params` で決まります。

```typescript
// ArticleComponent（上記の /articles/:slug）
constructor(private route: ActivatedRoute) {}
onInit(): void {
    this.slug = this.route.params.slug;
    this.tag = this.route.query("tag");
}

// HomeComponent（/）
constructor(private route: ActivatedRoute) {}
onInit(): void {
    this.tag = this.route.query("tag");
}
```

引数のないページでの `params`、構造体にないフィールド、型引数付きの `ActivatedRoute` はコンパイルエラーです。複数のページや通常の子タグからも生成する画面には注入できません。`query(name)` は先頭の値を文字列で返し、指定がなければ空文字を返します。

### 同一パスの候補と canMatch

同じ URL で利用者ごとに画面を切り替える例です。描画方式の指定がないため、この例は CSR です。本人の情報による判定を共有の初期 HTML の選択には使いません。

```typescript
@Routes({
    pages: [
        { path: "/dashboard", component: AdminDashboard, canMatch: [AdminGuard] },
        { path: "/dashboard", component: BusinessDashboard, canMatch: [BusinessGuard] },
        { path: "/dashboard", component: PersonalDashboard }
    ]
})
class DashboardRoutes {}
```

固定区間を引数より優先します。例えば `/articles/latest` は `/articles/:slug` より先に照合します。同じパターンの候補は `pages` の定義順に調べ、最初に条件を満たした画面を使います。選択後に `canActivate` が拒否した場合は次の候補に切り替えません。

| `AdminGuard` | `BusinessGuard` | 選択する画面 |
|---|---|---|
| true | 判定しない | `AdminDashboard` |
| false | true | `BusinessDashboard` |
| false | false | `PersonalDashboard` |

- 同じパターンの候補は同じ `pages` にまとめます。親のパスと引数を含め、パラメーター名と `params`・`query` の型をそろえます。リンク先の型を検査するために Guard を実行する必要はありません。
- `canMatch` のない候補は末尾に最大一つです。全候補に `canMatch` を付けても構いません。すべてが拒否し、ほかに一致する経路もなければ通常の未一致です。
- 別の表にまたがる同一パス、変数名だけが異なる同形のパス、引数やクエリの型の不一致、無条件の候補より後の同一パスはコンパイルエラーです。競合する両方の宣言位置を示します。[公開ファイルとの競合](browser.md#m32-の静的ファイル配信)は `canMatch` では解消できません。

### M32 の言語別 URL

多言語化を有効にした Web アプリでは、言語の接頭辞をルーターが扱います。例えば次の画面を一度だけ登録します。

```typescript
@Routes({
    pages: [{ path: "/articles", component: ArticlesComponent }]
})
class AppRoutes {}
```

| 要求 URL | 処理 |
|---|---|
| `/ja/articles`、`/en/articles` | URL で指定した言語を優先して同じ画面を表示する |
| `/articles` | 表示言語を自動判定する |
| `/logo.svg`、`/favicon.ico` | [公開ファイル](browser.md#m32-の静的ファイル配信)を全言語で共用する |
| `/api/articles` | 画面の言語を URL に加えず API に送る |

言語ごとに画像を変える場合は、通常の公開ファイルとして別のパスに置きます。`i18n/ja.json` や `i18n/en.json` は翻訳辞書の配置例です。辞書はビルド入力として扱い、ディレクトリ全体を公開しません。

コンパイラと標準ライブラリは CSR・SSR・SSG・ISR で同じ版の辞書を使い、初期 HTML、Hydration、画面遷移後の言語を一致させます。SSR・ISR のキャッシュは言語別に分けます。多言語化の記法、辞書の指定・分割・取得方法は [M32.6.5](../issues/active/web/0015-realworld-localization.md) で決めます。

### 遅延読み込みと初期描画

`lazy`、`render`、`revalidate` は親または子のルートに置きます。`@WebApplication`、`@Routes` の直下や個々のコンポーネントには指定しません。コンパイラが `component` と `children` の参照から読み込みに必要なコードを生成するため、利用者が `loadComponent` や `loadChildren` を別途定義する必要はありません。

| ルートの指定 | ブラウザ用 JS を読み込む時期 |
|---|---|
| 省略または `lazy: true`（既定） | そのルートが必要になったとき。深い URL を直接開いた場合は初回に必要な親と子を読み込みます。 |
| `lazy: false` | 親と一緒に読み込みます。最上位の場合はアプリの初回読み込みに含めます。 |

開発 SDK の画面登録では、値には真偽値リテラルを使います。経路と引数だけでリンクを作成できるため、一覧にリンクを並べても遷移先の描画用 JS を読み込みません。Guard が遷移を許可すると、選んだ経路に必要な分を読み込んでから URL と表示を切り替えます。読み込み中に別の画面へ移った場合は、先の応答で表示を巻き戻しません。同じコンポーネントを複数の経路に登録した場合や、外枠が複数ある場合も、描画用 JS の取得は共有します。

例の `ArticleListComponent` は `lazy: false` なので、親ルート `/articles` と一緒に読み込みます。親は既定の `true` なので、ホームを開いただけでは一覧を読み込みません。逆に親を `false` にしても、子の指定を省略した場合は `true` です。ファイルの分割数は固定しません。操作のない静的ページに JS は不要です。

#### 描画設定の継承

**`render` と `revalidate` は一組です。** 両方を省略した子は親の描画設定をそのまま継承します。祖先にも指定がなければ `RenderMode.Client`（CSR）です。子が `render` を明示すると、親と同じ値でも描画設定全体を置き換えます。ファイルを分けても規則は同じです。初期 HTML の描画方式は外枠を含む一つの URL に対して決まります。

| [登録例](#画面の登録と分割)の URL | 初期描画 | 適用した指定 |
|---|---|---|
| `/` | SSG | `RenderMode.Static` でビルド時に生成 |
| `/articles`、`/articles/intro` | ISR | 親の `RenderMode.Server` と `revalidate: 60` を継承 |
| `/articles/latest` | 要求ごとの SSR | 子で `RenderMode.Server` だけを指定。親の 60 秒は引き継がない |
| `/articles/ranking` | ISR | 子で `RenderMode.Server` と `revalidate: 300` を指定 |
| `/articles/drafts` | CSR | 子の `RenderMode.Client` を優先 |
| `/login`、`/settings`、`/settings/security` | CSR | 親にも子にも指定なし |

親の間隔を 60 秒から 120 秒に変えると、一覧と記事詳細だけが 120 秒に変わります。`latest` は要求ごとの SSR、`ranking` は 300 秒の ISR のままです。`lazy` は描画設定の継承や API 呼び出しの時期に影響しません。

`revalidate` を指定できるのは、**同じルートに `render: RenderMode.Server` を明示した場合だけです。** 値は再生成間隔を表す正の整数で、単位は秒です。次の指定はコンパイルエラーです。

| 誤った指定 | 修正方法 |
|---|---|
| `revalidate: 300` だけを指定。親が Server の場合も同じ | 子にも `render: RenderMode.Server` を書く。親と同じ条件なら両方を省略する |
| `RenderMode.Client` または `RenderMode.Static` に `revalidate` を併記 | `revalidate` を削除する |
| `RenderMode.Server` に `revalidate: 0` を併記 | 毎回 SSR にするには `render: RenderMode.Server` だけを残す |
| `revalidate` が負数、小数、文字列 | 再生成間隔を正の整数で指定する |

### 動的な初期 HTML の照合

`RenderMode.Server` を指定したページで `naxus check --ssr-source` を実行すると、検査済みの UI から生成した Native の `ServerViews` を確認できます。登録した画面では `renderPageN` の N はルートの添字です。クライアント側で描画するページにも添字を割り当てるため、公開ページの番号は連続するとは限りません。

- メソッドの引数は、末端の画面から親の画面、最後に外枠の順で、各テンプレート内で最初に参照した表示値です。同じ場所で再利用する値は一度だけ渡します。子にバインドした入力は親の式から計算します。
- `@if` と `@else` では選ばれた側だけを出力します。`@for` は渡されたリストの順に出力し、空のときだけ `@empty` を出力します。繰り返す子のローカルなスカラー値は配置ごとにリストを渡します。値が足りない場合には空文字を返すため、呼出側は完成した文書として送信せずエラーを処理します。反復する子が個別のリストを所有する場合は、リストの入れ子を渡せないため、該当する `@for` の位置で診断します。
- 文字列は通常のテキストとして渡します。生成したメソッドがテキストと属性の位置に応じてエスケープします。初期値と入力属性はブラウザで読めるため、ログイン中の情報や未公開の下書きは渡せません。
- 照合には同じビルドの `data-nx-route` と `data-nx-version`、ブラウザ側の `nxServerRoutes` を使います。子は親からの配置 `data-nx-site`、反復ごとの `data-nx-row` と `data-nx-key`、子への入力 `data-nx-in-N` を組み合わせて区別します。異なる親で同じキーを使えます。入力欄の `data-nx-node` だけでは繰り返し内の対象を特定できません。

本体の `python3 -B compiler/scripts/bootstrap/test-initial-html.py <開発SDK>` は、登録した画面を Debug と Release の両方でビルドし、同じ入力の HTML と世代、匿名の公開 GET を検査します。動的な文書は固定配置の再開対象から除外しています。再開時の入力・イベント・フォーカスの照合は [#70](https://github.com/naxus-lang/naxus-docs/issues/70) が扱います。

### 公開データと本人用データ

記事本文と閲覧者のお気に入り状態が同じ画面にある場合は、次の順で扱います。

1. Web サーバーは許可された公開 GET で記事本文を取得します。API へ閲覧者の Cookie や認証ヘッダーを転送しません。初期 HTML、復元データ、共有キャッシュには公開情報だけを含めます。
2. ブラウザは Hydration で本文と取得済みデータを再利用します。セッションを確認して API から本人のお気に入り状態を取得し、該当箇所を更新します。
3. 本人の下書きなど、表示に認証が必要な画面は親または個別ルートで Client を指定します。要求ごとの SSR でもサーバーが取得できるのは公開 GET に限ります。認可は API が行います。

同じコンポーネント内で初期描画用の取得とブラウザ再開後の取得をどう区別するかは[実装前の検討事項](../adr/compiler/0087-browser-rendering.md#m32-の初期描画と再開)です。

#### Native で初期データを取得する

開発 SDK の `@naxus/public-get` から `PublicApi`、`PublicPath`、`PublicGet` を読み込みます。起動時に `PublicApi` へ宛先、許可するパス、除外するパスをまとめて一度だけ登録します。登録に失敗した場合は待受を開始しません。DTO や画面の登録から公開範囲を推定しません。

```naxus
let api = new PublicApi {};
let paths = new List<PublicPath> {};
paths.add(new PublicPath { pattern: "/api/articles", queryKeys: "tag limit offset" });
paths.add(new PublicPath { pattern: "/api/articles/:slug", queryKeys: "" });
let reserved = new List<string> {};
reserved.add("/api/articles/feed");
if (api.loopback(port, paths, reserved) == false) { return 1.0; }
```

- ローカルの `loopback` は HTTP で `127.0.0.1` の指定ポートにだけ接続します。配備用には `api.https(host, port, paths, reserved)` を使います。ホスト名とポートは起動設定から渡し、HTTPS が失敗しても平文には切り替えません。
- パスの `:slug` は空でない1区間です。許可と除外は合計128件、登録表は32 KiB までです。除外する固定パスが優先されます。許可に一致しない場合と複数の許可に一致した場合は拒否します。`queryKeys` は空白区切りの任意のキーで、空ならクエリを許しません。重複キー、空の値、未登録のキーも拒否します。
- 通常メソッド内で `let reads = new PublicGet {};` を作り、`let reply = reads.get("/api/articles?tag=example&limit=1");` のように渡します。対象は先頭が `/` の相対パスとクエリで、合計4096バイトまでです。パスの引数には英数字、`-_.!~*'()`、大文字の16進数でパーセント符号化した空白と UTF-8 の非 ASCII 文字を使えます。ドット区間や英数字の別表記は拒否します。
- ブラウザから受け取った Host、Cookie、Authorization を渡す引数はありません。通常の API 転送とは別に、5秒、本文4 MiB を上限に GET を1回だけ送ります。リダイレクトを追いません。許可外では送信せず、`reply.status` は 0、`reply.error` は `"denied"` です。成功には状態 200 と JSON のオブジェクトまたは配列が必要です。空のエラーを確認し、`reply.body` の型と公開できる内容を検査してから描画します。

[Native の利用例](https://github.com/naxus-lang/naxus/tree/main/compiler/scripts/bootstrap/fixtures/public-get)ではコントローラーから取得した値をエスケープして初期 HTML に入れます。ここでの取得だけで、配信済みの全画面が自動的に SSR に切り替わることはありません。
