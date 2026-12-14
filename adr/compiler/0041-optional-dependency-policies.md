# .nx で選択する DI 依存制約と CQRS

Status: Accepted

repos:

- naxus-compiler#98cd6e0

## 背景

標準の構成は機能単位の VSA とする。読み取りの経路に更新処理が混ざる事故を防ぎたい機能では、許す依存の向きと必要な層をパッケージで宣言する。コンパイラは [クラス合成](0040-class-composition.md) と依存グラフの検査を提供する。CQRS の名前や階層を予約しない。

## 汎用規則

`compose(target: ClassRef)` 内で対象自身に制約を付ける。App の規則では `target.classesWith(Role)` で読み込み済みの全 DI class から役割を選べる。検査は App からの到達性と独立して行う。

| 操作 | 意味 |
|---|---|
| `allowDependencies(A, B)` | 各依存先は A または B に一致する。引数なしはすべて禁止。複数の規則はすべて満たす。 |
| `allowDependenciesWithEntryHooks(A, B)` | その規則に限り、同じクラスの入口に実際に適用されたフックの提供者も許す。 |
| `forbidDependencies(A)` | A に一致する依存を拒否する。 |
| `requireDependency(A)` | コンストラクタに A に一致する依存を 1 件以上要求する。 |
| `exclusive("group")` | 同じグループの異なる役割を同じ class に付けることを拒否する。 |

一致条件は具体的な class またはデコレータの適用。引数のないクラス制約はデコレータ定義に付けて再利用できる。例えば `@decorator() @Query() class QueryHandler` は Query の制約と分類を引き継ぐ。合成元は対象への許可・禁止・必須・排他に限る。循環を拒否し、同じ祖先は一度だけ評価する。

コンストラクタの依存、自動注入、子スコープの `resolve<T>()` の各辺を検査する。HTTP 内部のルーターを追加する前に行う。スコープの寿命は [0028](0028-di-scope-dependencies.md) で別途検査する。違反時は依存元の位置と経路を表示する。プロジェクトの診断は CLI と LSP が同じ解析を使用する。

## 標準例の三段階

| 段階 | 規則 |
|---|---|
| 1 | 通常の DI。CQRS の宣言は不要。 |
| 2 | Query → Query または Shared、Command → Command または CommandStore または Shared、Shared → Shared。対象から無指定の依存先への辺は拒否する。 |
| 3 | App の `@StrictLayers()` で、Controller → Handler または Bus、Bus → 同じ側の Handler、Handler → Service → Repository → Store を検査する。Handler・Service・Repository は次の層が必須。Shared は補助依存。QueryStore は Shared のみ許す。 |

`packages/naxus-cqrs` の `@Queries()` と `@Commands()` は直接 import した同じ側の Handler を注入し、`handle` から `execute` を生成する。Bus は任意。直接 DI でも同じ制約を適用する。App は接続の起動や入口を組み立てられる。制約を持たないクラス同士には影響しない。標準例の層を変える場合は App に独自の規則を指定する。

## 保証範囲

DI の分離は読み取り処理の無副作用性を証明しない。独自の外部関数やドライバーの内部は検査範囲外。`@CommandStore(Pg)` は明示したドライバーへの境界で、Query の役割を持つドライバーは拒否する。[PostgreSQL の接続と権限](../dbms/0002-pg-request-transaction.md) は別途分離する。モデル型の共有、物理 DB の分割、レプリケーション、全プロジェクトでの採用はいずれも要求しない。
