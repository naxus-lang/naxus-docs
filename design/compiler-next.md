# naxus-compiler の開発計画と実施結果

2026-12-16 時点で M17.6 まで実装・検証した。次の計画は [M18 のカスタムアロケータ](m18-handoff.md)。仕様の正本は各 ADR に置く。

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
| M14.5 | [直接分割 AOT とオブジェクト再利用](../adr/compiler/0058-split-aot.md) を開発用に採用。[一括 IR・AST の永続キャッシュ](../adr/compiler/0057-incremental-build.md) は実験機能として維持。 |
| M15 | [Naxus 製の部分構文解析器](../adr/compiler/0059-partial-self-hosting.md) と [List の連続格納](../adr/compiler/0060-contiguous-list-values.md) を実装。 |
| M15.5 | [並列コンパイル](../adr/compiler/0061-parallel-compilation.md) と [依存関係による配置](../adr/compiler/0062-compilation-unit-partitioning.md) を明示指定で比較できる。 |
| M16 | [値型の配置](../adr/compiler/0063-value-layout.md)を計算し、サイズ、境界、フィールド位置をコンパイル時に取得できる。C 互換配置と 16 バイトまでの整列指定を追加した。 |
| M17 | [明示的な参照と生ポインタ](../adr/compiler/0064-lexical-references.md) を追加。既存の暗黙借用を維持し、List の struct 行と配列要素を直接更新できる。 |
| M17.5 | [NLL と参照返却](../adr/compiler/0065-nll-reference-returns-and-views.md) を追加。最後の使用後に同じブロック内で所有元を変更できる。 |
| M17.6 | [view](../adr/compiler/0065-nll-reference-returns-and-views.md) を追加。参照・Slice・数値・真偽値をまとめて同期メソッドに渡せる。 |

## 再検証

`naxus-compiler` で以下を実行する。AOT テストは macOS の `xcrun clang` を使用する。

```sh
mise run check-examples
mise run aot-references
mise run check-borrows-generated
mise run bench-references
mise run check-layout
mise run check-layout-generated
mise run bench-layout
mise run check-determinism
mise run bench-compile
mise run check-incremental
mise run bench-incremental
mise run bench-incremental-scale
mise run check-split
mise run bench-split
mise run bench-split-runtime
mise run check-thinlto
mise run bench-thinlto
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

- M14.5 の `naxus-compiler#2b4257b` で通常 203 件、追加 4 件、LSP 27 件、AOT 16 タスクと一時 PostgreSQL の統合テストが成功した。34 例で IR の決定性、差分キャッシュの有無による一致、直接分割・外部分割の LLVM 検証を行った。代表例では一括版と分割版の標準出力・標準エラー・終了コードを比較し、ThinLTO を含めて編集時の再利用と破損時の復旧を確認した。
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

### M14.5 の実施結果

- `naxus check` は意味解析まで、`naxus compile` は既定で一括 LLVM IR を生成する。`--incremental` の出力は一括 IR とバイト単位で比較する。
- 実行ファイルは現行の `scripts/split_build.py` で生成する。開発時は直接 4 分割と `-O0`、リリース時は一括と `-O2` を推奨する。ThinLTO は任意、外部分割は比較用とする。分割時は LLVM による検証と一括版との実行結果の比較を行う。
- [将来の CLI 案](../adr/compiler/0058-split-aot.md#決定) にある `naxus build` の実装は別途計画する。

### M14.5 の計測結果

2026-12-15 に [差分ビルド](../adr/compiler/0057-incremental-build.md) のキャッシュを依存情報・AST・IR に分離した。以下は作業ツリーのリリース版で各条件を 1 回予備実行し、別プロセスで 11 回測った total の中央値（ms）。キャッシュの照合と保存を含み、プロセス起動・外部 LLVM ツールによる最適化・リンクは含まない。

#### 既存サンプル

`mise run bench-incremental` を実行した。初回は毎回キャッシュが空の状態、編集時は main.nx の run の戻り値を毎回異なる数値に変更した。

| 入力 | 通常 | 差分初回 | 変更なし | 1 ファイル編集 |
|---|---:|---:|---:|---:|
| compiler-mini | 1.401 | 2.017 | 0.505 | 1.884 |
| interceptors | 1.382 | 2.080 | 0.655 | 1.934 |
| cqrs-strict | 6.271 | 7.570 | 3.277 | 7.271 |

#### ファイル数とメソッドの処理量

`mise run bench-incremental-scale` で、App から各クラスに最大 4 個の子を注入し、全クラスの run を呼び出すツリーを生成した。各メソッドで 8 回加算する。末端の最後の 1 ファイルの数値だけを毎回変更し、通常と差分の実行順を交互に入れ替えた。その後、変更なしで再実行した。毎回 3 通りの IR がバイト単位で一致し、前回と IR が異なること、未変更の全ファイルの AST が再利用されたことを確認した。

| ファイル数（App 込み） | 通常 | 差分編集 | 変更なし | 旧 v1 での差分編集（別計測） |
|---|---:|---:|---:|---:|
| 100 | 5.319 | 6.009 | 2.618 | 6.235 |
| 500 | 26.075 | 27.766 | 13.336 | 29.953 |
| 1,000 | 53.022 | 57.093 | 27.015 | 61.905 |
| 5,000 | 286.837 | 309.625 | 143.994 | 340.443 |

同じ構成で `python3 scripts/bench-incremental-scale.py --steps 64` を実行し、各メソッドの加算を 64 回に増やした。

| ファイル数 | 通常 | 差分編集 | 変更なし |
|---|---:|---:|---:|
| 100 | 16.144 | 16.737 | 4.405 |
| 500 | 84.581 | 85.288 | 22.051 |
| 1,000 | 173.574 | 174.746 | 44.468 |
| 5,000 | 891.985 | 903.717 | 234.594 |

編集時は省けた処理時間が照合・復元・保存などの追加時間を上回る場合に差分が有利になる。今回の中央値では全条件で通常が速かった。5,000 ファイル・8 回加算では load が 172.320 ms から 94.589 ms に短縮した一方、lookup に 78.723 ms、cache_store に 21.184 ms かかった。工程別の中央値は独立に求めている。64 回加算では差が小さく、実行環境や入力の違いで順位が変わり得る。

変更なしでは全条件で差分が速い。ファイル数だけで切り替える閾値は設けず、明示指定を維持する。今回の測定は同じ末端を繰り返し編集した結果であり、異なるファイルを順に編集したときの AST ファイル数の増加や、DI 構成を変えたときのコストは別途評価する。

通常 203 件、追加 4 件（pg_handle_lifecycle を除く）、LSP 27 件が成功した。正常サンプル 34 本で LLVM 検証、再現性、差分と通常の出力一致を確認した。別途、型・DI・Interceptor・ジェネリック・ディレクトリ import の変更、破損したキャッシュからの復旧を検証した。

#### LLVM 分割 AOT の初回計測（外部分割）

2026-12-15 に [分割 AOT](../adr/compiler/0058-split-aot.md) を macOS arm64、LLVM 20.1.8、Apple clang 21.0.0 で試した。上記の 8 回加算の DI ツリーを使い、毎回同じ末端の数値を変えた。`mise run bench-split` の結果は、予備実行後 5 回の中央値（ms）。通常の `naxus compile` のプロセス起動からリンク完了までを測った。両方で AST・IR キャッシュを無効にし、事前に用意した同じランタイムのオブジェクトをリンクした。Python の起動、ツールの識別情報の取得、ランタイムのコンパイル、生成プログラムの実行時間は含まない。

| ファイル数 | -O0 一括 | -O0 分割編集 | -O2 一括 | -O2 分割編集 | -O2 分割変更なし |
|---|---:|---:|---:|---:|---:|
| 100 | 82.06 | 84.34 | 66.50 | 70.01 | 49.53 |
| 500 | 138.63 | 132.11 | 220.21 | 133.60 | 102.35 |
| 1,000 | 229.22 | 226.90 | 459.89 | 292.63 | 178.55 |
| 5,000 | 1,376.47 | 1,345.64 | 2,822.68 | 1,530.92 | 691.78 |

全規模で 1 件編集時は 4 単位中 3 単位、変更なしでは全単位のオブジェクトを再利用した。5,000 ファイルの -O2 ではオブジェクト生成工程が 2,422.14 ms から 843.62 ms に短縮し、分割に 285.86 ms を費やしても合計で約 46% 短縮した。100 ファイルでは分割の負担が上回った。分割によって LLVM の最適化範囲も変わるため、短縮幅には再利用と最適化範囲の両方が影響する。分割数の自動選択や既定化を判断するには、変更箇所を変えた測定と生成プログラムの性能比較が必要になる。

`check-split` で正常サンプル 34 本を各 4 分割して LLVM で検証した。bench、compiler-mini、generic-methods、enums、cqrs、io/fallback では一括版と分割版の標準出力、標準エラー、終了コードを -O0 と -O2 で照合した。オブジェクト破損時の再生成と構文解析器の失敗時の出力も確認した。

#### コード生成時の直接分割

同日、[直接分割](../adr/compiler/0058-split-aot.md) を追加して `mise run bench-split` で 3 方式を再計測した。条件は上記と同じで、末端の 1 ファイルを変更し、一括・外部分割・直接分割の実行順を交代した。下表はコンパイラ起動からリンク完了までの 5 回の中央値（ms）。両分割方式とも 4 単位中 3 単位のオブジェクトを再利用した。

| ファイル数 | -O0 一括 | -O0 外部 | -O0 直接 | -O2 一括 | -O2 外部 | -O2 直接 |
|---|---:|---:|---:|---:|---:|---:|
| 100 | 62.11 | 68.64 | 59.96 | 72.68 | 69.65 | 57.51 |
| 500 | 133.24 | 128.90 | 105.38 | 238.07 | 158.51 | 122.99 |
| 1,000 | 224.20 | 221.51 | 154.92 | 493.03 | 297.16 | 198.66 |
| 5,000 | 1,447.18 | 1,465.40 | 566.52 | 2,888.04 | 1,545.27 | 845.23 |

5,000 ファイル・-O2 の編集時は一括比で約 71%、外部分割比で約 45% 短縮した。外部分割にかかっていた 295.51 ms が不要になり、オブジェクトの生成・再利用も 851.54 ms から 434.37 ms に短縮した。単位の構成が異なるため、外部プロセスの省略だけで差を説明できない。直接分割の初回は 2,372.18 ms（単発）、変更なしは 394.46 ms（中央値）。変更なしでもすべての単位の IR を再生成する。

`mise exec -- python3 -B scripts/bench-split.py --sizes 1000 --edit-root --opt 2` で App の値を変更した場合も、一括 486.89 ms、外部分割 298.21 ms、直接分割 179.92 ms となった。いずれも生成した DI ツリー上の結果であり、生成プログラムの実行速度は次節で別に計測した。

正常サンプル 34 本で直接生成した全 136 単位を検証し、各組を LLVM で再結合した。一括版の IR は変更前の 34 本とバイト単位で一致した。前述の 6 例に object・json-list・compose を加え、3 方式の実行結果を両最適化条件で比較した。bench では 2・3・8 分割の出力の再現性も確認した。

#### 分割 AOT と生成プログラムの実行時間

2026-12-15 に macOS arm64 で `mise run bench-split-runtime` を実行した。単位は ms。分割数は 4。各条件で 1 回予備実行し、一括・外部分割・直接分割の順番を入れ替えながら各 12 回測った中央値を示す。C ランタイムは全条件で同じ -O2 のオブジェクトを使い、表の最適化条件は Naxus が生成した IR に適用した。

`App.run` のループ前後を単調時計で測り、コンパイル、リンク、プロセス起動、DI 初期化、結果表示は除いた。すべての実行で終了コードと集計値を確認した。各行の処理量は異なるため、同じ行の方式間で比較する。

| 入力 | -O0 一括 | -O0 外部 | -O0 直接 | -O2 一括 | -O2 外部 | -O2 直接 |
|---|---:|---:|---:|---:|---:|---:|
| compiler-mini | 35.812 | 36.620 | 35.509 | 30.090 | 29.733 | 29.240 |
| query-bus | 41.184 | 40.349 | 40.192 | 37.261 | 38.102 | 39.786 |
| bench | 125.190 | 100.671 | 121.563 | 22.602 | 21.230 | 21.233 |
| di-100 | 92.195 | 92.099 | 92.287 | 4.437 | 9.533 | 8.913 |
| di-1000 | 92.770 | 92.715 | 92.657 | 3.792 | 9.924 | 9.442 |
| di-5000 | 92.727 | 92.893 | 92.728 | 3.763 | 12.052 | 11.726 |

- compiler-mini は固定の式を 4 万回字句・構文解析し、構文木の文字数を集計した。query-bus は ID を交互に変えて 200 万回問い合わせ、戻り値の文字数を集計した。DB やネットワークは使わない。bench は初期値を変えながら 1〜10,000 の加算を 4,000 回繰り返した。
- DI ツリーでは全クラスにループごとに変化する引数を渡した。各ノードで 8 回加算し、全ノードの処理回数が合計 1,000 万回相当になるように反復した。-O0 では 3 方式の中央値の差が 0.2% 以内だった。-O2 で直接分割の所要時間は一括の約 2.01 倍、2.49 倍、3.12 倍となった。短いメソッドを繰り返し呼ぶ負荷であり、一般のアプリケーションで同じ倍率になるとは限らない。
- 1,000 クラスで Clang の `-O2 -S -emit-llvm` 出力を調べた。main から直接呼び出しを再帰的にたどり、各関数の定義を一度ずつ調べると、Service 各クラスの run を呼ぶ箇所は一括 51、外部分割 756、直接分割 673 だった。これは静的な呼び出し箇所数で、実行回数とは異なる。分割境界でインライン化などが制限されることと整合する。
- `mise exec -- python3 -B scripts/bench-split-runtime.py --opt 2 --runs 21 --sizes` で既存例だけを再測定した。直接分割の一括比は compiler-mini が +3.4%、query-bus が +2.5%、bench が −6.4%。compiler-mini の差の向きは初回と逆だった。小さい差の解釈には注意が必要である。

#### ThinLTO の計測結果

2026-12-15 に macOS arm64、Apple Clang 21.0.0 で `mise run bench-thinlto` を実行した。一括・直接 4 分割・直接 4 分割＋ThinLTO をすべて -O2 で再計測した。各方式に同じビルド済みの C ランタイムをリンクした。以下の 2 表ではそれぞれ前節と同じビルド用、実行用の入力を使っている。

末端 1 ファイルを編集した後のコンパイラ起動からリンク完了まで。単位は ms、5 回の中央値。リンク時間は ThinLTO 合計に含まれる。

| ファイル数 | 一括 | 直接 | 直接＋ThinLTO | うちリンク |
|---|---:|---:|---:|---:|
| 100 | 88.57 | 73.11 | 83.73 | 41.70 |
| 500 | 233.30 | 119.97 | 217.14 | 129.39 |
| 1,000 | 465.90 | 208.78 | 430.80 | 295.13 |
| 5,000 | 2,831.82 | 823.18 | 2,336.10 | 1,780.43 |

5,000 ファイルの ThinLTO は一括より約 17.5% 短く、直接分割の約 2.84 倍かかった。変更なしの ThinLTO は 439.58 ms、うちリンクは 52.03 ms。1 ファイル編集時は全規模で 4 単位中 3 単位のビットコードを再利用した。別途 100・1,000 ファイルの入力で末端の値を 2 回変えたところ、毎回リンカーの機械語キャッシュに新しいキーが 4 件増えた。同一入力の再実行では増えなかった。

生成プログラム内の処理時間。単位は ms、12 回の中央値。最後の列は一括に対する ThinLTO の所要時間の増減率。

| 入力 | 一括 | 直接 | 直接＋ThinLTO | 一括比 |
|---|---:|---:|---:|---:|
| compiler-mini | 31.599 | 33.452 | 30.736 | −2.7% |
| query-bus | 41.212 | 41.177 | 40.986 | −0.5% |
| bench | 23.294 | 21.715 | 23.396 | +0.4% |
| di-100 | 4.601 | 9.481 | 4.659 | +1.3% |
| di-1000 | 3.909 | 9.908 | 4.069 | +4.1% |
| di-5000 | 3.881 | 12.235 | 4.029 | +3.8% |

すべての集計値は期待値と一致した。小さなメソッドを反復する DI ツリーで、直接分割時の実行時間の増加が ThinLTO で一括比 1〜4% 程度に収まった。今回の合成負荷と既存例だけで優劣を一般化せず、編集の待ち時間を優先するときは直接分割、実行性能を優先するときは一括を基準とする。ThinLTO は両者の折衷案として明示的に選べる。次の比較候補は頻繁に呼び合うクラスを同じ単位に集める方法。

### M15 の検証

2026-12-16、macOS arm64。check-self-hosting-generated の固定 122 件と生成 1,000 件（seed 1500、正常 568、異常 554）の全件で Rust と一致。ASan と確保数の検査で live=0。Lexer の識別子判定やキーワード分類など 6 メソッドと ParseSession の rightMinimum、precedence を実装から取り出し class 内で解析した。クラス全体や import の自己解析は未対応。整数の範囲外、非 ASCII の識別子、浮動小数点数、for などは比較対象外。

bench-self-hosting、Clang -O2、各入力 100 回の字句・構文解析と解放、予備 1 回後 7 回の中央値（ms）。読込とダンプは除外。Naxus の各方式でトークン数とノード数の合計を照合した。混合は識別子とリテラルのみ、全文字列は記号も保持し、双方ともトークンは個別確保。Rust は release の parse_source_file を同じ入力で実行した参考値で、対応文法・数値変換・AST の内容が違うため言語の速度比較には使えない。

| 入力 | 範囲・連続 | 範囲・個別 | 混合 | 全文字列 | Rust 参考 |
|---|---:|---:|---:|---:|---:|
| Calculator | 0.349 | 0.510 | 0.863 | 0.855 | 0.487 |
| 4096 文字の識別子 | 1.657 | 1.548 | 1.790 | 1.790 | 0.946 |
| 括弧 64 段 | 0.417 | 0.584 | 1.113 | 1.194 | 0.732 |
| 100 メソッド | 8.503 | 13.336 | 79.970 | 99.396 | 10.729 |

100 メソッドで範囲・連続の最大 RSS 中央値は 2,277,376 bytes、範囲・個別は 2,146,304 bytes。時間が短くなってもピークは増えた。長い識別子単体では連続配置に優位性は見られなかった。現行の object に位置だけを置き、呼び出し側で所有する List を引数に渡すことで安全な参照や再帰型の追加は不要だった。汎用的な改善候補は識別子の Unicode 分類、文字列の借用ビュー、容量予約、所有フィールドの取り出し。

### M15.5 の検証

macOS arm64、release コンパイラ、直接 4 分割、-O2。bench-parallel は各メソッドが 8 回加算する合成 DI ツリーに対して空のオブジェクトキャッシュから順に変更し、各回で実行結果を検査する。最初のファイル生成と C ランタイムの事前ビルドは除外。計測用の Clang time trace を有効にしてコンパイラの起動からリンク終了までを測った。下表は 5,000 ファイル、3 回の中央値（ms）。各条件の実行順を巡回した。一部は他の検証と同時に走っており、小差の順位や M14.5 との絶対値比較には使わない。

| 配置 | 解析並列度 | Clang 並列度 | 初回 | 変更なし | 末端 | ルート直下 | 引数追加と呼出元修正 |
|---|---:|---:|---:|---:|---:|---:|---:|
| hash | 1 | 1 | 3158.83 | 420.19 | 1036.14 | 1042.46 | 1803.83 |
| hash | 1 | 4 | 1278.00 | 420.97 | 1038.48 | 1051.20 | 1198.29 |
| hash | 4 | 4 | 1255.97 | 336.14 | 959.79 | 967.10 | 1112.01 |
| di | 4 | 4 | 1093.76 | 331.27 | 855.72 | 872.03 | 1077.95 |
| calls | 4 | 4 | 1117.63 | 324.69 | 870.99 | 879.66 | 1093.42 |

DI 順の初回は load 146.81、resolve 26.73、check 25.30、emit 73.37、write 1.48 ms。読込・字句・構文の累積は 117.88 / 21.59 / 36.19 ms。オブジェクト処理の経過時間は 777.56 ms、Clang の最適化・機械語生成の累積は 830.47 / 1431.17 ms、リンクは 27.79 ms。並列のため累積は経過時間を上回り得る。単位の再利用数は表の順に 0、4、3、3、2。末端編集では Clang を並列にしても再生成対象は 1 個だけだった。

- 1,000 ファイルに全末端から呼ぶ Shared を 1 つ追加した --shared では DI 順・各 4 並列で本体編集 238.60 ms、引数追加と全呼出元修正 310.28 ms。再利用は 3/4 と 1/4。
- --scale、1,000 ファイル、-O0、DI 順では分割数 / 並列度が 4/4、8/8、16/8、32/8 の順で初回 222.70、178.77、188.09、286.87 ms、末端編集 144.34、123.21、157.90、157.59 ms。分割を増やすだけでは短縮しない。
- --large、10,000 ファイル、DI 順・各 4 並列の動作確認は 1 回。初回 4011.63 ms、変更なし 704.57 ms、末端編集 1849.27 ms。統計比較には含めない。
- bench-build-memory.py は 5,000 ファイル、DI 順、初回ビルドでプロセスグループの合計 RSS を観測した。並列度 1、4、8 で 202.4、603.8、616.3 MiB（83、43、44 標本）。共有ページの重複と瞬間ピークの見落としがあり得る。
- bench-runtime-cache.py は examples/bench の変更なし、予備 1 回後 9 回の中央値。runtime/naxus_rt.c の再利用で -O0 は 51.57 → 46.19 ms、-O2 は 112.48 → 45.30 ms。プリプロセスは毎回必要。外部入力を完全に追跡できないためリンク省略は保留した。

#### 生成プログラム内の処理時間

bench-graphs の -O2、予備 1 回後 9 回の中央値（ms）。各ケースで同じ集計値を確認。DI ツリーは M14.5 と同じ反復処理。今回のツリーでは各子を 1 回ずつ呼ぶため di と calls は同じ配置になる。

| 入力 | 一括 | hash | di | calls | hash＋ThinLTO |
|---|---:|---:|---:|---:|---:|
| 固定式 compiler-mini | 30.916 | 30.846 | 31.205 | 31.548 | 30.620 |
| query-bus | 39.751 | 41.402 | 40.295 | 39.704 | 39.398 |
| bench | 22.646 | 21.224 | 21.253 | 21.239 | 22.634 |
| DI 1,000 | 3.940 | 10.050 | 4.018 | 4.016 | 4.139 |
| DI 5,000 | 4.062 | 12.425 | 4.050 | 3.959 | 4.134 |

小さいメソッドの反復では DI 順で一括に近づいたが、全例で改善する根拠はない。開発時の既定は hash、4 分割、-O0、逐次。リリースは一括 -O2 を維持する。check-parallel では正常 35 例と異常 1 例で並列度を変えた IR・診断を照合した。一時 PostgreSQL の記事機能は回帰検証に使用し、合成ベンチには含めていない。

### M16 の検証

macOS arm64 でコンパイラ 208 件成功、既定除外 5 件、LSP 28 件成功。正常サンプル 36 本、異常系 1 本の診断、IR の再現性、差分キャッシュ、直接分割・外部分割、ThinLTO、並列度変更、セルフホスティング 1,122 件の一致を確認した。配列、enum、object、所有権と返却、I/O、専用の一時 PostgreSQL を用いた記事処理と rollback も再検証した。

- `target/debug/naxus layout examples/layout/main.nx` で Vector のサイズと境界はともに 16、Row はサイズ 48、境界 16、各位置は 0、16、32 になる。ジェネリックな問い合わせ、List の拡張・pop と長さ 0 の配列だけを持つ struct の追加を実行した。
- `mise run check-layout-generated` は固定シードで 1,000 型を生成し、共有の配置表、LLVM の GEP による位置、C の sizeof・_Alignof・offsetof の 6,390 項目を照合した。16 バイト境界の所有値を含む JSON・enum の成功と失敗も検査し、未解放は 0 件。Linux の i686、x86_64、AArch64 は代表型の Clang 静的検査のみ。32 ビットは計算テストの範囲で、ランタイムの実行は未検証。

#### コンパイルと解析器の実行

35afd5b の release バイナリを別名で保存し、`python3 -B scripts/bench-layout.py --before <旧バイナリ>` で新旧の順を交互に変えて計測した。初回を除く 11 回の中央値。コンパイラ内部の合計時間であり、Clang の最適化やリンクは含まない。

| ソース | M15.5 | M16 |
|---|---:|---:|
| compiler-mini/self | 5.855 ms | 5.751 ms |
| cqrs-strict | 6.137 ms | 6.153 ms |
| 合成 DI ツリー 5,000 ファイル | 239.803 ms | 244.699 ms |

`python3 -B scripts/bench-self-hosting.py --before <旧バイナリ> <旧naxus_list.c>` で旧版の C 実装と組み合わせ、同じ入力で実行順を交代した。100 メソッドを 100 回解析する時間は旧版 8.865 ms、新版 8.805 ms。プロセスのピーク RSS の中央値は 2,260,992 から 2,293,760 バイトに増えた。Token は 24 バイト、Node は 32 バイトのまま。計測中の負荷によっても差が出るため、コンパイルや実行の一律の高速化は判断できない。

#### 宣言順による容量と実行時間の差

`mise run bench-layout` の Particle は boolean、int、i32、u8 を保持する。生成したプログラムを -O2 で実行し、List に 100 万件追加して全件を読み出し、合計を照合した。両方とも M16 でコンパイルした。初回を除く 11 回の中央値。

| 宣言順 | 要素間隔 | 最終要素領域 | 追加 | 走査 | 返却と解放 |
|---|---:|---:|---:|---:|---:|
| boolean、int、i32、u8 | 24 B | 24 MiB | 8.408 ms | 2.344 ms | 0.002 ms |
| int、i32、boolean、u8 | 16 B | 16 MiB | 6.806 ms | 1.400 ms | 0.002 ms |

最終要素領域は確保容量 1,048,576 要素に間隔を乗じた値。管理領域と拡張中の旧領域は除く。フィールド順は手動で変更した。自動並べ替え、enum タグや AST の ID の縮小は導入していない。packed は M17 の参照規則、16 バイトを超える整列は M18 の確保方法、C 関数の値渡しは M19 で検討する。

### M17 の検証

[ADR 0064](../adr/compiler/0064-lexical-references.md) の初版を macOS arm64 で検証した。コンパイラは 211 件成功、既定除外 5 件、LSP は 30 件成功。安全な参照はブロックまたは同期呼び出しの間だけ有効とし、LLVM の ptr に変換する。通常の引数と添字は従来の動作を維持する。Linux・32 ビットの実行検証は今回行っていない。

- 正常サンプル 37 本の IR、既存の異常サンプル、決定性、差分キャッシュ、直接・外部分割、ThinLTO、並列度を検証。M16 の 1,000 型・6,390 項目も一致した。
- `mise run aot-references` は連続格納と個別確保、所有文字列を含む入れ子の行、ジェネリックメソッド、配列、ポインタの型変換、範囲外の BoundsError と解放を検証する。生成 IR に sanitize_address を指定し、C とともに Clang の ASan・UBSan オプションで -O0、-O2 を実行した。追跡した確保の残りは各 0 件。UBSan による C 側の検査は手書きの LLVM IR 全体の未定義動作を網羅しない。
- `mise run check-borrows-generated` は異なる借用順、親子フィールド、配列の定数・変数添字、同一 List の別名、後続の引数による変更、unsafe 外の間接操作など 97 件を check と compile の両方で拒否する。
- compiler-mini/self は単項の * を Unary として扱う。従来の `1 + * b` は構文上有効になった。型検査は別で行う。オペランドのない異常例も追加し、正常 572 件・異常 554 件が Rust と一致した。参照型を含む全言語の自己ホストは対象外。
- 所有権、返却、配列、enum、object、decimal、ジェネリクス、Interceptor、CQRS、compiler-mini、I/O の AOT テストを実行した。一時 PostgreSQL だけを使う aot-pg-isolated で記事の往復、権限分離、識別子、CLI・HTTP の rollback を確認した。

#### コンパイラ内部の処理時間

M16 の release バイナリ（798dcc7）を保存し、M17 開発版と同じ入力で `python3 -B scripts/bench-layout.py --before <旧バイナリ>` を実行。順序を交互に変え、初回を除く 11 回の中央値を記録した。check は借用検査を含む意味解析全体。合計には外部 LLVM の最適化・リンクを含めない。

| 入力 | M16 check | M17 check | M16 合計 | M17 合計 |
|---|---:|---:|---:|---:|
| compiler-mini/self | 0.853 ms | 0.885 ms | 5.446 ms | 5.554 ms |
| cqrs-strict | 0.384 ms | 0.393 ms | 6.458 ms | 6.435 ms |
| 合成 DI 5,000 ファイル | 10.232 ms | 10.798 ms | 205.657 ms | 206.228 ms |

#### 生成プログラムの実行

`mise run bench-references` は同じ M17 コンパイラと一括 -O2 で従来の値取得・置換と参照版を比較する。初期データ構築後に計測し、各回の合計値を照合した。順序を交互に変え、初回を除く 11 回の中央値。RSS は初期化を含むプロセスのピーク。

| 処理 | 値版 | 参照版 | 値版 RSS (B) | 参照版 RSS (B) |
|---|---:|---:|---:|---:|
| ECS 100 万行の更新と合計 | 36.521 ms | 2.482 ms | 34,750,464 | 34,717,696 |
| 256 B の行を 10 万件読み、メソッドで先頭の int を取得 | 0.678 ms | 0.721 ms | 61,046,784 | 61,046,784 |
| 文字列付きの行を 10 万件読み、同じ int を取得 | 1.698 ms | 0.154 ms | 7,487,488 | 7,487,488 |

ECS は取り出しと置換を直接更新に変更した。文字列付きの行では利用しない文字列の複製を省いた。大きな行の読み取りでは参照版の方が遅く、サイズだけで参照を推奨できない。ピーク RSS の明確な削減も確認できない。

`mise run bench-self-hosting` の reference は expect で Token を借り、通常版の range と比較する。100 メソッドを 100 回解析した 7 回の中央値は 8.752 → 8.716 ms、ピーク RSS は 2,277,376 → 2,293,760 B。長い識別子の例では 1.504 → 1.538 ms。既存の単一フィールド読み取りも行全体の複製を省略するため、参照化による一貫した改善は確認できない。

### M17.5・M17.6 の検証

[ADR 0065](../adr/compiler/0065-nll-reference-returns-and-views.md) の実装を macOS arm64 で検証した。上記 M17 初版から、明示的な借用の終了位置、参照返却、view への保存の規則を更新した。Linux と 32 ビットでは未検証。

- コンパイラは `mise exec -- cargo test --workspace --locked` で 214 件成功、既定除外 5 件。LSP は 31 件成功。分岐での早期 return、ループの次の反復、返却候補の保護、view のフィールド補完と所有型への保存禁止を含む。
- `mise run aot-references` で参照返却、ジェネリックメソッド、配列、List の両格納方式、view の読み出し、最後の使用後の変更を実行。例外・解放も含め -O0 と -O2 で ASan・UBSan を使い、追跡した未解放は各 0 件。拒否例 115 件は check と compile の両方で診断した。
- 正常例 38 本の LLVM 検証、決定性、差分ビルド、外部・直接分割、ThinLTO、並列ビルドを確認した。compiler-mini/self の正常 572 件と異常 554 件、1,000 型の配置 6,390 項目も一致。配列、compiler-mini、I/O の AOT 検証と、一時 PostgreSQL での記事の往復、権限分離、CLI・HTTP の rollback が成功した。
- 変更直前の M17 開発版と今回の release バイナリで、既存の正常例 37 本の LLVM IR はバイト単位で一致した。新規の examples/views は 5、19、8 を順に出力する。PositionView の LLVM 型は `{ ptr, ptr, { ptr, i64 }, i64 }` で、最適化前のスタック領域はこの環境で 40 バイト。新機能を使ったプログラムの一般的な高速化は確認していない。

#### コンパイル時間とピークメモリ

`python3 -B scripts/bench-layout.py --before <M17 開発版>` で二つの release バイナリを交互に実行。初回を除く 11 回の中央値。単位は µs。合計は IR 出力までで外部 LLVM の最適化・リンクを含まない。

| 入力 | M17 check | M17.6 check | M17 合計 | M17.6 合計 |
|---|---:|---:|---:|---:|
| compiler-mini/self | 861 | 956 | 5,436 | 5,558 |
| cqrs-strict | 377 | 386 | 5,964 | 6,108 |
| DI 5,000 クラス | 10,607 | 10,814 | 197,825 | 199,341 |

合計の中央値は約 0.8〜2.4% 増加した。別の測定で同じ順序と回数を使い、各コンパイラプロセスの最大 RSS を macOS の wait4 から取得した。中央値は references で 4,407,296 → 4,505,600 バイト、compiler-mini/self で 7,782,400 → 7,733,248 バイト、cqrs-strict で 6,848,512 → 6,832,128 バイト。小さな差の再現性や多数の借用を保持する巨大メソッドでの負荷は未確認。

#### 明示的なライフタイム記法の判断

2 行の List と検索キーを参照引数に取り、キーに応じて行を選ぶ小例を比較した。行の参照を返すと、利用前のキー変更は現在の保守的な規則で拒否された。添字を返す版はキーを変更してから元の行を読み出せた。ただし削除や並べ替えの後にも同じ行を指す保証はない。compiler-mini/self でもトークンは開始・終了位置、構文木はノード ID で管理している。

M18 では明示的なライフタイム記法の導入を前提にしない。寿命の異なる領域が必要な場合は、所有境界、スコープ、ID と世代管理、借用元の推論を先に比較する。既存の方法で安全性・性能・使いやすさを満たせない具体例を確認してから言語拡張を検討する。

## 今後の計画（M18〜M21）

[性能とバックエンドの方針](../adr/common/0005-performance-and-backends.md) に従い、当面は LLVM を継続する。独自 IR の導入と LLVM の置き換えは別々に判断する。今後は実アプリでの編集時の再配置とメモリ使用量を比較する。意味解析の差分化、Rust の red-green 方式による変更の伝播判定、コンパイラの常駐化、独自 IR は計測結果に応じて検討する。

各段階で RealWorld の記事機能と Naxus 製の字句解析器・構文解析器を併走させる。前者では作成・参照・更新と失敗時の整合性、後者では入力とトークン列・構文木・エラー位置の対応を確認する。初期は小さな入力を固定し、各機能の完成に合わせて対象を増やす。VSA は構成の基本とし、CQRS の採否は機能ごとに決める。

| 段階 | 実装する項目 | 確認する境界 |
|---|---|---|
| M18 | [カスタムアロケータの設計・引き継ぎ](m18-handoff.md) | アリーナとプール、借用中の再利用防止、整列、確保失敗時の処理 |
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
