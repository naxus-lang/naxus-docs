# ブラウザのルーティング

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

外枠の外部 HTML に空の `router-outlet` を一つ置きます。固定要素の中に置けます。`@if` や `@for` の内側、子コンポーネント、画面内の入れ子には対応しません。リンクは遷移先の実際の href を持ちます。パラメーターが必要なリンクには、例えば `<a [routerLink]="ArticleRoute" [routerParams]="article">記事</a>` のように構造体型の式を指定します。`article` は `List<ArticleParams>` の行などで使用できます。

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

試作の対象は固定構造、単純な `int`・`string` の表示、テキスト入力、固定リンク、フォームの一部です。子は画面から一段に限り、同一の子の反復、子へのバインディング、`@if`・`@for` などは外部 HTML で診断します。構造不一致は子、画面、外枠のうち照合に失敗した範囲を作り直します。ルートや生成形式が一致しない場合は通常のマウントに戻ります。[接続と復旧の検証](../compiler/template-ir.md#初回-html-の再利用)も参照してください。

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
- `:name` は一つの区間です。名前と構造体のフィールドは一対一で、型は `int` または `string` です。int は符号付き64ビットの範囲で、任意のマイナス記号と1～19桁の十進数字を受け付けます。string は UTF-8 でパーセント符号化します。空、区切り文字、制御文字、単独の `.` と `..` は使えません。文字列内のピリオドはリンク生成時に `%2E` にします。
- 同じ形の定義を重複させるとコンパイルエラーです。複数候補が一致するときは左から最初に異なる区間で固定部分を優先します。より優先される別ルートと同じ URL になるパラメーターでのリンク生成は失敗します。
- 初回は現在の URL で表示します。通常リンクと navigate は履歴を一つ追加し、replace は現在の項目を置き換えます。完全に同じ URL への遷移は何もしません。戻る・進むは `popstate` で表示を合わせ、履歴を追加しません。履歴には画面インスタンスや Store を保存しません。
- 照合対象はパスです。型変換できない値や未登録パスでは URL を維持して notFound を表示します。クエリとフラグメントだけの変更では画面を維持します。型付きリンクの生成先には以前のクエリやフラグメントを付けません。
- 通常の同一オリジンのクリックとキーボードによるリンク起動を処理します。変更キー、中クリック、別タブ、download、既に既定動作を抑止したイベントはブラウザ側の動作を保ちます。通常の固定 href と routerLink は併記できません。
- 通常の画面切り替えでは表示先にフォーカスを移し、先頭へスクロールします。初回と履歴移動では強制しません。遷移処理中のフックから別の遷移を開始するとエラーになります。

## 画面の寿命

外枠を維持し、パスが変わるたびに旧画面を破棄して新しい画面を生成します。画面の子、キー付き行、購読、イベント、更新予約も解放します。複数ホストは同じ URL を参照し、画面の実体は独立します。最後の外枠の unmount で履歴監視を解除します。

[スコープ指定のない State](store.md) はアプリで共有し、[画面スコープ](../compiler/dependency-injection.md#ブラウザの画面スコープ)は再生成します。[フォーム](forms.md)の保存は Store の有無で同じ `(submit)="save($event)"` を使えます。離脱時に保存や dispatch を追加しません。再接続時に残るのは存続する State の確定値です。dirty、touched、IME 変換中の文字列は引き継ぎません。ページ全体の再読み込みではアプリのメモリ上の状態も初期化されます。

[開発サーバー](../tooling/cli.md#ブラウザ開発サーバー)では `index.html` のスクリプトを `src="/out/debug/main.mjs"` と指定します。`/out` と `/__naxus` は配信用に予約されています。別の HTTP サーバーに配置する場合も、深い URL への画面要求に入口の HTML を返す設定が必要です。
