# DI が直接保持できる依存は同じスコープか祖先に限る

Status: Accepted（宣言と静的検査）

repos:

- naxus-compiler#98cd6e0

[コンパイル時 DI](0001-compile-time-di.md) に所有スコープを加える。無指定の class と起動点 `App` はアプリ共有とし、別の寿命を持つ class は `stdlib/di/scoped` を import して `@Scoped(HttpRequestScope)` のように宣言する。`HttpRequestScope` はパッケージやアプリが定義する class 名であり、そのインスタンスを注入するわけではない。HTTP やゲーム固有の名前を言語に予約しない。

- **依存の向き**：コンストラクタで実体を保持できるのは、依存先が自分と同じスコープか祖先の場合だけ。この段階では名前付きスコープはすべてアプリ直下で、別の名前同士は兄弟となる。`RequestHandler → AppConfig`、同一リクエスト内の `RequestHandler → RequestCache` は許可し、アプリ共有の `AuditService → RequestCache` はビルドエラーにする。依存元のスコープを暗黙に変えない。
- **検査と生成は別**：import された class は `App` のコンストラクタから到達しなくても依存の向きを検査する。`@Scoped` 自体は生成の入口にならず、起動時のアリーナへは追加しない。
- **型名の受け渡し**：[デコレータ定義](0016-compile-time-decorators.md) の引数型 `ClassRef` は、import 推移閉包の class 宣言を静的に参照する。文字列・未定義名・struct は不可。実行時の型オブジェクトは作らない。

この決定はスコープの種類と依存方向を扱う。**同じ一回の境界内**でだけ共有するための同期の開始・破棄は、後続の [0029](0029-lexical-child-di-boundaries.md) で定める。

[0040](0040-class-composition.md) で生成したコンストラクタ引数にも、同じ寿命の検査を適用する。役割による [依存制約](0041-optional-dependency-policies.md) を満たしても寿命の違反は許可しない。
