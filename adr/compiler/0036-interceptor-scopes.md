# Interceptor を App・Controller・メソッドの 3 階層で適用する

Status: Accepted

repos:

- naxus-compiler#86763ed

共通のログは App 全体、監査は特定の Controller 全体、個別の検査は対象メソッドだけに適用できるようにする。これらの範囲は処理を呼び出す場所を決める。インスタンスを共有する寿命は [DI スコープ](0028-di-scope-dependencies.md) が決める。

## デコレータの汎化（M2）

[0038](0038-compile-time-call-composition.md) の `compose` で、フックの選択と正常時の呼び出し順を `.nx` 側に記述できる。次の例は `LoggingInterceptor` を直接注入したクラスで使用する。import は省略した。

```nx
@decorator()
class Logging {
  compose(target: MethodRef) {
    target.before(LoggingInterceptor.before);
    target.after(LoggingInterceptor.after);
  }
}
```

`@UseInterceptor(LoggingInterceptor)` のように型を利用側で指定する場合は、`constructor(hooks: ClassRef) {}` を宣言し、`this.hooks.before` と `this.hooks.after` を渡す。どちらも同じメソッドへの直接呼び出しになる。

上の規則はメソッドを直接呼んだときも適用される。標準ライブラリの `stdlib/di/use-interceptor.nx` は `describe()` で `scope: "entry"` を宣言する。これにより、同じ `compose` の仕組みで CLI や HTTP の入口に処理を配置できる。

### @Logging() からログが出るまで

1. コンパイル時に `@Logging()` の定義を読み、`compose` が参照する `LoggingInterceptor` を特定する。同じ Controller のコンストラクタにある該当の依存を探し、フックの呼び出しをルート処理に組み込む。
2. アプリの起動時に DI が `LoggingInterceptor` の実体を用意し、Controller に注入する。
3. 対象のリクエストが届くと、生成済みのルート処理がその実体の `before()`、ルート本体、`after()` を順に呼ぶ。正常終了した場合にだけ `after()` を呼ぶ。ログを出すのは各フックの中に書いた処理である。

フックに次の処理を渡さない。同期クロージャを導入せずに前後の処理を表現できる。キャッシュに値があれば本体を省略して成功応答を返す、といった制御には追加の仕組みが必要になる。

## 3 階層への適用

`@Interceptor()` でフックを持つ DI class を宣言する。コンストラクタでその実体を注入し、`@UseInterceptor(T)` を付けた場所で適用範囲を指定する。注入しただけでは実行しない。これにより、同じ Controller に注入した複数の Interceptor をメソッドごとに使い分けられる。

以下は別ファイルに置く宣言の抜粋。import は省略した。

```nx
@UseInterceptor(AccessLog)
class App {
  constructor(private log: AccessLog, private http: HttpGateway) {}

  run() {
    Http.serve(19080.0, this.http);
    return 0.0;
  }
}
```

```nx
@Controller("/users")
@UseInterceptor(Audit)
class UserController {
  constructor(private audit: Audit, private limit: RateLimit) {}

  @Get("/list")
  list() {
    return new HttpResponse { status: 200.0, body: "list", contentType: "" };
  }

  @Get("/export")
  @UseInterceptor(RateLimit)
  exportUsers() {
    return new HttpResponse { status: 200.0, body: "export", contentType: "" };
  }
}
```

| 指定先 | 実行範囲 |
|---|---|
| `App` | HTTP ではルート不一致の 404 を含め、ハンドラに渡された各リクエスト。CLI では `App.run()` 1 回 |
| Controller | その Controller が担当する全ルート。手書きの `handle` も対象 |
| Controller のメソッド | 指定したルートメソッドまたは手書きの `handle` へのディスパッチだけ |

HTTP サーバーの起動・終了は lifecycle が担当する。App の HTTP フックを `Http.serve` の前後で重ねて呼ばない。Service や Controller 内の通常のメソッド呼び出しからフックを再実行しない。

## 合成と失敗

標準の入口フック名は `before()`、`after()`、`error()` に統一する。引数なしの `error()` は失敗時の後始末を行い、`error(e: T)` は型が一致したときに失敗を応答へ変換する。どちらもデコレータ定義の `target.error(...)` で登録する。

- `before` は App → Controller → メソッドの順。同じ階層ではコンストラクタ引数の順。指定は重ねて書ける。1 経路に同じ Interceptor 型を重複指定したら診断する。
- 本体を 1 回呼び、成功時は `after`、失敗時は `error` を逆順に実行する。`before` が失敗したら本体へ進まず、開始済みのものだけを巻き戻す。`before` 省略時はその段階に到達した時点で開始済みとする。
- `@Transactional()` は `order: "innermost"` を宣言し、 `compose` で `TransactionInterceptor` を選ぶ。パッケージ側は適用するメソッドの階層でこの依存を最後に注入し、本体を直接囲む。これにより外側に失敗を渡す前に rollback を済ませる。Service 上の既存宣言は入口へ移す。
- [オーバーロード](0039-method-overloads.md) した型付きフックはメソッド → Controller → App の順に探す。各階層で具体型、次に `Error` の順で選び、最初の 1 件だけが応答を作る。同じ階層の同型の変換はコンパイルエラー。後始末用の引数なし `error()` は外側まで実行する。未捕捉なら HTTP 500 または CLI 終了コード 1 とする。

入口での `before()` と `after()` は `void` なら正常終了、`double` なら 0 が成功を表す。開始に失敗した層自身の終了処理は呼ばない。未処理の失敗は CLI では標準エラーに原因を出力し、HTTP では失敗したリクエストのみに 500 を返す。

## 型付きエラーの例

`examples/interceptors` の `GET /users/detail` では、次の順で失敗が伝わる。

1. `UserService.find` が `throw new UserNotFound { userId: id };` で具体的な struct の所有権を入口へ移す。成功時の戻り型は `string` のまま維持する。
2. `UserController.detail` に指定した `NotFound.error(e: UserNotFound): HttpResponse` が値を借用し、404 応答を作る。CLI の変換は終了コードを `double` で返す。
3. 変換したエラー値を一度だけ破棄し、外側の後始末も実行する。次のリクエストは新しいエラー状態で始まる。

## コンパイラと検証

[0038](0038-compile-time-call-composition.md) の `ClassRef`、`MethodRef` と呼び出し合成を使う。適用先の class に型が一致する直接注入が 1 件あることを検証する。デコレータは provider を追加しない。未注入、対象型の宣言漏れ、適用先の誤りは意味解析で報告する。

[0017](0017-http-route-decorators.md) のルート合成で元の Controller とメソッドの情報を維持する。`@HttpCompose()` の委譲先でも同じ実行順を保つ。App の依存は起動時に解決し、HTTP コールバックから利用できるようにする。リクエストごとの型検索は行わない。

| AOT テスト | 期待する `before` の順序 |
|---|---|
| 別の Controller の `GET /health` | AccessLog |
| `GET /users/list` | AccessLog → Audit |
| `GET /users/export` | AccessLog → Audit → RateLimit |
| ルート不一致 | AccessLog |

同じコンパイラで `@Logging()`、その別名、`@UseInterceptor(LoggingInterceptor)` の AOT 実行結果が一致することを検証する。参照先が未定義の場合や、別名経由で同じ型を二重指定した場合は診断を確認する。

成功時と失敗時の逆順、途中失敗、直接配信と合成ルートでの実行回数、失敗直後の正常リクエストも検証する。`mise run aot-entries` は生成済み HTTP コールバックにリクエストを渡す。DB の移行手順は [dbms 0002](../dbms/0002-pg-request-transaction.md) を参照。
