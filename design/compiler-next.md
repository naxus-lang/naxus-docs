# naxus-compiler の開発計画と実施結果

2026-12-15 時点で M14 まで実装・検証済み。次は M14.5 で差分ビルドを実装する。仕様の正本は各 ADR に置く。

## 実施結果

| 計画 | 実装と確認内容 |
|---|---|
| M1 | bench の数値型を修正した。`mise run check-examples` で正常系 17 本の LLVM IR とスコープ違反 1 本の診断を検証する。ベンチマークの終了コードは 8。 |
| 定数 | [namespace 内の const](../adr/compiler/0037-namespace-constants.md) に移行した。`examples/pg/schema/tables.nx` の `Tables.users` は、ローカル別名からも同じ SQL を生成する。 |
| M2 | [コンパイル時の呼び出し合成](../adr/compiler/0038-compile-time-call-composition.md) で独自デコレータを定義できる。[App・Controller・メソッドの Interceptor](../adr/compiler/0036-interceptor-scopes.md) と [トランザクション](../adr/dbms/0002-pg-request-transaction.md) を標準ライブラリに実装した。 |
| M3 | [Lifecycle](../adr/compiler/0024-pg-datasource-lifecycle.md) でアプリ共有の provider を依存順に起動し、途中失敗時も開始済みのものを逆順に閉じる。トランザクションの extern をパッケージに移動した。 |
| M4 | [検証済みの解析結果](../adr/compiler/0004-semantics-in-naxus-syntax.md) を IR 生成に渡す。`naxus check <main.nx>` はファイルを出力せず、`compile` と同じ意味診断を返す。 |
| M5 | [CLI と LSP の診断](../adr/lsp/0001-diagnostics-from-naxus-syntax.md) に宣言元のファイルと位置を反映した。日本語と絵文字を含む行で UTF-16 の列を確認した。 |
| 型付きエラー（計画上の M6） | [Interceptor の失敗処理](../adr/compiler/0036-interceptor-scopes.md) として実装した。最も近い型一致の `error(e)` が HTTP 応答または CLI 終了コードに変換する。 |
| M7 | [クラス単位の合成](../adr/compiler/0040-class-composition.md) と [任意の DI 依存制約](../adr/compiler/0041-optional-dependency-policies.md) を追加した。通常の DI、直接 DI と自動生成 Bus、厳格な層と PostgreSQL の接続分離を CLI と HTTP で検証した。 |
| M7.5 | [所有権と初期化](../adr/compiler/0042-ownership-plan.md)、[コレクションの複製](../adr/compiler/0043-collection-value-copy.md)、[HTTP 応答の寿命](../adr/compiler/0045-http-response-lifetime.md) を整理した。 |
| M8 | [所有する戻り値](../adr/compiler/0044-owned-results.md) を実装し、[記事の作成と更新](../adr/compiler/0046-command-results.md) と [UTF-8 を使った字句解析・構文解析](../adr/compiler/0047-string-scalar-index.md) で検証した。 |
| M9 | [固定幅の数値型とビット演算](../adr/compiler/0048-fixed-width-numbers.md) を追加した。`examples/numeric` で 48 ビットの値の分解と再構築、`examples/compiler-mini` で `u64` のトークン位置を検証した。 |
| M9.5 | [任意精度の decimal](../adr/compiler/0049-arbitrary-precision-decimal.md) を実装した。中間計算、明示的な丸め、JSON、PostgreSQL の `numeric(36,10)` の往復、除算エラー時の解放と rollback を検証した。 |
| M10 | [固定長配列と読み取り専用スライス](../adr/compiler/0050-arrays-and-slices.md) を実装した。[パケットの例と検証手順](m10-arrays-and-slices.md) でコピーと借用、範囲外の診断と例外、初期化途中の解放を確認した。 |
| M11 | [通常のジェネリックメソッドと型引数の推論](../adr/compiler/0051-generic-methods-and-inference.md) を実装した。[使用例と検証手順](m11-generics.md) で具体型ごとの生成数、所有権、記事の JSON 復号、トークンの読み出しを確認した。 |
| M12 | [enum と網羅性を検査する match](../adr/compiler/0052-enums-and-match.md) を実装した。[記事検索とトークンの例](m12-enums-and-match.md) で、空文字と条件なしの区別、型検査、分岐内の借用、複製と解放を確認した。 |
| M12.5 | [コンパイル工程の計測と LLVM IR の再現性](../adr/compiler/0053-deterministic-ir-and-timings.md) を実装した。`--timings` で工程を計測し、別プロセス間の出力を比較できる。 |
| M13 | [UTF-8 の位置変換、部分文字列と検索](../adr/compiler/0054-utf8-string-operations.md) を追加した。[使用例と計測結果](m13-utf8-strings.md) で字句解析のコピー量と記事タイトルの往復を確認した。 |
| M14 | [型付きハンドルとファイル I/O](../adr/compiler/0055-file-io-and-native-ownership.md) を実装した。[通常の DI メソッドの Interceptor](../adr/compiler/0056-method-interceptors.md) で型の合う代替値を返し、呼び出し元を続行できる。[使用例と検証結果](m14-file-io.md) にディレクトリ操作、文字コード変換、ファイル入力版の構文解析と記事の JSON Lines 出力をまとめた。 |

## 再検証

`naxus-compiler` で以下を実行する。AOT テストは macOS の `xcrun clang` を使用する。

```sh
mise run check-examples
mise run check-determinism
mise run bench-compile
mise run bench-lexer
mise run aot-enums
mise run aot-bench
mise run aot-ownership
mise run aot-returns
mise run aot-strings
mise run aot-io
mise run aot-numeric
mise run aot-decimal
mise run aot-arrays
mise run aot-generics
mise run aot-generic-methods
mise run aot-compiler-mini
mise run aot-compose
mise run aot-entries
mise run aot-cqrs
mise run aot-di-scopes
mise exec -- cargo test --workspace --locked
mise exec -- cargo test --workspace --locked -- --ignored --skip pg_handle_lifecycle
mise run aot-pg-isolated
```

- M14 の `naxus-compiler#f74e311` と `naxus-lsp#d002a81` で通常 203 件、追加 4 件、LSP 27 件、一時 PostgreSQL の統合テストが成功した。サンプル 34 本を LLVM で検証し、両 DI 配置・両最適化設定で I/O の失敗時を含めて未解放数ゼロを確認した。
- M13 の `naxus-compiler#3f4b557` と `naxus-lsp#3d5d2e4` で通常 199 件、追加 4 件、LSP 26 件、一時 PostgreSQL の統合テストが成功した。サンプル 29 本を LLVM で検証し、デバッグ版とリリース版のそれぞれで別プロセス間の IR の一致を確認した。
- M12 と M12.5 の `naxus-compiler#f2d3b38` と `naxus-lsp#7ede4e5` でサンプル 28 本の LLVM 検証とプロセス間の IR 比較、通常 196 件、追加 4 件、LSP 25 件が成功した。両 DI 設定で enum の初期化・複製・解放を `-O0` と `-O2` で検証し、一時 PostgreSQL で QueryBus の 4 種類の絞り込みと既存のトランザクションを確認した。
- M11 の `naxus-compiler#d546ad3` と `naxus-lsp#ac4b7c0` でサンプル 27 本、通常 189 件、追加 4 件、LSP 24 件が成功した。両 DI 設定で `-O0` と `-O2` の AOT テストを行い、復号失敗や構文エラーを含めて追跡対象の未解放数がゼロになることを確認した。一時 PostgreSQL で記事作成、更新、取得、競合、ロールバックも検証した。
- M10 の `naxus-compiler#0fdf3db` と `naxus-lsp#e1aaa5a` でサンプル 26 本、通常 180 件、追加 4 件、LSP 23 件が成功した。配列の AOT テストは両 DI 設定で `-O0` と `-O2` を検証した。一時 PostgreSQL で記事を挿入した直後の範囲外アクセスによって挿入が取り消されることも確認した。
- M9・M9.5 の `naxus-compiler#c397800` と `naxus-lsp#a74e221` でサンプル 25 本、通常 178 件、追加 4 件、一時 PostgreSQL での接続・記事・十進数テスト、LSP 22 件が成功した。生成したプログラムと Python の `Decimal` を 85 ケースで照合した。
- M9 の作業ツリーでサンプル 24 本、通常 175 件、追加 4 件、一時 PostgreSQL での記事処理と接続テスト、LSP 21 件が成功した。
- M7.5・M8 の `naxus-compiler#951f656` でサンプル 23 本、通常 172 件、追加 4 件、一時 DB での接続テスト 1 件が成功した。`naxus-lsp#a3a5698` では 20 件が成功した。
- M7 の `naxus-compiler#98cd6e0` でサンプル 22 本、通常 172 件、追加 4 件、一時 DB での接続テスト 1 件が成功した。`naxus-lsp#071d7ba` で `mise exec -- cargo test --locked --offline` を実行し、19 件が成功した。
- `aot-entries` では生成したコールバックを連続して呼ぶ。別途 `examples/interceptors` をループバックに限定して実行し、業務エラー 404 → 正常 200 → 未定義ルート 404 → 正常 200 を確認した。
- `aot-pg-isolated` は一時 PostgreSQL を Unix ソケットだけで起動する。接続の開閉と正常系、SQL 失敗時の rollback に加え、型付きエラーの変換時点で同一接続から挿入行が消えていることを確認する。

### M12.5 の計測結果

2026-12-14 に macOS 上で `mise run bench-compile` を実行した。リリース版のコンパイラで 1 回の予備実行後、別プロセスで 11 回ずつ全体をコンパイルした。表は各工程の中央値で、単位はマイクロ秒。プロセス起動や外部ツールによる最適化・リンクは含まない。列ごとに中央値を求めるため、各工程の合計と total には差が出る。

| 入力 | load | resolve | check | emit | write | total |
|---|---:|---:|---:|---:|---:|---:|
| compiler-mini | 834 | 57 | 135 | 407 | 75 | 1,509 |
| interceptors | 1,046 | 88 | 72 | 371 | 73 | 1,662 |
| cqrs-strict | 6,039 | 351 | 335 | 1,807 | 108 | 8,675 |

3 例とも `load` が最も長かった。この工程にはファイル探索、読み込み、字句・構文解析、宣言検証が含まれる。差分ビルドを設計するときは、同じ条件で各処理の内訳と再利用できる範囲を測る。

## 今後の計画（M14.5〜M21）

各段階で RealWorld の記事機能と Naxus 製の字句解析器・構文解析器を併走させる。前者では作成・参照・更新と失敗時の整合性、後者では入力とトークン列・構文木・エラー位置の対応を確認する。初期は小さな入力を固定し、各機能の完成に合わせて対象を増やす。VSA は構成の基本とし、CQRS の採否は機能ごとに決める。

| 段階 | 実装する項目 | 確認する境界 |
|---|---|---|
| M14.5 | 差分ビルド、依存追跡と永続キャッシュ | ファイル追加・削除、公開型、DI・デコレータ、ジェネリックの変更時に全体ビルドと同じ結果になること |
| M15 | Naxus の一部を Naxus 自身で解析 | 式・let・メソッドの結果を Rust 版と差分比較 |
| M15.5 | 並列コンパイルと最適化、大規模ベンチマーク | 並列度による結果の一致、コンパイル時間と生成プログラムの実行時間 |
| M16 | メモリレイアウトの制御 | サイズ、アラインメント、フィールド位置 |
| M17 | 安全な参照とポインタ | 寿命の検査と低水準操作の境界 |
| M18 | カスタムアロケータ | アリーナとプール、確保失敗時の処理 |
| M19 | C ABI の拡張 | 構造体の受け渡しと所有者 |
| M19.5 | [PostgreSQL の C ラッパーを撤廃](../adr/dbms/0004-direct-libpq.md)し、`.nx` から libpq を直接呼び出す | 行から struct への直接変換、結果の寿命、読み取り権限、CLI・HTTP の rollback |
| M20 | ランタイム依存を最小化した出力 | 独立した入口とリンク依存 |
| M21 | マルチスレッド・アトミック操作 | 共有状態、同期、終了時の解放 |

固定サイズの `decimal128` は `decimal` の後に別の型として追加する。実装時期は未定。

M8〜M15 で汎用言語としての基盤、M16〜M21 でシステムプログラミングの基盤を整える。OS、DBMS、ゲームエンジン、ECS、Web サーバー、フロントエンドを将来の検証対象とする。

## 移行時の注意点

- トップレベルの `let` は `namespace` 内の `const` に移す。ファイルごとに名前空間を import する。
- `@Transactional()` は Service から入口へ移し、`TransactionInterceptor` を同階層のフックの最後に注入する。`PgAdapter` の固定名による自動起動は警告付きで 1 リリースの間だけ維持する。
- 位置をまだ持たない診断は LSP で `main.nx` の先頭に表示する。

---

## 実装前の計画と調査記録

以下は作業開始時点の測定値と完了条件。現在の仕様・検証結果は上記を参照。

### 初期調査

| 検証 | 結果 |
|---|---|
| `mise exec -- cargo test --workspace --locked` | 150 件成功、失敗なし、5 件は既定で対象外 |
| ビルド直後の `naxus compile` と `llvm-as` | 正常系 15 本中 14 本成功。`examples/bench/main.nx` が型検査で失敗 |
| `examples/di-scopes/invalid/main.nx` | 想定どおり DI スコープ違反で拒否 |
| DB を使わないテスト用の `Store` でトランザクションを AOT 実行 | 開始が `-1.0` でも本体と終了を実行。開始成功・終了失敗の場合も含め、どちらも終了コード 0 |

PostgreSQL への接続と実データでの検証は含まない。`mise run aot-pg` は `pg-init` で `users` を初期化するため、使い捨てのテスト DB で別途実行する。

### M1. サンプルの回帰を自動で検出する

**最初の PR** で `examples/bench/bench-service.nx` の初期値、上限、増分をすべて `double` リテラルに揃える。現在は整数リテラルから `int` が推論され、[0018](../adr/compiler/0018-int-boolean-primitives.md) の `App.run()` の戻り型制約に合わない。一時コピーで修正し、AOT の終了コード 8 を確認済み。

- `mise.toml` に、コンパイラをビルドしてから全サンプルをコンパイルし、生成した IR を `llvm-as` で検証するタスクを追加する。新しい `main.nx` も自動で拾う。
- 失敗を期待する例はパスと期待する診断を明示する。別の理由で失敗した場合もテストを落とす。
- **完了条件**は正常系 15 本の成功、スコープ違反 1 本の診断一致、`mise run aot-bench` の成功。DB や HTTP サーバーの起動は不要。

### M2 と独立して進める変更 — namespace 内の const

[0037](../adr/compiler/0037-namespace-constants.md) に沿って、スキーマ定義をトップレベルの `let users` から `namespace Tables` 内の `const users` に移す。参照は `Tables.users` に統一し、メソッド内で `let users = Tables.users;` と短く書けるようにする。ファイルごとの import 範囲を検査し、移行前後で型と生成 SQL が一致することを確認する。

### M2. デコレータの汎化と Interceptor によるトランザクション管理

#### M2-1. 独自デコレータを .nx だけで追加できるようにする

[0038](../adr/compiler/0038-compile-time-call-composition.md) の `ClassRef`、`MethodRef`、`getDecorators()` と `compose` を作業ツリーに実装した。`@UseInterceptor(T)` と、適用する型を定義側に書いた `@Logging()` を同じ手順で解決できる。フックはパッケージ側の DI class に書く。naxus-compiler で `mise run aot-compose` を実行すると、正常終了・早期 return の呼び出し順と戻り値を確認できる。

**完了条件**は、ビルド済みの同じコンパイラで、利用者が新たに定義した `@Logging()` と `@UseInterceptor(LoggingInterceptor)` の実行順と出力が一致すること。デコレータ名を変更しても Rust のハンドラ登録や個別の IR 生成処理を追加せずに動作すること。

#### M2-2. App・Controller・メソッドの 3 階層で合成する

[0036 の提案とコード例](../adr/compiler/0036-interceptor-scopes.md) に沿って、App 全体、Controller 全体、Controller の各ルートメソッドに Interceptor を指定できるようにする。コンストラクタから注入し、適用する場所を `@UseInterceptor(T)` で選ぶ。`before()` は App → Controller → メソッドの順に実行する。正常終了時は `after()`、失敗時は `error()` を逆順に実行する。

#### M2-3. トランザクションを共通のフックに移す

`src/codegen.rs` の `emit_transactional_begin` は開始ステータスを保存する。これを使うのは終了時のハンドル選択で、本体へ入る前に分岐していない。`emit_transactional_end` は終了結果を捨てている。[dbms 0002](../adr/dbms/0002-pg-request-transaction.md) の入れ子の扱いにも影響する。

1. `crates/naxus-syntax/tests/transactional.rs` の `UnitOfWork` と `Store` を参考に、開始・本体・終了を記録する AOT テストを作る。開始失敗、終了失敗、通常の戻り、早期 return、二重開始を別々に検証する。
2. `naxus-syntax` で注入先、適用先、フックの型を検査し、各入口の実行順を確定する。`@HttpCompose()` で委譲しても各フックを一度だけ実行する。
3. `@Transactional()` を Service から入口に移す。`examples/pg` では `App.run()`、`examples/pg-http` では `/api/db` に指定し、`/health` では開始しない。対応する Interceptor が `Pg.begin()`、`Pg.commit()`、`Pg.rollback()` を呼ぶ。
4. 入口ごとのエラー状態を内部メソッドの隠し引数で伝播し、失敗時にも一時値、所有ローカル、子 DI アリーナを解放する。DB が失敗状態なら rollback する。HTTP はそのリクエストに 500 を返して継続し、CLI は標準エラーに原因を出力して終了コード 1 を返す。

**完了条件**は開始失敗時に本体も終了処理も呼ばず、終了失敗を成功として返さないこと。成功時は早期 return を含め終了処理が一度だけ走る。二重開始の失敗で内側が外側のトランザクションを終了しない。

### M3. DI の起動・終了処理から固定のクラス名を外す

[0027](../adr/compiler/0027-official-stack-third-party-route-a.md) の残課題。`src/codegen.rs` の `PG_ADAPTER_CLASS` を参照する処理を、[0016](../adr/compiler/0016-compile-time-decorators.md) の `describe()` による宣言と検証済みの呼び出し順に置き換える。

- [0024](../adr/compiler/0024-pg-datasource-lifecycle.md) と [common 0004](../adr/common/0004-io-stream-open-close.md) に、対象範囲、複数の provider の順序、途中失敗時の解放、既存アプリの移行方法を記録する。初版の候補はアプリ共有の provider に限定する。
- `examples/pg` と `examples/pg-http` を `@Lifecycle()` に移行する。明示宣言を優先し、旧 `PgAdapter` は 1 リリースだけ警告付きで従来動作を保つ。次のリリースで固定名処理を撤去する。
- **完了条件**は依存順に開始し、終了は逆順になること。途中失敗時は `App.run()` を呼ばず、開始済みのものだけを逆順に閉じる。アリーナ配置とスタック配置の両方で検証する。
- 続く PR で `sem/di.rs` の `inject_pg_externs` と IR の固定宣言を見直し、トランザクションの開始・終了に使う extern を `packages/naxus-db-orm/pg-ffi.nx` へ移す。[旧 PgConnection API](../adr/dbms/0001-postgresql-libpq-connect.md) の互換性は別に扱う。

### M4. 解析結果を共有し、naxus check を追加する

この作業は 1 の後から独立して進められる。`src/main.rs` の `compile_to_ll` と `src/codegen.rs` の `emit_module` が、それぞれ `resolve` と `check` を呼んでいる。

- [0004](../adr/compiler/0004-semantics-in-naxus-syntax.md) に沿って検証済みの結果を IR 生成へ渡し、コンパイル時の二重解析を解消する。`naxus check <main.nx>` を追加し、IR 出力なしで同じ検査を使う。`graph` は従来どおり型検査を省く。
- **完了条件**は同じ入力の意味解析エラーで `check` と `compile` の診断と終了コードが一致し、`!>` が重複せず、`check` がファイルを書き出さないこと。

### M5. CLI と LSP で同じ診断を出す

import 先の型エラー、デコレータの誤用、Interceptor の注入漏れ、DI と所有権の違反にファイル・行・列を付ける。[LSP](../adr/lsp/0001-diagnostics-from-naxus-syntax.md) は列を UTF-16 単位に変換する。日本語と絵文字を含む行でも CLI と同じ位置と重大度を示すことを確認する。

### M6. 型付き throw と Interceptor で業務エラーを扱う

Service は `throw new UserNotFound { userId: id };` のように具体的な所有可能な struct を送出する。通常の戻り型を維持し、M2 の伝播経路へ所有権を移す。Interceptor の `error(e: UserNotFound)` はエラーを借用し、HTTP では `HttpResponse`、CLI では終了コードを返す。

**完了条件**は rollback 後にメソッド → Controller → App の順で最も近い型一致の変換を 1 回だけ使い、エラーを 1 回だけ解放すること。未捕捉時は M2 の既定動作に従う。404 へ変換した直後も同じサーバーで正常な要求を処理できることを確認する。
