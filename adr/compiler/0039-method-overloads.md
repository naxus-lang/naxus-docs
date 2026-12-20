# メソッドのオーバーロードと型付きエラーの選択

Status: Accepted

repos:

- naxus-compiler#86763ed

## 決定

同じ所有型の実行時メソッドは、名前と引数型の並びで区別する。引数の個数、順序、型のいずれかが異なれば同名のメソッドを宣言できる。引数名と戻り型は選択に使わない。呼び出し側の型注釈によって選択が変わるのを防ぎ、通常の呼び出し先をコンパイル時に確定する。

```nx
class UserService {
  find(id: int) { return "by id"; }
  find(email: string) { return "by email"; }
}
```

`find(1)` は int、`find("alice@example.com")` は string の宣言に解決する。`find(1.0)` は double の候補がないので診断する。引数は一度だけ評価する。候補の宣言順は優先順位に影響しない。

- 対象は `class` と `object` の固定引数の実行時メソッド。コンストラクタ、namespace、デコレータ定義、ジェネリックと可変長のメソッドは対象外。
- 同一シグネチャの重複は宣言位置、一致する候補のない呼び出しは呼び出し位置に報告する。
- [呼び出し合成](0038-compile-time-call-composition.md) の適用先は宣言ごとに区別する。`target.name` はソースのメソッド名を返す。前処理と後処理は追加引数の定数型に合う宣言を選択する。

## Interceptor の error

[入口のフック](0036-interceptor-scopes.md) では、送出された値の具体型が実行時に決まる。コンパイラは `target.error(this.hooks.error)` から該当する各宣言を登録し、送出時の型タグに応じて呼び分ける。

| 宣言 | 役割 |
|---|---|
| `error()` | 開始済みの層で失敗時に後始末をする |
| `error(e: UserNotFound)` | UserNotFound の送出を応答に変換する |
| `error(e: Error)` | その階層で具体型に一致しなかった送出を応答に変換する |

`Error` は送出された struct を借りて受け取る組み込みの不透明型で、同名の型宣言はできない。値を受け取る側でフィールドを参照するには具体型を引数に指定する。継承、キャスト、送出型の宣言は不要。`before()` や `after()` の非ゼロステータスには送出された struct がないので、型付き変換の対象外とする。

HTTP ではメソッド → Controller → App の順に探す。各階層で具体型の一致を優先し、該当しなければその階層の `Error` を使う。したがってメソッドの `Error` は Controller の具体型より先に選ばれる。同じ階層に同型の変換が複数ある場合は、別々の Interceptor でもコンパイルエラーにする。

応答を作るのは 1 件だけで、HTTP では HttpResponse、CLI では double の終了コードを返す。後始末は外側まで続く。同じ Interceptor が両方を持つ場合は引数なしの後始末を先に実行する。未処理の場合は HTTP 500 または CLI 終了コード 1。

## 検証

`examples/interceptors` の UserService と NotFound が通常呼び出しとエラー変換の例。`mise run aot-entries` で引数の型・個数・順序、重複宣言、複数階層での優先順位を確認する。`mise run aot-pg-isolated` は rollback 後に具体型の変換を呼ぶことを確認する。
