# M25.6 コンパイラ構成の比較評価

## M25.6.9 の最終評価

**責務の明確さは設計時の見込みに達しました。ディレクトリの探索性と AI による実装箇所の特定には改善の余地があります。** [総合評価](m25-6-final.md)では、M25.6.8d（`328b7b0`）の隔離コピーで実際に変更を加え、Alpha と現行版に独立したセッションを 4 つずつ割り当てて探索を比較しました。

△は改善余地が大きい項目、○は基本的な分担ができている項目、◎は構成上の強みです。記号は設計上の判断です。Alpha の AI 欄はソースを読んだ当初の見立てで、実測した初回正答率は [両版の探索結果](m25-6-final.md#正答率と読み込み量)を参照してください。

| 評価項目 | Alpha | 見込み | 中間 | 最終 | 根拠と残る課題 |
|---|:---:|:---:|:---:|:---:|---|
| 責務の明確さ | △ | ◎ | ○ | ◎ | `project`、`driver`、`native` の分担を定め、並列数の上限を Rust 側で一元化しました。SDK の Python 側は別定義ですが、片側だけ変更すると試験が検出します |
| ディレクトリの探索性 | △ | ◎ | ○ | ○ | 解析と LLVM の `async_flow` を同じ機能名で引けます。案内は 13 機能です。境界をまたぐ試験はディレクトリ名だけでは見落とす例がありました |
| 意味解析の独立性 | ○ | ◎ | ◎ | ◎ | 診断の編集が CLI と未開封の依存先の LSP 診断に同じ位置で反映されました。構文解析との依存方向も検査しています。全診断の網羅比較はしていません |
| コード生成の独立性 | △ | ◎ | ◎ | ◎ | LLVM の命令選択を専用試験で検出し、LLVM だけの編集で増分 IR が失効しました。別の出力先での独立性は未検証です |
| 解析結果の再利用 | △ | ○ | ○ | ○ | 選択済みの呼び出し先を LLVM から参照できます。8b では通常 54 例中 39 例で `ResolvedDi` 全体の複製を回避しました。残る 15 例では配置追加か定数畳み込みで複製します |
| 複数バックエンドへの対応 | △ | ○ | ○ | ○ | 非同期再開の規約を共有し、ネイティブ固有の表現は LLVM 側に置きました。`ResolvedDi` の公開範囲と型配置への依存は M26.1 の JavaScript 出力で確認します |
| IDE との連携基盤 | ○ | ○ | ○ | ○ | 保存済みの依存先と編集中の構文診断を確認しました。未保存の型エラーには保存が必要な例があります。永続索引と編集内容を重ねた全体解析は未実装です |
| AI による実装箇所の特定 | △ | ◎ | 未測定 | ○ | 最初の実装先は両版 4/4、テストは Alpha 4/4、現行 3/4 でした。初回に両方正解した 3 課題では入口までの情報量が減りましたが、全調査で開いたファイル数は増えました |

[中間評価後の変更](m25-6-architecture.md#中間評価後の構造改善と検証)で、非同期再開の生成側と利用側を同じ名前で探せるようになりました。今後は機能別案内から、言語をまたぐ境界値試験や失敗経路の試験をどこまで選べるかを確認します。

## Alpha の現状と M25.6 の見込み

**M25.6.7 の評価**　意味解析と LLVM 生成をそれぞれ独立して変更・検証できました。その後、[M25.6.7a〜7c の検証](m25-6-verification.md#m2567a7c-の部分的セルフホスティング)で Rust 版の比較ツールを整え、Naxus 製パーサーが自身の実装全件を解析できることを確認しました。[中間評価の実験と判断](m25-6-review.md)に、比較ツールの不足、AI が調査する範囲、M26.1 までに確認する依存関係をまとめました。

Go、Rust、Clang、GCC は比較に使ったソースのコミットをリンクに固定しています。比較するのは変更箇所の見つけやすさ、言語規則の共有、依存方向、テストの置き場所です。各コンパイラの速度や実装品質の順位は扱いません。

Alpha は `v0.1.0-alpha.1`（`1991c10`）のソースを読んだ評価、見込みは [設計時](m25-6-architecture.md)の予想です。中間評価は 2026-12-20 の M25.6.7 作業ツリーに対する変更実験とソース調査に基づきます。

| 評価項目 | Alpha | M25.6 の見込み | M25.6.7 中間評価 | 判断の根拠 |
|---|:---:|:---:|:---:|---|
| 責務の明確さ | △ | ◎ | ○ | LLVM から CLI の引数処理がなくなりました。並列数の上限は CLI、ローダー、分割ビルドに重複しています。 |
| ディレクトリの探索性 | △ | ◎ | ○ | コマンドや演算の実装とテストを追えます。非同期の再開情報は 12 ファイルに分散し、生成側と利用側で名前も異なります。 |
| 意味解析の独立性 | ○ | ◎ | ◎ | 診断の変更が CLI と LSP の同じ位置に反映され、構文解析から意味解析への逆依存も検出できました。 |
| コード生成の独立性 | △ | ◎ | ◎ | LLVM の命令選択に入れた誤りを専用の IR 試験で検出しました。型検査は成功し、LSP は LLVM に依存しません。 |
| 解析結果の再利用 | △ | ○ | ○ | オーバーロードの専用入力では 4,000 回すべてで再利用しました。実例で効果が及ぶ範囲は限定的です。 |
| 複数バックエンドへの対応 | △ | ○ | ○ | LLVM を独立 crate に分離しました。`ResolvedDi` の公開範囲と型配置の前提は M26.1 の JavaScript 出力で検証が必要です。 |
| IDE との連携基盤 | ○ | ○ | ○ | 保存済みであれば未開封の依存先にも診断が届きます。未保存の式の型エラーは保存まで検出できない例がありました。 |
| AI による実装箇所の特定 | △ | ◎ | 未測定 | 検索で得られるソース量を比較しました。独立セッションでの正答率と入力トークン数の比較が残っています。 |

Alpha の△六つには共通の原因があります。例えば CLI と LLVM が同じ引数を扱うと、責務の明確さ、コード生成の独立性、実装箇所の特定に同時に影響します。記号の個数を足してコンパイラ全体の点数に換算することはできません。

## 一つの演算を追ってみる

例えば、整数を右にずらす `x >> n` には、式が言語として正しいかを調べる処理と、符号に応じて命令を選ぶ処理があります。前者の診断を直す人と後者の命令を直す人が、それぞれ適切な場所にたどり着けるかを調べました。各言語で許されるシフト幅や診断の条件は異なります。

| 対象 | 式の検査を調べる入口 | 命令の選択を調べる入口 |
|---|---|---|
| Go gc | [types2/expr.go の shift](https://github.com/golang/go/blob/203c30e5a71d9c7be4c271af79364a1120c6c541/src/cmd/compile/internal/types2/expr.go#L643-L688) | [ssagen/ssa.go の符号別の演算](https://github.com/golang/go/blob/203c30e5a71d9c7be4c271af79364a1120c6c541/src/cmd/compile/internal/ssagen/ssa.go#L2849-L2856)、[ARM64 の変換規則](https://github.com/golang/go/blob/203c30e5a71d9c7be4c271af79364a1120c6c541/src/cmd/compile/internal/ssa/_gen/ARM64.rules#L166-L182) |
| Rust rustc | [rustc_hir_typeck の二項演算検査](https://github.com/rust-lang/rust/blob/3e298fb584504446fb68c1a92369b39ae1013aae/compiler/rustc_hir_typeck/src/op.rs#L88-L110) | [rustc_codegen_ssa の符号判定](https://github.com/rust-lang/rust/blob/3e298fb584504446fb68c1a92369b39ae1013aae/compiler/rustc_codegen_ssa/src/mir/rvalue.rs#L973-L988)、[LLVM への変換](https://github.com/rust-lang/rust/blob/3e298fb584504446fb68c1a92369b39ae1013aae/compiler/rustc_codegen_llvm/src/builder.rs#L557-L563) |
| C++ Clang | [Sema の CheckShiftOperands](https://github.com/llvm/llvm-project/blob/1cee6e26fc8f9bb57516bde3f69b4158776f3be0/clang/lib/Sema/SemaExpr.cpp#L12639-L12694) | [CodeGen の EmitShr](https://github.com/llvm/llvm-project/blob/1cee6e26fc8f9bb57516bde3f69b4158776f3be0/clang/lib/CodeGen/CGExprScalar.cpp#L5206-L5232) |
| C++ GCC | [cp/typeck.cc の型・幅の検査](https://github.com/gcc-mirror/gcc/blob/62cf867de1fe0c3991efe36c5d3b52666897c41b/gcc/cp/typeck.cc#L6062-L6110) | [expr.cc での展開](https://github.com/gcc-mirror/gcc/blob/62cf867de1fe0c3991efe36c5d3b52666897c41b/gcc/expr.cc#L10991-L11010)、[expmed.cc の演算選択](https://github.com/gcc-mirror/gcc/blob/62cf867de1fe0c3991efe36c5d3b52666897c41b/gcc/expmed.cc#L2755-L2768) |
| Naxus Alpha | [sem/types.rs の定数シフト幅の検査](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/crates/naxus-syntax/src/sem/types.rs#L1305-L1318) | [codegen/numeric.rs の実行時検査と命令選択](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/src/codegen/numeric.rs#L140-L151) |

**Naxus の実行確認**　macOS arm64 用の Alpha SDK を一時プロジェクトで実行しました。`u8(1) >> 8` は `check` が終了コード 1 で拒否しました。`i32(-8)` と `u32(8)` を変数に入れてそれぞれ 2 ビット右シフトすると、生成 IR は順に `ashr i32` と `lshr i32` で、Debug と Release はどちらも `-2`、`2` を出力して正常終了しました。ほかの四つのコンパイラはソースを調査しました。

この例では Naxus にも適切な境界があります。コンパイル時に判定できる定数の診断は [primitives.rs](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/crates/naxus-syntax/tests/primitives.rs#L130-L145) で、実行時に決まる幅の異常系は [test-values.py](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/scripts/test-values.py#L607-L610) で確認できます。M25.6.7 では `crates/naxus-syntax/spec/primitives.spec.rs` と `crates/naxus-codegen-llvm/spec/numeric.spec.rs` で、定数の診断と符号別の命令を個別に確認できます。

## 各コンパイラから取り入れる点

### Go からはコマンドとコンパイル処理の分担

Go では [cmd/go の test](https://github.com/golang/go/blob/203c30e5a71d9c7be4c271af79364a1120c6c541/src/cmd/go/internal/test/test.go#L47-L60) や [build](https://github.com/golang/go/blob/203c30e5a71d9c7be4c271af79364a1120c6c541/src/cmd/go/internal/work/build.go#L25-L46) と、[cmd/compile のコンパイル処理](https://go.dev/src/cmd/compile/README)を分けています。コンパイラの内部は [syntax、types2、noder、ssagen などのパッケージ](https://go.dev/src/cmd/compile/internal/) に分かれます。

Naxus も `test` に固有の探索やレポートはコマンド側に置きます。`build`、`run`、`spec` がアプリを生成するときは同じ関数を呼びます。バイナリを分割する必要はありません。

### Rust からは各段階でそろった名前と、検査結果の参照方法

rustc は[構文の種類に合わせた命名を処理段階をまたいで使います](https://rustc-dev-guide.rust-lang.org/overview.html)。例えば式に関する処理を各段階の `expr` から探せます。さらに、[TypeckResults](https://github.com/rust-lang/rust/blob/3e298fb584504446fb68c1a92369b39ae1013aae/compiler/rustc_middle/src/ty/typeck_results.rs#L29-L43) は、型が決まって初めて解決できる呼び出し先を保持します。[問い合わせごとのキャッシュと依存追跡](https://rustc-dev-guide.rust-lang.org/query.html)も備えています。

Naxus ではまず `numeric`、`di`、`overload` などの語を実装、テスト、開発資料でそろえます。呼び出し先を繰り返し選んでいる経路では、一度決めた結果を後段から参照できるかを試します。全式の永続キャッシュや rustc と同じ数の crate を導入する必要性は、今回の調査からは確認できません。

### Clang からは LLVM 生成の状態管理と IDE の独立性

[Clang のライブラリ構成](https://github.com/llvm/llvm-project/blob/1cee6e26fc8f9bb57516bde3f69b4158776f3be0/clang/lib/CMakeLists.txt#L10-L33)には Lex、Parse、AST、Sema、CodeGen、Driver、Tooling があります。LLVM コード生成では [CodeGenModule](https://github.com/llvm/llvm-project/blob/1cee6e26fc8f9bb57516bde3f69b4158776f3be0/clang/lib/CodeGen/CodeGenModule.h#L332-L342) が関数をまたぐ状態を、[CodeGenFunction](https://github.com/llvm/llvm-project/blob/1cee6e26fc8f9bb57516bde3f69b4158776f3be0/clang/lib/CodeGen/CodeGenFunction.h#L262-L305) が個々の関数の状態を扱います。[clangd の索引](https://clangd.llvm.org/design/indexing)は、編集中のファイルとプロジェクト全体の情報を合わせて参照できます。

Naxus への応用では、文字列定数の一覧はモジュール単位、一時変数と分岐先の採番は関数単位とします。IDE の索引は利用者側で管理し、通常ビルドには全プロジェクトの索引構築を要求しません。

### GCC からは言語固有の変換と共通処理を分ける判断

GCC には [言語別のフロントエンド](https://gcc.gnu.org/onlinedocs/gccint/Front-End.html) と、複数の言語から使う [GIMPLE](https://gcc.gnu.org/onlinedocs/gccint/GIMPLE.html) などの共通表現があります。C++ 固有の木を変換する処理も [gcc/cp/](https://github.com/gcc-mirror/gcc/blob/62cf867de1fe0c3991efe36c5d3b52666897c41b/gcc/cp/cp-gimplify.cc#L1-L25) にあります。

Naxus では、一つの言語から LLVM と将来の JavaScript を出力します。まず非同期の中断・再開、例外時の解放、Interceptor の順序など、複数の出力先に共通する規則を識別します。新しい中間表現は、両方の出力先で同じ変換が必要になった時点で評価できます。

## M25.6 の設計に反映した点

### 1. 検査結果のどの部分を誰が使うかを決める

優先度が最も高い点です。Alpha の [ResolvedDi](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/crates/naxus-syntax/src/sem/di.rs#L26-L47) は、DI の生成順のほか、クラス、型配置、所有権、並列処理、警告を持ちます。`naxus-syntax/src` の Rust ファイル 69 本のうち 22 本にこの型名が登場します。DI という名前から、数値の型検査や所有権に関わるデータまでここにあるとは判断しにくい構成です。

`CheckedProgram` は検査済みであることを保証します。全利用者が `checked.di().classes` のように内部の表を直接操作する設計では、現在の依存が残ります。まず内部の格納方法は保ち、利用側に必要な情報を読み取り専用の関数で公開します。

| 利用側 | 知りたい情報 |
|---|---|
| `graph` | DI の解決順、スコープ、配置。意味解析の成功は不要 |
| LLVM のメソッド呼び出し | 対象メソッド、引数と戻り値の型 |
| LLVM の値の配置 | フィールドの型、サイズ、アラインメント |
| LSP | 宣言位置や診断。検査途中の情報も使う |

最初にオーバーロードを検証しました。Alpha の[意味解析](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/crates/naxus-syntax/src/sem/overload.rs#L130-L154)と[オブジェクト呼び出しの LLVM 生成](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/src/codegen/object.rs#L235-L253)は同じ選択関数を使っています。M25.6.7 では選択規則を一か所に保ち、検査で解決したメソッドを LLVM が参照します。[再利用の回数](m25-6-review.md#検査結果をどこまで再利用できるか)と[所要時間・メモリ](m25-6-verification.md)を確認しました。

### 2. コマンドラインの解釈を一か所にする

Alpha は [main.rs](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/src/main.rs#L329-L350) と [codegen/output.rs](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/src/codegen/output.rs#L24-L56) の両方でオプション名を認識します。例えば `--parse-jobs` はパースの並列数の指定ですが、LLVM 側もこの引数を読み飛ばす方法を知っています。

共通の引数処理と表示は `cli/`、各コマンド固有の解釈は `cli/commands/` が担当し、`driver/` から LLVM には型の付いた設定だけを渡します。`project/` はマニフェストの言語規則を再実装せず、共有の `manifest` を利用します。

### 3. LLVM のファイル分割と状態の分離を別々に進める

[FnEmit](https://github.com/naxus-lang/naxus-compiler/blob/1991c10e61e7031d3039a9dbe5b4239864167009/src/codegen.rs#L1369-L1402) は 32 フィールドを持ち、`src/` の 17 ファイルに型名が登場します。ファイル数は影響範囲の手掛かりです。全ファイルが全状態に依存するという意味ではありません。

M25.6.7 ではモジュール単位の処理を `module/`、基本ブロックと採番を `function/blocks.rs`、JSON を `builtin/json.rs` に分けました。`FunctionEmitter` には 29 フィールドが残っています。トランザクション、非同期再開、解放処理は状態の開始・終了と異常経路のテストを基に、さらに分離できるかを判断します。

### 4. 最小限の構成から増やす

以下は M25.6.7 の作業ツリーから変更先を探すための抜粋です。各コマンドは単一ファイルから始め、実装とテストが複数に分かれるものだけをディレクトリにします。

```text
naxus-compiler/
├── src/
│   ├── main.rs
│   ├── cli/commands/             check.rs、compile.rs、run.rs、test/
│   ├── project/                  設定の適用、出力先の決定
│   ├── driver/                   共通の手順、差分処理、成果物の管理、計測
│   └── native.rs                 ネイティブ生成とリンク
├── spec/                         CLI とプロジェクトの外部仕様（Rust）
├── crates/
│   ├── naxus-syntax/             CLI と LSP で共有
│   │   ├── src/analysis/         各段階の入口と結果の参照
│   │   ├── src/sem/              numeric、di、overload などの規則
│   │   └── spec/                 公開 API による言語仕様と診断の検査
│   └── naxus-codegen-llvm/       LLVM IR を生成する独立 crate
│       ├── src/module/           関数間で共有する情報
│       ├── src/function/         一つの関数で使う状態
│       ├── src/expression/       式の命令生成
│       ├── src/numeric.rs        数値演算の命令選択
│       └── spec/                 生成 IR の特性
└── examples/compiler-mini/self/  Naxus 製パーサー
    ├── naxus.toml
    ├── src/                      実装と隣接する *.test.nx
    └── spec/                     外部仕様を検査する **/*.spec.nx
```

**VSA の適用範囲**　テストの JUnit 出力はコマンド機能の中で完結します。一方、演算子の仕様が変われば診断、LLVM、将来の JavaScript にも影響します。こうした機能は各段階で同じ名前を使い、[実装とテストの配置](m25-6-architecture.md#単体テストと外部仕様テストの配置)から変更箇所を絞り込みます。言語規則の実装は解析器に一つだけ置きます。

## どの段階で構成を採用できるか

| 試す変更 | 合格の目安 |
|---|---|
| シフト幅の診断を修正 | 解析器と診断テストで完結し、CLI と LSP が同じ位置を返す |
| LLVM の命令選択を修正 | LLVM 側とそのテストで完結し、型検査や LSP の変更が不要 |
| パースの並列数の指定を変更 | CLI と該当する入力処理で完結し、LLVM が CLI の引数名を知らなくてよい |
| LLVM を独立 crate に移動 | CLI への逆依存がなく、ビルド識別子が新しいソースを含み、キャッシュと[性能基準](m25-5-verification.md#m256-の比較基準)を満たす |
| テストを移動 | Cargo のターゲット、テスト一覧と除外対象が一致し、Naxus 製パーサーで単体テストと仕様テストを別々に探索できる |
| 複数の違反を含む入力を繰り返し解析 | 通常・並列・増分で同じ違反が同じ位置に現れ、同一版の CLI と LSP の診断が対応する |
| Naxus 製パーサーの対応範囲を拡張 | 同一入力で Rust 版と照合でき、普段のビルドや LSP が二つのパーサーを実行しない |

最初の三つは人間と AI が変更先を判断できるかの確認にも使えます。[M25.6.9 の探索試験](m25-6-final.md#ai-による探索)では、実装とテストを両方正しく特定した課題に限って読み込み量を比較しました。

セルフホスティングの到達判定は別に行います。Rust も[前段のコンパイラで次のコンパイラをビルド](https://rustc-dev-guide.rust-lang.org/building/bootstrapping/what-bootstrapping-does.html)します。Naxus は [パーサー自身のソースを処理できること](m25-6-verification.md#m2567a7c-の部分的セルフホスティング)を確認しました。コンパイラ自身の再ビルドは今後の段階です。
