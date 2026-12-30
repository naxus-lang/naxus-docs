# 同期の子 DI スコープは呼び出し側がブロックで開閉する

Status: Accepted

[0028](0028-di-scope-dependencies.md) の `@Scoped(S)` はインスタンスの所有先を宣言するだけであり、リクエスト到着などのイベントを表さない。境界を知るパッケージやアプリが `AppScope`（`stdlib/di/app-scope`）をコンストラクタで受け取り、同期の文 `this.appScope.withScope<S>(s => { ... });` で子を一回開く。

- ブロックの入口では `s.resolve<T>().method(...)` で `@Scoped(S)` の型を指定する。業務クラス間の依存とアプリ共有クラスへの依存は、従来どおりコンストラクタに書く。
- コンパイラは到達する境界と `resolve` の型引数から、種類ごとに生成対象と初期化順を求める。ブロックを実行するたび、その種類の子のアリーナを新しく確保する。親の依存は子しか使わないものも含めてアプリに一度だけ確保し、その実体を渡す。型名をキーに検索するランタイムコンテナは置かない。
- ブロックの末尾でその子だけを解放する。同じ `AppScope` から入れ子で開いても、両者はアプリ直下の**兄弟**であり、互いの生成済みオブジェクトを継承しない。
- この同期版はブロックを値として返さず、`return` は受け付けない。境界の引数と `resolve<T>()` の生の参照を外に渡す API、非同期処理、任意の順番での `close()` は含まない。メモリの解放は、外部リソースを閉じることとは別である。

## 同期式で作成する子

Native のサービスが処理ごとに独立した状態を必要とする場合は、`@naxus/di/factory` の `Factory<T>` をコンストラクタに注入する。実行時の生成は `create()` の呼び出しごとに行う。次の例では `Pg` と `PgSession` が同じ取引スコープに属し、`PgQuery` はコンストラクタで `PgSession` を受け取る。

```nx
import { Factory } from '@naxus/di/factory';
import { Scoped } from '@naxus/di/scoped';
import { PgTable } from '@naxus/orm/pg-table';
import { Transaction } from './transaction.nx';
import { UserRow } from './user-row.nx';
import { PgQuery } from './pg-query.nx';

@Scoped(Transaction)
class Pg {
  constructor(private query: Factory<PgQuery>) {}

  from(table: PgTable<string, UserRow>): PgQuery {
    return this.query.create().from(table.sqlIdentifier);
  }
}
```

```nx
let users = Tables.users;
let rows = this.pg.from(users).select(users.id, users.name).many();
let typed: List<UserRow> = this.pg.from(users).select(users.id, users.name).many();
```

- `Factory<T>` は子の生成を登録する。登録先はスコープ指定のない具象 class に限り、その型の直接注入や異なる親スコープからの重複登録は拒否する。子から親のスコープやアプリに属する依存を注入できる。子を保持するために object から class を参照することはできない。
- 直接呼び出した `create()` またはその結果に `this` を返す操作を連ねた式だけを、同期メソッドの単一の `return` で呼び出し元へ渡せる。呼び出し元が子の領域を用意するため、例では `from` の復帰後も `select` と `many` が同じ子を参照する。メソッド名は任意であり、オーバーロードは明示引数で解決する。
- 初期化式、文、条件式、戻り式の評価が終わると、その式で生成した子を生成の逆順に解放する。途中で失敗した場合も購読を解除する。一つの式中に複数の子があれば、最後の呼び出しまで各インスタンスを維持する。親のセッションと所有権を受け取った結果は維持する。子の変数への保存、一般の class 返却、非同期への持ち越しは含めない。
- この仕組みは取引開始やコミットを行わない。接続の管理と取引の完結は親の責務であり、式の終了時に親のリソースを解放してはならない。

[回帰試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-expression-scope.py) では、取引ごとに独立したカウンタと通知の購読を使って、親の共有と子の破棄を確認する。実際の接続と取引の検証は [ORM の移行](https://github.com/naxus-lang/naxus-docs/issues/37) で別に行う。
