# M25.6 コンパイラの構成と機能の配置

この文書は [Go・Rust・Clang・GCC との比較](m25-6-compiler-comparison.md) を反映した [M25.6.9 で検証した](m25-6-final.md)構成（`328b7b0`）を説明します。比較基準は [v0.1.0-alpha.1](m25-5-verification.md#m256-の比較基準) です。[ADR 0082](../adr/compiler/0082-compiler-boundaries.md) に設計判断をまとめています。

## 現在の作業ツリーでの入口

| 変更する処理 | 実装を読む起点 |
|---|---|
| 引数、診断表示、コマンドごとの動作 | `src/main.rs` → `src/cli/commands/mod.rs` → 各コマンド。テスト実行の JUnit 出力は `test/report/junit.rs` |
| 入力の選択、検査、キャッシュ、生成物の確定 | `src/driver/compile.rs` → `input.rs`、`incremental/`、`artifact/`。アプリのリンクは `driver/build.rs` から `src/native/mod.rs` へ進む |
| 解析済みの宣言と変換後のメソッド | `crates/naxus-syntax/src/analysis/mod.rs` の `CheckedProgram`。元の宣言との対応は `spec/analysis.spec.rs` で確認 |
| LLVM IR の生成 | `crates/naxus-codegen-llvm/src/lib.rs` → `module/mod.rs`。関数ごとの採番は `function/blocks.rs`、型配置は `types.rs`、DI 起動は `di.rs`、JSON は `builtin/json.rs` |

共有解析器の内部は[機能ごとの入口](#共有解析器の変更箇所)から確認できます。[M25.6.7 の中間評価](m25-6-review.md)に、実際の変更範囲と比較試験の課題を記録しています。機能名が分かる場合は `naxus-compiler` で `mise run structure -- async_flow` のように指定すると、関連する段階の入口とテストをまとめて確認できます。

[実施順と完了条件](compiler-next.md#m256-コンパイラの構造整理と部分的セルフホスティング) は開発計画に、[Alpha の追加調査とテスト配置の試験](m25-6-verification.md) は検証記録にまとめています。ネイティブの Debug と Release は [LLVM を共用](../adr/common/0005-performance-and-backends.md) します。コンパイラのどの部分を Naxus で書くかは、機械語生成の方式とは独立に決められます。

## 一つの変更をどこで完結させるか

例えば、テストの JUnit レポートに出力する情報を変更するときは、`src/cli/commands/test/report/junit.rs` と隣接するテストを開きます。テストの探索、Naxus の型検査、LLVM IR 生成は従来と同じ経路を通ります。

このように、一つの機能に固有の入力、処理、出力、テストを近くに置く考え方が [VSA（Vertical Slice Architecture）](GLOSSARY.md#vsavertical-slice-architecture) です。コンパイラでは、次の二つの軸で配置が決まります。

- **どの機能を変更するか**で作業の入口が決まります。CLI では `check` や `test`、言語解析では DI やオーバーロード、LLVM では DI 初期化や非同期再開が単位になります。
- **どの利用者がその処理を必要とするか**で crate の境界が決まります。CLI と LSP が共用する言語規則は `naxus-syntax` に、LLVM の表現だけに関わる処理は `naxus-codegen-llvm` に置きます。

すべての機能を一つのディレクトリで完結させる構成にはしていません。例えば DI の依存解決と LLVM の初期化命令は別の crate にあります。依存解決の結果を受け渡すことで、LSP は LLVM を組み込まずに同じ DI 診断を返せます。

## Alpha から変わること

| 領域 | Alpha での配置 | M25.6 での配置 |
|---|---|---|
| コマンド | `main.rs`、`project.rs`、`runner.rs` に実行手順が分散 | `cli/commands/` の各機能が固有の引数と実行手順を担当 |
| 引数の解釈 | `main.rs` と `codegen/output.rs` が同じ引数列を参照 | CLI が一度だけ解釈し、各処理に必要な型付き設定を渡す |
| コンパイル制御 | `main.rs::compile_to_ll` とテスト専用の経路 | `driver/` が入力の違いを受け止め、共通の解析と出力を制御 |
| 共有解析 | `diagnostic::analyze_program` が DI 解決と意味解析を制御 | `analysis/` が処理順を管理し、検査結果を `CheckedProgram` にまとめる |
| 言語機能 | `sem/types.rs` などに複数機能の判定が集まる | DI、呼び出し解決、非同期処理などの規則とテストを機能別に配置 |
| LLVM IR | `src/codegen.rs` とその子モジュール、`src/json_ir.rs` | `naxus-codegen-llvm` 内で機能ごとの生成処理と共通の IR 操作を分離 |
| 実行ファイル生成 | `native.rs` と `llvm.rs` | `native/` がオブジェクト生成、ランタイム選択、リンクを担当 |

`naxus-syntax` は引き続き字句解析から意味解析までを担当します。薄くなるのは CLI の入口や解析の呼び出し側です。解析器の中では、巨大なファイルから個別機能の規則を取り出します。検査項目や解析段階の削減はありません。起動時間、コンパイル時間、メモリ使用量への影響は別途測定します。

## ディレクトリの読み方

以下は主要な配置を抜粋したものです。小さな機能は単一ファイルで扱い、複数の処理やテストをまとめる必要が生じたときにディレクトリを使います。LLVM は既存 crate の中で責務を分け、生成結果を照合してから M25.6.5 で独立 crate に移しました。

```text
naxus-compiler/
├── src/                            naxus 実行ファイル
│   ├── main.rs                     起動と終了コード
│   ├── cli/
│   │   ├── args.rs                 共通の引数処理、ヘルプ
│   │   ├── diagnostic.rs           CLI 向けの診断表示
│   │   └── commands/
│   │       ├── check.rs
│   │       ├── graph.rs
│   │       ├── layout.rs
│   │       ├── compile.rs
│   │       ├── build.rs
│   │       ├── run.rs
│   │       ├── test/               test と spec の共通実行基盤
│   │       │   ├── mod.rs          実行手順
│   │       │   ├── options.rs      フィルター、並列数、出力形式
│   │       │   ├── discover.rs     対象ファイルの探索
│   │       │   ├── coverage.rs     単体テスト用の計測
│   │       │   ├── execute.rs      ケースの起動と終了判定
│   │       │   ├── workspace.rs    実行時の一時ディレクトリ
│   │       │   └── report/         console、JSON、JUnit
│   │       │       ├── junit.rs
│   │       │       └── junit.test.rs
│   │       ├── new.rs
│   │       ├── mod.rs              振り分け、clean と doctor の呼び出し
│   │       └── repl.rs
│   ├── project/
│   │   ├── mod.rs                  プロジェクト探索とプロファイル
│   │   └── output.rs               出力先と管理対象の確認
│   ├── driver/                     複数コマンドが使うコンパイル手順
│   │   ├── options.rs              入力、キャッシュ、出力の型付き設定
│   │   ├── input.rs                通常、並列、組み立て済み Program
│   │   ├── compile.rs              解析とコード生成の接続
│   │   ├── build.rs                アプリのビルドとリンクの手順
│   │   ├── incremental/            構文木と IR の再利用
│   │   │   ├── mod.rs              読み込み、保存、警告の再表示
│   │   │   └── manifest.rs         入力とビルドの識別、再利用の判定
│   │   ├── artifact/               出力の確定と管理
│   │   │   ├── manifest.rs         生成したファイルと内容の記録
│   │   │   └── publish.rs          書き出し、確定と失敗時の復元
│   │   ├── replace.rs              単一ファイルの置換
│   │   └── timings.rs
│   └── native/                     SDK、LLVM 動的ライブラリ、リンク
│       ├── sdk.rs                  SDK と外部コンパイラの探索
│       ├── llvm.rs                 macOS arm64 のオブジェクト生成
│       └── runtime/
│           ├── plan.rs             IR からリンク対象を決定
│           ├── plan.test.rs        不要な依存の除外と異常経路
│           └── mod.rs              実ファイル、OpenSSL、libpq の解決
├── spec/                           CLI の外部仕様（Rust）
│   ├── frontend.spec.rs
│   └── project.spec.rs
├── crates/
│   ├── naxus-syntax/
│   │   ├── src/
│   │   │   ├── analysis/           解析の順序、CheckedProgram と結果の参照
│   │   │   ├── lex/               字句解析
│   │   │   ├── parse/parser/      宣言、文、式、型の構文解析と補完
│   │   │   ├── ast/               ソース位置を含む構文木
│   │   │   ├── program/           定数の束縛、ファイル名と型名の対応
│   │   │   │   └── load/          import の解決、ファイル探索、宣言間の検証
│   │   │   ├── sem/
│   │   │   │   ├── check/         検査順序、文と式の検査
│   │   │   │   ├── types/         型表現、代入可能性、型推論
│   │   │   │   ├── numeric.rs     数値型と演算の規則
│   │   │   │   ├── di/            依存解決、スコープ、ライフサイクル
│   │   │   │   ├── overload/      呼び出し候補の選択と診断
│   │   │   │   ├── async_flow/    非同期処理の変換
│   │   │   │   │   ├── resume.rs  再開情報の規約と符号化・復号
│   │   │   │   │   └── resume.test.rs
│   │   │   │   ├── decorators/    デコレータの解析と合成
│   │   │   │   ├── layout.rs      型配置の入口
│   │   │   │   └── layout/        型のサイズ、アラインメント、配置
│   │   │   ├── diagnostic/        診断データと位置情報
│   │   │   ├── editor/            補完、定義参照などの支援
│   │   │   └── testing/           テスト宣言の解釈、テスト用 Program の構築
│   │   └── spec/                  公開 API を通した言語仕様と診断の検査（Rust）
│   │       ├── di_scopes.spec.rs
│   │       └── primitives.spec.rs
│   └── naxus-codegen-llvm/
│       ├── src/
│       │   ├── options.rs         LLVM 用の設定と出力対象の制約
│       │   ├── module/            ModuleEmitter、宣言、シンボル、分割 AOT
│       │   ├── function/          FunctionEmitter、基本ブロック、ローカル変数
│       │   ├── types.rs           LLVM 型とフィールド位置への変換
│       │   ├── expression/        式の命令生成
│       │   ├── numeric.rs         数値演算の命令選択
│       │   ├── statement.rs       分岐、ループ、return
│       │   ├── memory.rs          確保とメモリ操作
│       │   ├── di.rs              初期化、起動、終了の命令生成
│       │   ├── async_flow/
│       │   │   ├── resume.rs      再開命令から LLVM IR を生成
│       │   │   ├── queue.rs       固定長キュー
│       │   │   ├── frames.rs      可変長グループ、購読用フレーム
│       │   │   ├── events.rs      イベント、競合と中断
│       │   │   └── resume.test.rs
│       │   ├── cleanup.rs         一時値とスコープ終了時の解放
│       │   ├── builtin/           JSON、HTTP、PostgreSQL などの命令生成
│       │   ├── abi.rs             外部関数との境界
│       │   └── entry.rs           起動時のフックとエラー処理
│       └── spec/                  検査済み入力から生成する IR の検査（Rust）
│           └── numeric.spec.rs
├── backend/                       SDK に同梱する LLVM の C 実装
├── runtime/                       生成プログラム用ランタイム。M25.6 は現行の C 実装を維持
├── packages/@naxus/               公式パッケージ
├── examples/compiler-mini/self/   Naxus 製パーサーのプロジェクト
│   ├── naxus.toml                 entry = "src/main.nx"
│   ├── src/
│   │   ├── main.nx
│   │   ├── lexer.nx
│   │   ├── lexer.test.nx          字句解析の単体テスト
│   │   ├── parser.nx              解析ごとに ParseSession を作成
│   │   ├── parse-session.nx       import、宣言、型、文、式の解析
│   │   ├── node-kind.nx           構文木のノード種別
│   │   └── parser.test.nx         構文解析の単体テスト
│   ├── spec/
│   │   └── cli/
│   │       └── parse.spec.nx      起動したパーサーの出力と終了コード
│   └── input.nx                   実行時に読み込む入力例
└── scripts/
    ├── architecture/              依存方向、テスト登録、ビルド入力の検査
    │   ├── inventory.py           構造情報の収集
    │   └── structure.py           機能や crate で絞り込み、テキストまたは JSON を出力
    ├── self_hosting/              入力例、比較処理、ノードの検証と正規化
    └── check-self-hosting.py      Rust 版と Naxus 版の比較
```

[性能測定](dev-setup.md#性能測定)は M25.6.10 で別リポジトリへ移りました。`naxus-benchmarks` がコンパイラのソース、公式パッケージ、サンプルと検査用スクリプトを参照します。コンパイラ単体の CI と SDK は測定リポジトリを必要としません。

### 単体テストと外部仕様テストの配置

各プロジェクトで **単体テストは実装の隣、外部仕様テストは `src/` と同階層の `spec/`** に置きます。`src/cli/commands/test/` は CLI のコマンド実装、`naxus-syntax/src/testing/` はテスト宣言を読み取る処理です。どちらも通常のコンパイラに組み込まれます。

| 実装言語 | 単体テスト | 外部仕様テスト | 実行 |
|---|---|---|---|
| Naxus | `src/**/*.test.nx` に `@Test()` | `spec/**/*.spec.nx` に `@Spec()` | `naxus.toml` のあるプロジェクトで `naxus test` と `naxus spec` |
| Rust | 対象モジュールの `#[cfg(test)]`。別ファイルなら実装の隣に `*.test.rs` を置き、`#[path]` で指定 | 各パッケージの `spec/**/*.spec.rs` から公開 API または CLI を呼ぶ | ワークスペースで `cargo test --workspace --locked` |

Naxus 製パーサーにも [ADR 0081](../adr/compiler/0081-application-tests.md) を適用します。単体テストは公開 API とコンストラクタ DI を使い、private への特例は設けません。仕様テストはアプリを起動し、`TestApp` で外から見える動作を検査します。両方を実行する場合は `naxus test --all`、カバレッジは単体テストだけを対象に `naxus test --coverage` を使います。

Rust 側では各 `*.spec.rs` を `Cargo.toml` の `[[test]]` に登録し、既存のターゲット名と個別実行方法を保ちます。Alpha の `tests/` から移すときは、補助モジュールと入力例も一緒に移します。CI では `cargo metadata` と実ファイルを照合し、未登録・重複・登録先の欠落を検出します。移動の前後でテスト名、件数、除外指定を比較します。

Rust 版との比較は `scripts/check-self-hosting.py` が担当します。単体テストの成功、起動したアプリの仕様、異なる実装の一致をそれぞれ独立して判定できます。

### CLI とコンパイル制御の分担

`cli/args.rs` が共通オプションを、`cli/commands/` の各コマンドが固有のオプションを解釈します。例えば `--parse-jobs` は `cli/commands/compile.rs` で数値と指定範囲を確認し、`driver/input.rs` に並列数を渡します。LLVM 側は引数列を受け取らず、ターゲットや出力単位など、命令生成に関係する設定だけを受け取ります。

`cli/commands/build.rs` は利用者の指定を受け付けます。`driver/build.rs` は `build`、`run`、`spec` に共通のアプリ生成手順を担当します。`cli/commands/run.rs` は生成されたアプリへの引数転送と終了コードの扱いを担当します。各コマンドが互いを呼び出す必要はありません。`project/` は共有解析器の `manifest` が解釈した設定を適用します。

## 依存方向とデータの流れ

次の矢印は Rust の依存方向です。M26.1 の破線部分は M25.6 には含まれません。

```mermaid
flowchart LR
    LSP[naxus-lsp] --> S[naxus-syntax]
    N[naxus] --> S
    N --> L[naxus-codegen-llvm]
    L --> S
    N -.-> J[naxus-codegen-js]
    J -.-> S
```

データはソースから解析器、コード生成、成果物の順に流れます。解析器は出力先の crate を参照しません。

1. `program/` が入力を読み込み、構文木と import の情報を `Program` にまとめます。
2. `analysis/` が DI を解決し、警告を通知してから意味解析を実行します。検査中に非同期処理の変換やジェネリクスの具体化も行います。
3. 検査に成功すると、対応する `Program` と検査後の `ResolvedDi` を `CheckedProgram` が所有します。解析器だけがこの組を構築し、コード生成側は参照で受け取ります。既存の LSP 向け入口は互換性を保ちます。
4. LLVM バックエンドは出力モードの制約を確認し、単一または分割した LLVM IR を返します。`compile` はここで IR を書き出します。
5. 実行ファイルが必要な場合は `native/` がランタイムを選択してリンクします。macOS arm64 では SDK 同梱の LLVM 20.1.8 がオブジェクトを生成します。

### すべての入口が同じ段階を通るわけではありません

| 入口 | 処理の範囲 |
|---|---|
| LSP の編集中の構文診断 | バッファの構文解析まで |
| `graph` | DI 解決後に配置情報とグラフを出力。意味解析は実行しない |
| `check`、`layout`、LSP のプロジェクト診断 | 意味解析まで。用途に応じて診断や配置情報を表示 |
| `compile`、REPL | LLVM IR まで。REPL は入力から直接 Program を構築 |
| `build`、`run` | アプリをビルド。`run` は引数を転送して実行 |
| `test`、`spec` | スイートから Program を構築。単体テストの計測は検査前に挿入。`spec` は対象アプリも使用 |
| 増分キャッシュの IR ヒット | 保存済み警告を再表示し、解析と IR 生成を省略 |

### 検査結果を誰が更新し、誰が読むか

Alpha では `ResolvedDi` に DI の生成順だけでなく、型の定義や配置、所有権、警告も入っています。M25.6 ではまず現在の格納方法を保ち、情報の参照方法を整理します。検査中は解析器が情報を更新します。成功後は `CheckedProgram` が検査済みの組を保持し、利用側には目的別の読み取り専用の関数を提供します。

| 知りたいこと | 情報を確定する処理 | 利用側 |
|---|---|---|
| どの宣言を指すか、どこにあるか | 読み込み、名前解決 | 診断、LSP、コード生成 |
| どのメソッドを呼ぶか、引数と戻り値の型は何か | 型検査、オーバーロード解決 | LLVM、将来の JavaScript |
| 何をどの順で生成し、どのスコープで使うか | DI 解決 | `graph`、起動処理 |
| フィールドのサイズ、位置、アラインメントは何か | 型配置の計算 | `layout`、LLVM の型変換 |
| どこで値を移動・解放するか、どのフックを通るか | 所有権検査、デコレータの合成 | 正常終了、例外、非同期再開のコード生成 |

`graph` は DI 解決直後の情報を使います。編集中の LSP も、その時点で取得できる構文や診断を使います。この二つの経路に `CheckedProgram` の生成を要求しません。

M25.6.6〜7 では、型検査時に確定したオーバーロードのシンボルを `CheckedProgram::resolved_overload` から参照できます。キーは受け手のクラス名、ソース上のメソッド名、具体化後の引数型の列です。例えば `select<T>` 内の `this.choose(x)` は同じ行・列でも `T = int` と `T = double` で別のメソッドを呼びます。同じ組み合わせを何度呼んでも記録は 1 件です。結果はその解析に閉じ、ディスクや次の解析へ持ち越しません。

LLVM の `object.rs` は出力時点のクラスから該当シンボルを引きます。記録がない場合や変換後にシンボルが見つからない場合は `select_method` で選択します。生成した呼び出しや通常の単一候補のために全式の情報を保存する必要はありません。[検証記録](m25-6-verification.md)では選択の再利用の有無で IR、所要時間、最大常駐メモリを比較しています。

### ソース上の宣言と変換後の処理

例えば `async` メソッドの戻り型が `Future<int>` の場合、Alpha の `sem/flow.rs` は検査の途中でメソッド本体を変換し、戻り型を `int` にして `is_async` を解除します。IDE が変換後の型だけを見ると、利用者が書いた宣言を正しく説明できません。

| 問い合わせ | 参照する情報 | 利用例 |
|---|---|---|
| 何と書かれていたか | `Program` の元の宣言、ファイル、範囲 | 定義ジャンプ、元の `Future<int>` の表示 |
| どの意味に確定したか | 解決済みの呼び出し先、型引数、所有権 | 呼び出しの検査、変更の影響調査 |
| どう実行するか | 変換後の本体、具体化したメソッド、再開位置 | LLVM の命令生成 |

`CheckedProgram` はこの三つを目的別に参照させます。最初に非同期処理とジェネリクスを対象として、生成側から元の宣言と発生箇所をたどれるようにします。同じ宣言から複数の処理が生成されるため、ソース位置だけを生成物の識別子にしません。内部 ID は一回の解析内に限定し、既存の木と参照を使って情報の重複を抑えます。JavaScript でどの変換を共有するかは M26.1 で決めます。

### 診断の位置と報告順

字句解析、構文解析、読み込み、意味解析の各段階は、診断の種類、重大度、メッセージ、対象ファイル、判明した範囲を構造化したまま引き継ぎます。関連箇所や修正候補は取得できた場合に付けます。既存の `parse_source_file` や `SourceLoader` の呼び出し元には互換の入口を残します。表示文から位置や原因を復元する処理を内部の受け渡しから外します。

CLI と LSP は同じ入力に対する同じ診断を、それぞれの表示形式に変換します。LSP の UTF-16 位置は解析に使った版のテキストから計算します。未保存の編集はそのバッファを使います。列が不明な場合と先頭で失敗した場合を内部で区別します。公開診断コードの体系や AI 用の出力形式は別途定めます。

同じ入力に複数の違反があるときは、検査段階の順序を保ち、同じ規則の候補をファイルとソース位置、同位置なら診断の種類などで一意に選びます。並列処理の終了順やハッシュ表の走査順に依存させません。正常系では既存の宣言順を利用し、追加の整列は必要な候補に絞ります。DI の依存順と IR の採番は従来の順序を維持します。

Alpha との比較では、単独のエラーは位置・文面・終了コードを照合します。[複数の DI 違反と列位置の欠落](m25-6-verification.md#診断と生成物) は再現例を固定し、構造の移動と修正を別々に検証します。修正後に意図した差は記録し、それ以外の差を引き続き調べます。

### LLVM の状態を保持する範囲

| 所有者 | 管理する情報 | 状態が有効な範囲 |
|---|---|---|
| `ModuleEmitter` | シンボル、宣言、文字列定数、出力順、分割先 | 一つのモジュールの生成中 |
| `FunctionEmitter` | 引数、ローカル変数、基本ブロック、一時変数とラベルの採番 | 一つの関数の生成中 |
| 関数内の各処理 | 解放対象、非同期の再開位置、トランザクションの開始・終了、Interceptor の順序 | 対応するスコープや呼び出しの間 |

`ModuleEmitter` は各出力単位に本文と文字列定数の一覧を持たせます。`FunctionEmitter` の `Body` は一つの関数の基本ブロックと採番を保持し、後から分岐内で必要になった確保命令も関数の入口に出力します。`builtin/json.rs` から使うメモリ確保の命令は同じ crate の `memory.rs` で生成します。早期 return、例外、非同期再開が関わる解放の順序は実行試験で確認します。

### キャッシュと生成物の管理

`driver/incremental/` は同じ結果を再利用できるかを判断します。入力ファイルの内容、import の解決先、出力条件、コンパイラのビルド識別子を照合します。キャッシュが欠落・破損していれば必要な段階から再計算し、IR を再利用する場合も警告の内容と順序を保ちます。新しい crate の実装だけを変更したときに、古い IR が無効になり、再生成した結果がキャッシュなしの結果と一致することを確認します。

`driver/artifact/` は利用者に渡す成果物を管理します。入力、出力先、プロファイル、出力種別ごとに、前回成功した生成物の名前と内容の識別情報を記録します。新しい一式を一時領域で作成し、すべて揃ってから切り替えます。失敗時は前回の成功分を保持し、リンクや後続処理には今回確定した一覧を渡します。

例えば分割 IR を 4 個から 2 個に減らすと、以前の `unit2.ll` と `unit3.ll` が削除候補になります。前回の記録と内容が一致する自分の生成物だけを除去し、手編集されたものや無関係なファイルは保護します。出力先の競合は確定前に検出します。M26.1 では同じ手順を ES Modules の追加・削除に利用できます。

### コンパイラとランタイムの境界

M25.6 では、生成コードが必要とする機能と、その機能を提供する実装を区別します。例えば `startsWith` は文字列の先頭を比較する操作です。Alpha の LLVM 側は `naxus_string_starts_with` を呼び、`native.rs` が選んだ C の実装が処理します。単一の C ファイルに複数の機能が含まれるため、ファイル単位で差し替えると無関係な処理も変わります。

| 責務 | 担当 |
|---|---|
| 文字列の意味、引数と戻り値、所有権、利用できる機能の制約 | `naxus-syntax` |
| 実行時の呼び出し、内部シンボル、引数の渡し方、戻り値の表現 | LLVM バックエンドと `runtime/` の間の内部 ABI |
| 必要な機能に対する実装の選択、依存先の解決、リンク | `src/native/runtime/` |
| 実行時の処理と資源の管理 | `runtime/` の機能別実装 |

依存を調べるときは、OS とヒープを必要としない基本処理（`core`）、動的確保を使う処理（`alloc`）、ファイルや通信など OS に依存する処理に分けます。ヒープと OS の要否は個別に確認します。これは内部の分類で、既存の `@naxus/` の import や [M20 の依存制約](../adr/compiler/0069-runtime-and-entry.md) は維持します。

一括ビルドは `src/native/runtime/plan.rs` で LLVM IR の宣言と非同期命令を調べ、必要な実装とフラグを決めます。`runtime/mod.rs` が SDK 内のパスや外部ライブラリを解決します。分割ビルドの `scripts/split_build.py` は SDK だけでも動作するため、`scripts/architecture/test-runtime.py` が実際の一括・分割 IR で両経路を照合します。未知の非同期命令ではドライバーを残し、`PQ*` を直接呼ぶ場合は libpq を加えます。テスト用の curl は HTTP のテスト関数を実際に呼ぶ場合に加えます。

[M25.7 の試験移植](compiler-next.md#m257-ランタイムの比較基盤と試験移植)ではこの単位で C 版と Naxus 版を比較します。詳細は [ADR 0083](../adr/compiler/0083-runtime-migration.md) にまとめています。

## 共有解析器の変更箇所

以下の実装は `crates/naxus-syntax/src/`、Rust の外部仕様テストは同じ crate の `spec/` が起点です。処理の順序は `analysis/mod.rs`、意味解析の順序は `sem/check/mod.rs` の `check_with_calls` にあります。

| 機能 | 最初に読む実装 | 確認するテスト | 設計判断 |
|---|---|---|---|
| 字句・宣言・文・式・型 | `lex/lexer.rs`、`parse/parser/` の `declaration.rs`、`statement.rs`、`expression.rs`、`primary.rs`、`types.rs` | 隣の `parser.test.rs`、`mise run check-frontend` | [0059](../adr/compiler/0059-partial-self-hosting.md)・[0082](../adr/compiler/0082-compiler-boundaries.md) |
| import・パッケージ | `program/load/imports.rs` で解決し、`graph.rs` で探索。`structs.rs` と `constructor.rs` が宣言を検証 | `official_imports.spec.rs`、`class_rules.spec.rs` | [0002](../adr/compiler/0002-main-nx-entry-and-layout.md)・[0080](../adr/compiler/0080-hierarchical-manifest.md) |
| DI・生成順 | `sem/di/dependencies.rs`、`scopes.rs`、`application.rs` | `di_scopes.spec.rs`、`compose.spec.rs` | [0001](../adr/compiler/0001-compile-time-di.md)・[0028](../adr/compiler/0028-di-scope-dependencies.md) |
| 本体・所有権・型 | `sem/check/methods.rs`、`statement.rs`、`sem/types/expression.rs`、`assignability.rs`、`returns.rs` | `ownership.spec.rs`、`references.spec.rs`、`primitives.spec.rs` | [0004](../adr/compiler/0004-semantics-in-naxus-syntax.md)・[0013](../adr/compiler/0013-ownership-static-check-mvp.md) |
| 呼び出し先・具体化 | `sem/types/method_call.rs`、`sem/overload/`、`sem/check/instances.rs` | `analysis.spec.rs`、`generic_methods.spec.rs`、コンパイラ直下の `spec/frontend.spec.rs` | [0039](../adr/compiler/0039-method-overloads.md)・[0051](../adr/compiler/0051-generic-methods-and-inference.md) |
| 非同期・購読 | `sem/async_flow/` の `calls.rs`、`groups.rs`、`schedule.rs`、`frames.rs`、`reactive/` | `flow.spec.rs`、`check-m22`、`check-m225`、`check-m23` | [0073](../adr/compiler/0073-lexical-functions-and-async.md)・[0074](../adr/compiler/0074-async-io-and-cancellation.md)・[0075](../adr/compiler/0075-reactive-subscriptions.md) |
| 補完・テスト用入力 | `editor/index.rs`、`parse/parser/completion.rs`、`testing/assertions.rs`、`testing/mocks.rs` | `editor/editor.test.rs`、LSP の標準入出力試験、`check-parser-project` | [共有解析器](../adr/common/0003-naxus-syntax-release-policy.md)・[0081](../adr/compiler/0081-application-tests.md) |

`lex/`・`ast/`・`parse/` だけで構文木を作れます。十進小数の正規化は `lex/decimal.rs`、フィールド参照や添字の起点となる変数名の取得は `ast::root_name` にあります。`check-architecture` はこの 3 モジュールだけを `rustc` に渡し、意味解析やロードへの逆依存が入ると失敗します。

`program/load/` の `SourceLoader` は通常・並列・増分とテスト用ソースの入力差を受け持ちます。読み込み 1 回分の `ImportGraph` が探索中と完了済みのファイル、宣言元、直接の import、外部関数などを保持します。並列で構文解析しても宣言の登録と循環検出は同じ順序で進みます。`finish` が宣言間の検証を終えると、探索用の情報を破棄して `Program` を返します。

## 変更範囲を具体例で見る

機能を複数の段階から探すときは、`numeric`、`di`、`overload` などの名前を実装とテストでそろえます。Alpha の `sem/flow.rs` と `sem/flow/` は `sem/async_flow/` に対応し、LLVM 側では `async_flow/resume.rs` が再開情報を読みます。処理段階やテストで名前が異なる場合は、下表からたどれます。

| 変更内容 | 変更の中心 | 確認する境界 |
|---|---|---|
| JUnit の表示を修正 | `src/cli/commands/test/report/junit.rs` と隣の `junit.test.rs` | JSON、コンソール出力、テスト判定が同じ |
| パースの並列数の指定を変更 | `src/cli/args.rs`、`src/cli/commands/compile.rs`、`src/driver/input.rs`。上限変更時は `crates/naxus-syntax/src/program/load/parallel.rs` と `scripts/split_build.py` も確認 | `spec/frontend.spec.rs` と分割ビルドで指定が有効になり、LLVM が引数名を知らずに動く |
| DI のスコープ違反に診断を追加 | `crates/naxus-syntax/src/sem/di/` と `crates/naxus-syntax/spec/di_scopes.spec.rs` | CLI と LSP で診断位置が一致し、正しい入力の DI 結果が同じ |
| 定数シフト幅の診断を変更 | `crates/naxus-syntax/src/sem/types/binary.rs`、ビット幅の定義は `sem/numeric.rs`、`crates/naxus-syntax/spec/primitives.spec.rs` | 正しい式の LLVM IR が変わらない |
| LLVM の整数演算の出力を変更 | `crates/naxus-codegen-llvm/src/numeric.rs` と `crates/naxus-codegen-llvm/spec/numeric.spec.rs` | 符号付き・符号なしの命令を確認し、型検査と実行結果を保つ |
| 非同期の再開情報に項目を追加 | `crates/naxus-syntax/src/sem/async_flow/resume.rs` の `Resume` と `crates/naxus-codegen-llvm/src/async_flow/resume.rs` | 両者で項目の意味と順序が一致し、中断後も正しく再開する |

例えば `Task` はレーン番号と中断位置の総数、`Pause` はレーン番号と再開位置、`Wait` はさらに待機対象を持ちます。`Resume` の宣言から内部呼び出しの組み立てと読み取りを生成します。`resume.test.rs` では項目ごとに異なる値を与え、期待する並びを独立に指定して照合します。引数が式や文字列になるプール、バッファ、キャンセルなどは命令名を共有し、各処理が引数を確認します。

M26.1 では親子関係、待機対象、再開順序、失敗時の解放という言語上の規則を共通の比較対象にします。LLVM のキュー表現、レジスタ割り当て、LP64 のサイズとオフセットはネイティブ固有です。JavaScript 側での型表現と対応範囲は別途確認します。

## 構成を維持する検査

依存方向は Rust の可視性とパッケージの依存宣言で制限し、複数のファイルを横断する条件は `scripts/architecture/` で開発時と CI に検査します。

| 検査 | 確認する条件 |
|---|---|
| crate の依存 | `cargo metadata` の依存をたどり、`naxus-syntax` から CLI・LSP・バックエンドへの依存、各バックエンドから CLI や別のバックエンドへの依存を検出します。LSP 側でも共有解析器を単独で利用できることを確認します。 |
| モジュールの境界 | `driver` は型付きの設定を受け取り、`cli` の引数解析に依存しません。`sem` から LLVM 固有の命令生成を呼べない構成にします。 |
| テストとビルド入力 | Rust の仕様テストの登録、Naxus の `test` と `spec` の探索結果、`build.rs` のビルド識別対象を実ファイルと照合します。 |
| 再現性 | 通常・並列・増分の各経路を繰り返し、同じ出力条件で診断、DI 解決、シンボル、IR が一致することを検査します。Debug・Release 間では外部から見える動作を照合します。 |
| 異常入力 | 編集途中の構文、深い式や型、循環する依存、破損キャッシュ、書き出し失敗を試します。異常終了や停止を検出できるよう、負荷の高い例は制限時間付きの別プロセスで実行します。 |

生成した入力で障害を検出した場合は、再現に必要な seed と最小の入力を残します。パーサーの比較では両実装が同じ誤りを見逃すこともあるため、期待するトークン、親子関係、失敗位置を明示した小さな例も維持します。これらの検査は通常のコンパイル時間に含まれません。

## 部分的セルフホスティング

M25.6.7c で **Naxus 製パーサーが自身の実装全件をファイル単位で解析できる段階** に到達しました。実装を加工せずに入力し、Rust 版との一致を [検証記録](m25-6-verification.md#m2567a7c-の部分的セルフホスティング) に残しました。import は名前・順序・パスを構文木に記録します。依存先の読み込み、型検査、コード生成はこのパーサーの対象外です。

### 比較の仕組み

```text
同じ .nx ファイル
├── Rust 版 naxus-syntax → syntax-dump ─────────┐
└── Naxus 製パーサー → トークンとノードの列 ───┴→ 正規化して照合
                       （Debug と Release）
```

Rust 版は CLI と LSP の共通実装です。Naxus 版は単独のアプリとしてビルドします。比較を行うのはテスト実行時だけです。

| 確認する内容 | 実装と確認方法 |
|---|---|
| 字句と位置 | `crates/naxus-syntax/examples/syntax-dump.rs` は `--tokens-only` で構文解析前に終了します。Naxus 版も一時コピーの出力をトークン列までに絞ります。元の入力は同一です。 |
| 宣言と本体 | Rust の `crates/naxus-syntax/examples/syntax_dump/` にある `mod.rs` と `body.rs` が構文木から出力します。Naxus の `examples/compiler-mini/self/src/parse-session.nx` は子を先に作り、根を末尾に追加します。 |
| 比較 | `scripts/self_hosting/tree.py` がノードの参照範囲、到達性、親子関係と順序を検証します。`compare.py` は入力のエラー、比較側の未対応、実行失敗を区別します。`cases.py` が正常例と異常例を提供します。 |

[ADR 0059](../adr/compiler/0059-partial-self-hosting.md) に従い、解析ごとの ID を構造に変換して比較します。トークンの位置は 0 始まりの Unicode スカラー値で数え、終端を含まない範囲で表します。Rust 版が畳み込む単項符号や、宣言内のフィールド・コンストラクタ引数・メソッドの分類をそろえます。異常入力では最初の失敗段階と位置を照合します。

### Alpha で確認した出発点

macOS arm64 版 `v0.1.0-alpha.1` の SDK で `examples/compiler-mini/self/` を一時プロジェクトとして Debug と Release にビルドしました。入力を順に実行ディレクトリの `input.nx` として渡し、両モードの標準出力・標準エラー・終了コードを比較しました。

| 比較対象 | Alpha での結果 |
|---|---|
| 既存の固定例と生成 1,000 件（seed 1500） | 正常 572 件と異常 554 件で両モードが一致。正規化後は Rust 版とも全件一致 |
| 入力例 `input.nx` | 両モードで解析成功。パーサーの実装ファイル数からは除外 |
| 実装 10 ファイル | 両モードとも成功 0 件。字句解析で 3 件、構文解析で 7 件が停止 |

実装の 3 件は `errors.nx` と `main.nx` の `@`、`parse-session.nx` の `[` で停止しました。残る 7 件は先頭の `import`、`enum`、`struct` で停止しました。最初の失敗を解消すると、その先の未対応構文も検査できるようになります。

### 実装ファイルを読めるまでの区切り

| 段階 | 対象 | 確認すること |
|---|---|---|
| M25.6.7a | 字句と比較処理 | `@`、角括弧、`=>`、小数、予約語などを扱い、全実装ファイルで EOF までのトークンを照合する |
| M25.6.7b | import と宣言 | `enum`、`struct` を使う `token-kind.nx`、`node-kind.nx`、`token.nx`、`node.nx`、`syntax-error.nx` の構文木を照合する |
| M25.6.7c | クラス、object、メソッド本体 | デコレータ、コンストラクタ、型引数、`new`、添字、代入、`for`、`throw`、`match` などを扱い、残る 5 ファイルを含めて照合する |

M25.6.1a で `examples/compiler-mini/self/` に `naxus.toml` を置き、実装を `src/` に移しました。比較スクリプト `check-self-hosting.py`、並列解析の検査 `check-parallel.py`、個別測定の参照先も更新しました。現在、測定コードは `naxus-benchmarks/benchmarks/focused/` の `self_hosting.py`、`allocators.py`、`layout.py` にあります。`input.nx` は実行時の入力としてプロジェクト直下にあります。[M25.6.7 の中間評価](m25-6-review.md#セルフホスティングで最初に解決する問題)では、Rust 版の解析結果と比較用の出力処理を分けて確認しました。

`mise run check-self-hosting-generated` は Git の `1991c10` から Alpha の実装 10 ファイルを固定入力として取得し、現在の `src/**/*.nx` から `*.test.nx` を除いた実装全件と合わせて照合します。`spec/` と `input.nx` は別に検証します。空の対象や途中で打ち切った解析を成功に数えません。実装が増えた場合は新しいファイルも対象です。

### 実装中に機能が足りない場合

不足を再現する最小の `.nx` を作り、現在の Rust 版で処理できるか、既存の言語仕様では何が正しいかを確認します。例えば `enum` で停止する現象は、Alpha の Rust 版が既に扱える構文を Naxus 製パーサーに追加する作業です。

| 判明した内容 | 進め方 |
|---|---|
| 既存仕様に対する障害 | 再現テストを追加し、該当する実装を修正します。修正前後の差を記録し、構造の移動と別に検証します。 |
| Naxus 製パーサーや比較処理だけが未対応 | 対象の構文と失敗例を比較できるようにしてから、Naxus 製パーサーを拡張します。既存仕様の範囲でそのまま進めます。 |
| 既存の Naxus で自然に表現できる処理 | 既存の構文やパッケージを使い、必要ならパーサー内部に小さな関数を追加します。 |
| 言語・公式パッケージ・ランタイムに必要な機能がない | 実例、現在の書き方とその問題、一般のアプリでの用途、互換性、性能、必要な実装範囲をまとめます。公開仕様の追加や変更は合意後に ADR と開発計画へ反映し、独立した変更として先に実装します。 |
| 実装の簡略化や将来の最適化に役立つ機能 | 現段階の到達条件を満たせる場合は別の開発項目として残し、セルフホスティングを続けます。 |

新機能の検討中も独立した字句・構文・テストの作業を進めます。コンパイラ専用の非公開構文や、自己解析のときだけ通す例外は導入しません。

### 新機能を使い始める順序

1. 旧版でもビルドできる状態のパーサーと、そのときの SDK の版・入力を残します。
2. 合意した機能を Rust 版のコンパイラ、公式パッケージ、ランタイムの該当箇所に追加します。最小例と異常例を一般の Naxus プロジェクトで検査し、必要な Debug・Release の実行結果を確認します。
3. 新しい構文がある場合は、パーサー自身がその構文を使う前に、Rust 版の比較処理と Naxus 製パーサーで小さな例を読み取れるようにします。
4. 新しい機能を利用するパーサーを、対応済みの Rust 版から作った SDK でビルドします。使用したコンパイラのコミットと必要な SDK の版を記録し、単体テスト、仕様テスト、自己解析、Rust 版との照合をやり直します。

### 構造変更と機能追加を分けて検証する理由

Alpha SDK と手元の `1991c10` の release 版コンパイラを使って同じ入力を比較し、正常 54 例で LLVM IR のバイト一致、DI スコープ違反の 1 例で診断と終了コードの一致を確認しました。以降も共通の入力に対する品質と性能の比較基準を `v0.1.0-alpha.1` に固定します。

パーサー拡張後のソースが Alpha でビルドできる間は、両版に同じソース一式を渡します。Alpha が受理できない新機能を採用した場合は、従来の入力を維持し、新しい入力には初めて対応した版を別途記録します。新機能を含む例の結果は分けて報告し、Alpha で実行できない例を一致件数や性能比に含めません。

### コンパイラ自身をビルドするまで

自身の構文を読める段階では、まだ実行ファイルを生成できません。その先は、コンパイラのソースが使う範囲でロード、名前解決、DI、型検査、所有権、LLVM IR 生成を Naxus に移します。各段階で診断や実行結果を Rust 版と比較し、移行を判断します。

完全なセルフホスティングの確認では、まず Rust 版で Naxus 製コンパイラを生成します。そのコンパイラで同じソースから次のコンパイラを生成し、さらにもう一度繰り返します。後半の二世代で生成結果の再現性と共通の回帰テストを確認します。機械語生成には引き続き LLVM を利用できます。

## 中間評価後の構造改善と検証

[M25.6.7 の変更実験](m25-6-review.md)で見つかった課題を、セルフホスティングの実装から得た知見と合わせて扱います。[実施順](compiler-next.md#m256-コンパイラの構造整理と部分的セルフホスティング)ごとに独立して検証します。

[M25.6.8a〜8d の検証記録](m25-6-verification.md#m2568a8d-の内部構造と検証)に、変更前後の差と検査結果をまとめました。

- **8a** で `project/` が出力先と所有確認、`driver/build.rs` がビルドと公開、`native/` がオブジェクト生成とリンクを担当する構成にしました。`test --list` は探索と選択で終了します。実行時はファイル単位にテストをコンパイルし、ケースごとにプロセスを分けます。
- **8b** で Rust の `MAX_PARSE_JOBS` をローダー、CLI、ヘルプで共用しました。`CheckedProgram::calls()` が呼び出し先の参照を提供し、C ABI の分類は `NativeLayouts` からフィールドと配置だけを参照します。`ResolvedDi` は実行時オブジェクトの配置を追加するとき、または定数畳み込みの書き換え段階に進むときに複製します。`FunctionEmitter` はトランザクションと非同期再開の状態を分け、解放処理へ失敗経路の位置と解放範囲を渡します。
- **8c** で非同期変換と LLVM 生成の両方に `async_flow/` を設けました。型付きの再開情報を介して両側をつなぎ、固有の規則と隣接テストを各段階内に置きます。
- **8d** で `scripts/architecture/inventory.py` が Cargo の依存とテスト登録、実ディレクトリ、機能別 README を収集し、`structure.py` が表示範囲を選ぶようにしました。案内の変更だけでコンパイラの増分キャッシュは失効しません。

`naxus-compiler` で `mise run structure` を実行すると、ワークスペース内の依存と検索できる機能名が分かります。`mise run structure -- async_flow --json` は関連する段階の責務、実装、試験、ADR に絞ります。`mise run structure -- --package naxus-syntax` は各ディレクトリの実装ファイル数、隣接する単体テストファイル、Cargo の仕様テスト名とパスを表示します。機能と実装の関係は各 README に記述します。静的な呼び出し解析や IDE の永続索引は使用しません。

`mise run check-architecture` は機能の案内にあるローカル参照を確認します。ADR は同階層に `naxus-docs` があるときにファイルの存在まで検査し、コンパイラだけの環境では URL の形式を検査します。

[M25.6.9 の探索試験](m25-6-final.md#ai-による探索)では、非同期再開の実装とテストを機能別案内だけで特定できました。一方、Rust のファイルに検索を絞ると並列数の CLI 境界値試験を見落としました。`mise run structure -- parse_jobs` でローダーの上限、SDK 用スクリプト、直接 API の仕様テスト、CLI と SDK の一致を調べる `scripts/architecture/test-jobs.py` を一緒に確認できます。

## 将来の IDE と AI が解析結果を使う仕組み

Naxus IDE の初期版には ChatGPT などの外部 AI を組み込みます。独自の Naxus AI は長期構想であり、IDE の開発や利用の前提には含めません。

解析結果へのアクセス方法は、AI を利用する場所によって分かれます。

- **IDE 内で利用する場合**は、外部 AI からの問い合わせに応じて IDE が内部 API で解析キャッシュを参照し、必要な情報だけを AI に返します。
- **IDE の外から利用する場合**は、AI エージェントやスクリプトが CLI を通して同じ種類の問い合わせを行います。MCP は使用しません。

例えば「記事更新が 409 を返す条件」を調べるとき、AI はまず更新処理から例外を投げる箇所と HTTP 応答に変換する箇所までの経路を取得します。次に、その条件式と例外ハンドラーの本体だけを読みます。IDE が全体の依存関係を保持していれば、AI に毎回グラフ全体や関連ファイルの全文を渡す必要はありません。

IDE はファイルの開閉にかかわらず、アプリのエントリとテストごとに解析対象を管理します。未保存の編集を含む IDE の結果と、保存済みのファイルを読む単独 CLI の結果は異なる場合があります。問い合わせ結果には対象としたソースの版と解析範囲を示し、未解析の参照と確認済みの「参照なし」を区別します。キャッシュの保存形式や更新方法は IDE 内部で管理します。

### M25.6 の設計レビューで確認すること

コンパイラ自身を変更する AI も、`async_flow` などの機能名から解析、出力、単体テスト、仕様テスト、対応する ADR を順に絞り込めるようにします。実装とテストの名前をそろえ、各機能の入口には責務、公開 API、関連 ADR への短い案内を置きます。将来の IDE と CLI は実ファイルとこれらの参照から必要な部分を取得できます。全ファイルの対応表を手作業で二重管理する必要はありません。

| 観点 | リファクタリングで維持する境界 |
|---|---|
| 入力 | `SourceLoader` と `load_with` を使って読み込み方を差し替えられる。解析器の内部にエディタの開閉状態を持ち込まない |
| 解析途中の情報 | 編集中に型エラーがあっても、構文解析や DI 解決までの結果を個別に扱える。`CheckedProgram` は検査成功を必要とする処理に使う |
| 問い合わせ | DI 解決結果、宣言位置、診断を構造化したまま扱い、`graph` の表示用テキストを解析し直さずに利用できる |
| 性能 | CLI の増分ビルド用 IR キャッシュと IDE の検索用データを分ける。通常のコンパイルに IDE 専用の索引構築や常駐プロセスを要求しない |

M25.6 ではこの境界を設計とレビューに使います。プロジェクトの常時解析、呼び出しや例外の経路検索、IDE 用キャッシュ、AI 向けの内部 API と CLI コマンドの実装は将来の IDE 開発で扱います。

## M26.1 との境界

JavaScript ES Modules の出力先は `crates/naxus-codegen-js/` です。文字列、数値、DI を使う共通例では、検査後の情報を各バックエンドが読み、実行結果を照合します。ブラウザで利用できない依存の判定は JavaScript 向けの出力条件として扱います。

`CheckedProgram` は Alpha の検査結果に名前と生成条件を与える型です。非同期変換などをどこまで JavaScript と共有できるかは M26.1 の検討事項です。M25.6 では新しい中間表現や共通のバックエンド trait を前提にしません。

構成変更の検証には [Alpha の品質・性能基準](m25-5-verification.md#2026-12-20-再検証) を使います。crate 移動時は `build.rs` のビルド識別対象にも移動先を含め、古い IR が再利用されないことを確認します。
