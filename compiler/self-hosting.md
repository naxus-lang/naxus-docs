# セルフホスティング

`naxus-compiler/naxus-compiler/` の Naxus 製コンパイラは macOS arm64 で自己ビルドできます。Debug と Release のそれぞれで Stage 2・3 の LLVM IR、オブジェクト、実行ファイルがバイト単位で一致しました。公開 SDK は Rust 版です。開発 SDK では Naxus 製 CLI と同じ解析器を LSP からも呼び出せます。

## 依存先を含めた構文の照合

`mise run check-self-hosting` は Rust の `syntax-dump --sources` で次の入口から相対 import と公式パッケージをたどります。同じ実体は一度だけ読み、各ファイルを個別に Naxus 製パーサーへ渡します。

| 入口 | 到達ファイル数 |
|---|---:|
| `examples/compiler-mini/self/src/main.nx` | 27（本体 10、DI 2、I/O 15） |
| `naxus-compiler/src/main.nx` | 92 |
| 重複を除いた全体 | 93 |

両方の入口で同じ字句・構文解析の実装を使います。字句は EOF までの種類と Unicode スカラー位置、構文木は子の順序、固定長配列の長さ、末尾カンマのある初期化子、外部型の属性と関数の引数・戻り型も比較します。字句専用の Debug と、構文木の Debug・Release・AddressSanitizer で全件が一致しました。Naxus 版ドライバーも依存の逆引き、DI の検査、未定義変数の異常終了で AddressSanitizer と確保数の検査を通過しました。

`mise run check-self-hosting-generated` は Alpha（`1991c10`）の固定入力 10 件と生成例 1,000 件を追加します。検証環境は macOS arm64、LLVM 20.1.8 です。

## 検証する境界

`mise run check-bootstrap` は Rust 版で Naxus 版を Debug・Release ビルドし、両方で次を検証します。

| 機能 | 実装と確認方法 |
|---|---|
| 読み込み | `mise run structure -- load --package naxus-self`。正規化したファイル単位で ID を割り当て、名前・記述パス・参照位置と解決先の宣言を保持します。逆引きした 338 件を Rust の import と比較します。 |
| 診断 | 欠落、読み込み中の循環、宣言名の重複、ファイル名と型名の不一致を拒否します。読み込み済みの同一ファイルへの別経路は許可します。 |
| 型検査と DI | `di` で注入先と戻り型の検査を確認できます。多段のコンストラクター注入と、状態を持たないクラスの呼び出しを扱います。未定義の `unknown` は 1 行 28 列で終了コード 1、新規 IR なしです。 |
| LLVM | `llvm` で生成処理を確認できます。`llvm-as` で検証し、Clang の O0・O2 で実行します。`7.0` は終了コード 7、`2.0 + 3.0` は 5、`examples/main.nx` は `naxus` を出力して 0 です。 |

開発用 CLI は `sources`、`imports`、`check`、`compile` に入口と packages ディレクトリを渡します。`compile` には新規 IR の出力先も指定します。[実行引数とパス](../packages/process.md)を使用します。解析結果の永続化や外部パッケージの解決は未実装です。[型名の一意性](../adr/compiler/0085-build-and-packages.md#型名の一意性)は現行 Rust 版と同じ到達範囲で検査します。

## 検査とコード生成の対応範囲

`mise run structure -- <機能> --package naxus-self` で検査と試験の場所を確認できます。実行例は Rust 版と Naxus 版の Debug・Release で照合します。単体の IR 試験では外部から組み立てとリンクを行い、世代間試験では Naxus 製ドライバーの `build` を使います。

| 機能 | 検証済みの範囲 |
|---|---|
| `values` | 整数演算、double の四則演算と比較、int・double の条件式、Unicode スカラー単位の文字列操作、分岐、for、enum、整数・double・真偽値・enum・文字列・固定長バイト配列を持つ struct、int・u8 の固定長配列、List の追加・長さ・添字・構造体の置換。現段階の配列は 65,536 要素までです。固定長配列の添字は整数定数、固定長配列の長さとそれらの算術式を検査し、負の値と長さ以上の値を拒否します。 |
| `ownership` | 同じメソッドの最上位での List のローカル変数間の所有権移動、ローカル List と object の返却、受け手および引数の借用、所有する List の object への移動、再帰、例外時の解放。移動後の参照、非公開フィールドへの外部アクセス、ハンドルの持ち出しを拒否します。 |
| `di` | 通常のクラスのコンストラクタで、アプリ共有から子スコープへの依存と異なる子スコープ間の依存を検査します。App の補助メソッドと注入先のメソッドは、引数の個数と型が一致するものを選びます。末尾の return 式から int・double・boolean・string の戻り型を推論できます。再帰呼び出しや推論が済んでいないメソッドの呼び出しには戻り型の明示が必要です。`@UseInterceptor` は例外型に応じて `Errors.error` を選びます。網羅的な match で `ChunkRead.Data` と `LineRead.Line` の値を取り出せます。値付きバリアントは enum ごとに一つ、型は `ByteChunk` または string に限定しています。 |
| `llvm` | ループ前の領域確保、分岐、実行時の境界検査、ネイティブ呼び出し、正常・異常終了時の解放。公式 `Files` のテキスト・バイト列の読み書きとディレクトリ操作を扱います。 |
| `bootstrap` | `NativeBuild` が処理をまとめ、`SdkResolver` が SDK のパスを解決し、`LlvmBackend` が最適化レベルを検査してオブジェクトを生成します。`ClangLinker` がランタイム入力を選びます。`runtime/naxus_bootstrap.c` は指定された共有ライブラリの呼び出しと Apple clang の起動を担当します。 |

文字列を含む構造体はローカルへの保存と List への追加・置換時に[値をコピー](../adr/compiler/0043-collection-value-copy.md)し、確保途中の失敗時とリスト破棄時に[所有する領域を解放](../adr/compiler/0032-lexical-ownership-and-cleanup.md)します。文字列を含む構造体をメソッドから返す際は、呼び出し元が用意した領域に文字列を複製してから呼び出し先のローカル変数を解放します。任意の借用期間を検証する機能は未実装です。

### 参照・並行処理・アプリケーション

Naxus 版で次の組み合わせを検証しています。言語機能ごとに Rust 版の全入力を受理できる段階には達していません。

| 項目 | 検証している例 |
|---|---|
| 値とメモリ | decimal の演算・丸め・比較、文字列キーの Map、構造体の JSON 配列、配置とフィールド位置、Arena・Pool、参照・可変参照・view、C ABI の構造体とハンドル |
| 並行処理 | 整数と真偽値の Atomic、スレッドのスコープ、所有権移動、Mutex、Channel、並列集計、Task の待機と合流、ストリームの購読 |
| サービス | スコープ付き DI、インターセプター、ルート引数、HTTP・WebSocket・SSE、PostgreSQL の読み書き、CQRS の射影とトランザクション |

サービス用の入口では、`semantic/application/` がプロバイダー、ルート、呼び出すメソッド、SQL の列を解決します。`codegen/llvm/application-emitter.nx` が LLVM IR を生成し、`native/linker/clang-linker.nx` が必要なランタイムを選びます。リクエスト中の資源管理、通信、接続の管理には C ランタイムを使います。現在はポートをリテラルで指定する構成と、対応する型・プロバイダーの組み合わせに限ります。参照の生存範囲、非同期処理、例外伝播の全パターンは未検証です。

### ハンドルを所有する object の返却

`Files.openRead` のように、メソッド内で新規作成したローカル object を末尾で返せます。`FileReader` は `NativeHandle<IoFile>` を所有し、注入された `IoStatus` を保持します。返却前の例外では生成側がハンドルを解放します。返却に成功すると呼び出し側が解放を引き継ぎます。途中の return や List フィールドを持つ object の返却には未対応です。

### 実行結果の確認

- `scripts/bootstrap/test-values.py` がパーサーの `Token` と `Node` を直接使います。12 要素の走査結果は 78、順序に依存する計算は終了コード 243、フィールドの指定順を変えたノードの走査は 8 です。配列の範囲外は定数なら生成前に拒否し、変数なら実行時に検出します。
- `scripts/bootstrap/test-records.py` は本体の `Declaration`、`ImportEdge`、`SourceGraph` を使用します。リストの拡張、同一リストからの追加、参照の逆引き、各メモリ確保を順番に失敗させたときの解放を検査します。
- `scripts/bootstrap/test-effects.py` が公式の `Process.args()`、多段 DI、オーバーロード、`IoStatus` の正常系と `IoError` の操作名・パス、文字列リストとファイルの読み込みを確認します。再帰中の例外は変更した phase と offset を保持し、ハンドラーの戻り値の変更も終了コードに反映します。日本語の読み込み、ファイル欠落、短い読み取りを検証します。
- 同スクリプトの `check_returned` は公式の `Files` を直接 import します。明示的な close、移動後の自動解放、ファイル欠落、アクセス拒否、close 失敗、2 件目の open 失敗を検証し、移動元の再使用を拒否します。`check_copy` は `examples/io` を使い、0・1・4,095・4,096・4,097・8,451 バイトで読み書きを照合します。`check_directory` はファイル作成・置換、日本語名と種類の取得を検証します。
- 生成アプリの検査用ビルドで AddressSanitizer と確保数の検査を行い、ファイル試験では記述子の残数も確認します。計測用の関数置換から LLVM の文字列定数を除外します。

## 自己ビルドと再現性

`mise run check-bootstrap-stages` は macOS arm64 で動きます。[世代間の比較](../adr/compiler/0084-compiler-bootstrap.md#世代間の比較)の手順は [naxus-bootstrap](../.agents/skills/naxus-bootstrap/SKILL.md) にまとめています。

1. 現行 Rust 版（Stage 0）から Release の Stage 1 を作ります。入力は一時ディレクトリに複製し、SDK には公式パッケージ、C ランタイム、`lib/libnaxus_llvm.dylib` を配置します。
2. macOS の sandbox-exec で元のリポジトリの読み取りと Rust ツールの起動を拒否し、PATH をシステムのディレクトリに限定します。Stage 1 で Stage 2 を、Stage 2 で Stage 3 を作ります。
3. 開発用の `naxus build <入口> <SDK ルート> <新規ディレクトリ> [--release]` は `main.ll`、`main.o`、`naxus` を生成します。[SDK の LLVM](../adr/compiler/0079-sdk-llvm.md) 20.1.8 を検査し、Debug は O0、Release は O2 を指定します。最終リンクには Apple clang と `-Wl,-reproducible` を使います。失敗時は途中の生成物が残る場合があります。
4. プロファイルごとに 3 種類のファイルを無加工で比較します。両世代で文字列出力、未定義変数の診断、出力先の再使用拒否、バイナリコピー、Kv の更新・取得・削除、JSON 配列の実行、HTTP アプリのリンクも確認します。表示された一時ディレクトリの `report.json` が入力・生成物のハッシュ、ツール、引数、終了状態、出力を保持します。

## 数値と配列の対応範囲

- int・i64、u8・i32・u32・u64 の整数変換、ビット演算、シフト、f32 の四則演算と double との変換に対応します。式中で隣接する角括弧だけをシフトとして扱い、型引数の閉じ括弧は個別に読みます。右シフトは符号の有無で命令を選び、動的なシフト幅は変換前に検査します。固定幅整数の除算・剰余、浮動小数点から整数への変換は未対応です。
- int と u8 の空でない配列リテラル、Slice&lt;u8&gt; の長さと読み取り、固定長バイト配列の返却を扱います。返却先のバッファは呼び出し元に確保します。

## 分割代入とジェネリクス

配列と匿名オブジェクトのリテラルを分割代入できます。右辺を記述順に評価してから変数を束縛します。配列では要素数を照合し、匿名オブジェクトでは指定された名前のフィールドを選びます。

型引数が 1 つの構造体は、使用する型ごとにレイアウトを作ります。型引数にはスカラーまたはスカラーのみを持つ構造体を指定できます。文字列の所有権を伴う入れ子には未対応です。

`App.run()` から呼ぶジェネリックメソッドでは、型引数を明示するか、スカラー値や読み取り専用の `Slice<u8>`・`Slice<int>` から推論します。型引数は 1 つで、スカラーを返す式と、その前に置く早期 return の if 文 1 つを扱います。呼び出し元のローカル変数を隠して式を検査し、具体的な型でオーバーロードを解決します。ジェネリックメソッド本体から別のジェネリックメソッドを呼ぶ処理や、注入したサービスでのジェネリックメソッドには未対応です。

## Kv と文字列の返却

`Kv.set`、`Kv.get`、`Kv.del` を使う場合に `naxus_kv.c` をリンクします。`get` で受け取った文字列はその場で複製するため、同じキーの更新・削除後も取得時の値を参照できます。`App.run()` が文字列を返す場合は、解放前にその値を出力して終了コード 0 を返します。内部リンク関数に Kv 用の引数を追加したため、自己ビルドには同じ版の `runtime/naxus_bootstrap.c` を使います。

## Rust 版との互換性調査

compiler 直下で `mise run survey-compat -- /tmp/naxus-compat.json` を実行します。Rust 版と Naxus 版の Debug・Release に共通入力を渡し、受理・拒否、診断の位置と順序、LLVM IR の検証結果を記録します。実行対象を明示したケースでは、終了状態、標準出力・標準エラー、作業ディレクトリの内容も照合し、Debug で AddressSanitizer と解放数を検査します。

範囲外の定数添字、型注釈の不一致、ローカル変数の重複、移動後の参照、未対応の組み込みメソッドなどは、指定した入力で Rust 版と診断の文面・位置・順序が一致することを回帰条件にしています。実行対象には `examples/bench`、`examples/struct`、`examples/enums`、`examples/cqrs-basic`、`examples/compiler-mini/self` も含みます。パーサーのサンプルは同じ input.nx を読み、トークンと構文木の出力を比較します。

SDK の CI でも通常の調査を実行します。通常の調査は誤受理、実行差分、異常終了と指定した回帰を失敗扱いにします。`--strict` を加えると過剰拒否や診断差分も失敗になります。コンパイルだけの一致と実行までの一致は分けて集計します。

### 通信とデータベースの実行試験

互換性調査のうち、外部 C 実装を使う FFI の例はサンプルの C ファイルを別途リンクして実行します。通信・データベースを使う 10 件は IR 検証までを調査対象にし、実行は `mise run check-bootstrap-applications` に分けています。

この試験は macOS arm64、Homebrew の libpq・OpenSSL 3、PATH 上の PostgreSQL ツールを使います。一時コピー上でループバック用のポートと接続先を設定し、専用の Unix ソケットだけで待ち受ける PostgreSQL を作成します。Naxus 版の Debug・Release で HTTP の応答、WebSocket、SSE、接続再利用時の初期化、同一トランザクション内の接続、コミット・ロールバック、JSON Lines の再読込を検証します。試験終了時に専用の PostgreSQL を停止します。

## 開発用 CLI の検証

開発 SDK の `bin/naxus` は Release の Stage 3 です。従来の自己ビルド用引数を維持し、プロジェクト用の入口を追加しました。`naxus new` で通常または HTTP のプロジェクトを作り、`check`、`build`、`run`、`clean` を試せます。`graph` はコンストラクタからたどる依存と配置の見積もり、`layout` は対応する具体型のサイズ・境界とフィールドの位置を表示します。

| 項目 | 検証内容 |
|---|---|
| 設定 | `naxus.toml` の入口、パス別名、依存名の衝突、共通設定とプロファイル別の出力先・最適化。外部依存の取得は対象外です。 |
| 出力の保護 | プロファイル別の実行ファイルとキャッシュに所有確認用の SHA-256 を記録します。手編集したファイルや出力ディレクトリのシンボリックリンクを拒否し、解析・リンクに失敗しても前回の実行ファイルを残します。 |
| キャッシュ | ソースを検査してから、コンパイラ、設定、到達したファイルとその内容を照合して LLVM IR を再利用します。依存先の編集で無効化し、出力の内容が同じ場合は書き直しません。ファイル単位の再解析削減は M25.9 で扱います。 |
| 並列解析と分割 | `compile --parse-jobs 4` と逐次解析の IR を照合しました。直接解決できるファイルを別プロセスに渡し、別名や一括 import は通常の経路で解決します。`--emit-units` と `--partition hash / di / calls` でメソッドを振り分け、各構成でリンク・実行しました。出力数の変更時に無関係なファイルを維持し、名前の衝突は公開前に検出します。 |
| ホストからの呼び出し | 数値を返す最小入力を `--entry host` と `--entry baremetal` で生成し、C から `naxus_run` を呼び、戻り値、出力先、NULL の扱いを確認しました。 |
| テスト | `test --jobs 3` でコンパイラの単体テスト 13 件、`spec` で外部仕様 1 件を実行しました。通常・HTTP テンプレート、失敗時の終了状態、一覧、フィルター、JSON と JUnit も確認しました。 |

### テストとカバレッジ

コンパイラのリポジトリで、展開した公開 Alpha と開発 SDK に対して実行します。

```sh
python3 -B -m scripts.compatibility.suite "$alpha/bin/naxus" "$sdk/bin/naxus"
python3 -B scripts/bootstrap/test-suites.py "$sdk/bin/naxus"
```

[テスト仕様](../adr/compiler/0081-application-tests.md)のうち、コンストラクタの `@Mock()`、`Mock.when` と `thenReturn`、`Mock.verify` と `times`、前後処理、非同期テスト、`@Skip()`、`@Timeout` を確認しました。専用のプロセスでケースごとに仮想エントリをビルドします。置換はテストの依存グラフ内に限ります。規則にない引数でモックを呼ぶと失敗し、元の処理は実行されません。

`test --coverage --all --jobs 2 --json` で公開 Alpha と同じ 4 件成功・1 件スキップになりました。網羅率は標準エラーに出し、標準出力の JSON と JUnit を保ちます。単体テストで実行したアプリの行 2/5、メソッド 2/4、文 3/6、分岐 1/2 とファイル別の未実行行まで一致しました。未使用のクラスを分母に含め、モックの代替コードや外部仕様テストの実行は加算しません。`.naxus/coverage/methods.txt` にはケースごとのメソッドの記録も残します。

確認したモックはスカラーの引数と戻り値を使う例です。構造体を返す場合、例外、複雑なオーバーロード、診断の詳細には追加の検証が必要です。設定は現在使う TOML の書式に限られます。ホスト側の外部時計を使った非同期処理と、複雑な DI の配置も移行判定には含めていません。

## エディタとの共通解析

開発 SDK では `lib/naxus-editor-v1` が同梱 CLI の SHA-256 を記録します。導入試験で値を照合します。LSP は自分と同じ `bin` にある `naxus editor` を起動し、コンパイラ側でプロジェクトを解決します。解析に失敗しても Rust 版に切り替えません。単体のサーバーを使う場合は `NAXUS_ANALYZER` に開発 CLI の絶対パスを指定できます。

未保存の内容は専用の一時ディレクトリに保存し、対応する元のパスとともに渡します。コンパイラは元のパスで依存を解決し、解析に使うテキストだけを差し替えます。LSP は Unicode スカラー位置を UTF-16 に変換します。標準入出力試験では、同時に編集中の 2 ファイル、補助文字を含む診断と定義位置、ドット入力直後の補完、ホバー、引数ヒント、テストと SDK の import を照合します。テストファイルでは CLI のテスト検出とエディタが同じパーサーを使い、`@Mock()` を付けたコンストラクタ引数と元の位置を保持します。引数付きの `@Mock(12)`、別のデコレーター、`Mock` の import 漏れを未保存の編集で検査します。

## 開発 SDK の導入と復旧

[コンパイラの検証手順](https://github.com/naxus-lang/naxus-compiler/tree/main/naxus-compiler)に従い、`mise run check-bootstrap-stages` が出力する証跡ディレクトリを保存します。`mise run check-bootstrap-sdk -- "$previous" "$stages" "$archives" "$sdk"` は macOS arm64 用です。各引数には直前版と現行版の証跡、配布アーカイブを置いたディレクトリ、未作成の開発 SDK のパスを指定します。

1. 直前の `8ce4ef1` と同じ入力で作られた Release Stage 3 から、追加のホスト関数 2 個の宣言に対応する中間版を作ります。Rust 製ツールと元の作業ツリーにアクセスできない環境で現行 CLI を構築し、Debug の IR・オブジェクト・実行ファイルを通常の Stage 2・3 と照合します。
2. [Alpha](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.1.0-alpha.1) と [Preview](https://github.com/naxus-lang/naxus-compiler/releases/tag/v0.0.1-preview.1) の macOS arm64 アーカイブを公開チェックサムで検証します。開発版は同じ自己ビルド入力からランタイム、公式パッケージ、LLVM を収録し、共通ランタイム 4 ファイルを `-O2` で事前ビルドします。
3. 一時 HOME と専用の mise ディレクトリでローカルアーカイブを導入します。不正なチェックサムの拒否を確認します。Alpha → 開発版 → Alpha → Preview → 開発版の順に有効にし、各版で `doctor` と同じプロジェクトの実行を確認します。公開 SDK、利用者の設定、既定のコンパイラは変更しません。

## 開発 SDK の性能比較

macOS arm64、LLVM 20.1.8 で [ビルド済み SDK の比較](https://github.com/naxus-lang/naxus-benchmarks#ビルド済み-sdk-の比較)を実行しました。各欄は比較元 → 開発版の順で、単位は ms です。2 回予熱し、順番を交互に入れ替えて 7 回測った中央値を示します。IR 生成は CLI の起動を含み、ビルド全体は毎回新しいディレクトリで測定しました。実行時間は生成物のプロセス起動から終了までです。

| 比較元 | 入力 | 構成 | IR 生成 | ビルド全体 | 生成物の実行 |
|---|---|---|---:|---:|---:|
| 公開 Alpha | bench | release | 3.40 → 5.36 | 36.64 → 38.13 | 30.64 → 30.87 |
| 公開 Alpha | numeric | release | 3.48 → 5.98 | 49.87 → 39.00 | 30.20 → 30.29 |
| 公開 Alpha | json-list | release | 3.65 → 5.83 | 299.12 → 45.82 | 31.56 → 32.02 |
| 直前版 | compiler | debug | 3871.08 → 3874.79 | 4426.01 → 4462.53 | 48.65 → 50.07 |

公開 Alpha に `@naxus/process/process` がないため、自己ビルドは直前の Naxus 版を比較元とし、両方に `8ce4ef1` のコンパイラソースを入力しました。生成したコンパイラの実行欄では、引数なしでの起動と終了を測りました。

同じ LSP サーバーで Rust と Naxus の解析を切り替え、初回診断の後に定義移動を 2 回予熱して 15 回測定しました。中央値は依存先が 32 ファイルでは 1.93 ms → 3.67 ms、128 ファイルでは 6.11 ms → 8.13 ms でした。Naxus 版は要求ごとに CLI を起動し、プロジェクトを読み直します。サーバーと子プロセスを合わせたメモリ使用量は未確認です。

## 標準コンパイラへの切り替え

開発 SDK では自己ビルドと導入・復旧を確認しました。標準版への切り替えは保留しています。小規模な入力での IR 生成とエディタの応答時間を改善し、比較対象外のテスト API、診断とビルド設定を確認します。共通解析の呼び出し方式を決めた上で、[移行条件](../adr/compiler/0084-compiler-bootstrap.md#標準版への移行)に沿って共通・LSP の設計記録と配布 SDK の検査を更新します。SDK の公開は別途判断します。

[ADR 0059](../adr/compiler/0059-partial-self-hosting.md) · [ADR 0084](../adr/compiler/0084-compiler-bootstrap.md)
