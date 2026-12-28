# TOOLING-0006 アプリの target から js を外し、Web のビルドで必要な JS を生成する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #55](https://github.com/naxus-lang/naxus-docs/issues/55) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Open |
| 重要度 | High |
| 分類 | プロジェクト設定・ワークスペース |
| 関連工程 | M32.1.1・M32.1.3・M32.4.2・M27.2 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

本体 `902bd45` の `compiler/src/project/manifest.nx` 10–11、156–169、291–305 行と [現行の設計](../../../adr/compiler/0087-browser-rendering.md#パッケージの種別とターゲット)では、アプリの `target` は `native`（既定）か `js` です。`compiler/src/driver/compiler-driver.nx` 48–66 行はアプリの設定で生成先を選びます。`compiler/src/cli/project-cli.nx` 90–96 行は実行と JS 位置情報の可否を、`compiler/src/project/module-target.nx` 9–22 行は依存モジュールの実装をこの設定で判定します。

アプリ `714e99f` の `naxus.workspace.toml` 1–5 行と `apps/{client,server}/naxus.toml` 1–9 行はブラウザ、API と共有モジュール 2 件の構成です。`tools/boundaries.py` 6–12、89–115 行はこの構成を固定しています。移植元 `2a8ad33` は `apps/client/src/server.ts` 272–319 行と `apps/server/src/main.ts` 16–21、147 行で Web 配信と API を別々に起動します。

本体 `60fd9b3` の `compiler/examples/browser-routing` を開発 SDK（`0.1.0-alpha.2`）で検査・ビルドし、次の差を確認しました。ブラウザでの動作と Tailwind CLI の実行は未検証です。

- 外枠の `selector` を省いた例と、入口 HTML の `id="app"` を外して `<app-root>` を一つまたは二つ置いた例はいずれも成功します。各例の `main.mjs` は変更前と同一で、`nxMount("app")` と `getElementById(id)` を使います。
- `styleUrl` を省いた場合、存在しない `./app.css` を指定した場合、同ファイルを置いた場合のいずれも成功し、生成 JS は同一です。`compiler/src/template/templates.nx` は Desktop の場合に CSS ファイルを解決します。
- 外部 HTML の `class` に `md:gap-6` や `hover:bg-blue-700` を書くと生成 JS に名前が残ります。入口 HTML から参照した CSS に `@import "tailwindcss";` を書いても、出力先に CSS は生成されません。

同じ開発 SDK の Native 用の最小例で、`struct SizeOptions { width: int; minWidth?: int; }` を明示的に初期化して検査・ビルドした結果です。

| 操作 | 現行の結果 |
|---|---|
| `width` だけを指定し、`width` を読む | 成功。`minWidth` に `null` が入ることは確認できない |
| `minWidth` に `800` または `null` を指定する | `missing or extra fields` |
| 省略した `minWidth` を読む、または `null` と比較する | `unknown field` |

本体 `60fd9b3` の `compiler/src/semantic/body/layouts.nx` 269–278 行では `Optional` を検出しますが、通常のフィールドを扱う分岐の対象は `Property` と `Variant` です。[ウィンドウ設定](../../../packages/desktop.md#windowoptions)にも使うため、通常の構造体で省略・指定・読み取りを一貫して扱える必要があります。

同版の `compiler/examples/store-desktop/main.nx` は `mount<SearchComponent>()` の後に `0.0` を返します。`compiler/src/codegen/desktop/desktop-emitter.nx` 147–149 行は起動処理をこの並びに制限しています。

## 影響範囲

現在の `apps/client/main.nx` 1–11 行はブラウザで画面をマウントします。`target = "js"` の行だけを消しても、Native の Web サーバーを起動し、同じアプリ内の画面から JS を生成する経路はできません。[SSR の試作](../../../packages/router.md)も JS アプリの検査結果を Native に渡す手順です。既存の JS 単独の例（`compiler/examples/js-calculation/naxus.toml` 4 行）とモジュール選択試験（`compiler/scripts/bootstrap/test-js.py` 40–92 行）にも移行の影響があります。

## 改善案

1. **M32.1.1**　[移行方針](../../../ROADMAP.md#m321-アプリとモジュール)に従い、アプリの `target` は互換受理せず廃止します。標準ライブラリの画面登録をたどり、別のブラウザ入口や `[web]` の設定は求めません。[JS 生成とデバッグ](../../../adr/compiler/0087-browser-rendering.md#m32-の-js-生成とデバッグ)の設計に従い、JS 生成器を Web とコンパイラの内部試験で使用します。モジュールの実行先別の設定を廃止し、[標準ライブラリとコンパイラで実行先の差を扱います](../../../adr/compiler/0087-browser-rendering.md#m32-の標準ライブラリと実装選択)。一般のモジュール用の切り替え規則は追加しません。[外部ライブラリのリンク条件](../../../adr/compiler/0087-browser-rendering.md#m32-の外部ライブラリと配布)を維持し、[ワークスペースとモジュールの旧設定](../../../tooling/package-manager.md#m32-のワークスペースと旧設定の診断)は互換期間なしで拒否します。
2. **M32.1.3**　合意後に本体・SDK が Native の起動処理とブラウザで動く処理をそれぞれ検査し、後者がある場合だけ既存の JS 生成器を呼びます。標準機能の実装と依存の検査、診断位置、増分ビルドと開発時の更新を実行先ごとに検証します。静的配信、SPA、SSR は Web で利用する機能として組み合わせます。
3. **M32.4.2**　`apps/client` に Native の Web サーバーの入口と既存のブラウザ画面を置きます。`apps/server` は独立した Native の API サーバーを維持します。配信動作は WEB-0008、最終的な資産の組み立ては TOOLING-0004、動的 SSR は WEB-0011 で扱います。

## 解決条件と検証方法

- [構造体の初期化](../../../language/syntax.md#m32-の構造体の初期化)で型名を明示する場合と省略する場合を比較します。Native と JS で省略、明示した `null`、値の指定と読み取りを照合し、`0`、`false`、空文字が失われないことを確認します。期待型がない場合、必須項目の不足、未知・重複項目、型違いは CLI と LSP の診断位置を比較します。
- [Desktop の起動例](../../../packages/desktop.md#最初のウィンドウを開く)で事前処理、早期終了、引数なしの起動、個別設定を検証します。`DesktopHost` をほかの種別から直接または間接に使うとコンパイルエラーになることも確認します。
- [Web の描画先](../../../packages/browser.md#m32-の-web-画面の配置)を一か所と二か所で検証します。インスタンスの状態は独立し、URL とアプリ共有の Store は一致すること、初期 HTML の再開時に二重に生成しないことを確認します。外枠の `selector` 欠落と入口 HTML の一致なしをそれぞれ検査し、静的配信だけなら配置を求めません。
- [入口の比較](../../../adr/compiler/0087-browser-rendering.md#m32-の入口の比較)に沿って静的サイト、対話型 Web、API、Desktop、CLI、共有モジュールを照合します。[公開ファイルと画面の競合](../../../packages/browser.md#m32-の静的ファイル配信)は固定パスと型付き引数の両方で検証し、検査とビルドの診断位置が一致することを確認します。
- [同一パスの候補](../../../packages/router.md#同一パスの候補と-canmatch)は複数の Guard が許可する場合、全候補が拒否する場合、無条件の候補を先に置いた場合、型が異なる場合を検証します。[記事ルートの親の秒数](../../../packages/router.md#描画設定の継承)を変更し、継承した画面だけに反映されること、別表に移しても明示した SSR が変わらないことを確認します。`revalidate` 単独、0、負数、小数、文字列、Client・Static との併記はコンパイルエラーです。
- [専用 CSS の例](../../../language/templates.md#m32-の-web-コンポーネントの-css)で、同じ CSS を一度だけ読み込み、二か所の余白が異なること、子の内部の同名クラスには直接適用されないことを確認します。ファイル欠落時は検査・ビルドともに失敗し、遅延画面では表示前に必要な CSS がそろうことを検証します。
- 関連する [M32.4.1.1](../../../ROADMAP.md#m324-web-配信と通信) で [Tailwind の導入](../../../tooling/cli.md#m32-の-tailwind-css-の導入)を新規・既存サイトで確認します。再実行時の重複、既存ページの余白、別環境での固定版の復元、未登録ツールとチェックサム不一致の拒否を検証します。静的配信と CSR の遷移後の両方でスタイルが適用されること、クラス削除後に増分とクリーンな Release で CSS が一致すること、非利用時にツールを取得・起動しないことを確認します。

- [旧記法と診断](../../../adr/compiler/0087-browser-rendering.md#m32-の旧記法と診断)に従い、設定ファイルが正しい例で旧デコレータ、旧画面登録、旧起動 API を個別に拒否します。通常の CLI の `App.run()` は成功し、廃止後の `naxus dev` は `debug` を起動せずに失敗することを確認します。
- 同じ SDK とソースで CLI と LSP が入口、公開名、エラーの位置と理由について一致することを確認します。旧ソースや旧コマンドに移行専用の診断は設けません。
- [アプリ種別の判定](../../../tooling/package-manager.md#m32-のモジュール移行方針未実装)で、同種・異種のデコレータの重複、複数の入口、`run()` の欠落、パッケージの公開宣言との兼用を拒否します。型の import だけで CLI の判定が変わらないことも確認します。
- [起動用の型の利用制限](../../../adr/compiler/0087-browser-rendering.md#m32-のアプリ種別と起動処理)を Web・API・Desktop の直接注入とサービス経由の両方で確認します。宣言漏れや種別の不一致では利用箇所と依存経路を示し、CLI からの低水準の `Http.serve()` は許可します。
- [API の起動例](../../../packages/http.md#m32-の-api-アプリの起動)で、設定が正しい場合はログ出力と初期化の後で待受を開始し、不正な場合は待受を開始せずに終了することを確認します。起動処理を通常のメソッドに分けた場合も同じ結果になり、どちらの終了経路でも開始済みの資源が解放されることを検証します。
- API アプリでパッケージ内の Controller が登録され、テスト用ソースや外部パッケージの Controller は自動登録されないことを確認します。旧登録一覧を用意せずに HTTP メソッドと最終パスの重複を検出します。
- [現行の検査とビルド](../../../tooling/package-manager.md#開発版のアプリケーションとモジュールm2611)と比較し、旧 `target` は両方の値を拒否します。`native` には設定の削除、ブラウザ画面を持つ `js` には Web への画面登録を案内します。一般向けに JS だけを出力する操作は案内しません。
- [入口の宣言による種別の判定](../../../tooling/package-manager.md#m32-のモジュール移行方針未実装)でアプリケーションと共有モジュールを区別します。旧 `type`・`target`・`entry` の診断をまとめて表示し、`compiler/contracts/inputs/alternate` のように旧入口と標準位置の実体が異なる例で、別のプログラムへの切り替えを招く削除案を出さないことを確認します。
- 旧 `[members]` を拒否し、`[packages]` への変更後も登録名、相対パス、`workspace:` の依存先と `--package` の選択結果が変わらないことを確認します。
- 旧モジュール設定は片側だけ、両方が同じ場所、異なる場所、外部リンク指定ありの各例で診断を確認します。異なる実装では両方の参照先を表示し、どの例でも検査前後の設定ファイルとソースが一致することを確認します。
- 画面のない `compiler/examples/js-calculation` の計算結果をコンパイラの内部試験で Native と JS の間で照合します。JS で Native 専用の処理を拒否することも確認します。
- 同じ一般モジュールから標準機能を呼び、Native と JS を交互にビルドします。変更後も実行先ごとの結果がクリーンビルドと一致すること、必要な実装が欠けた場合は別の実装や古い生成物を使わず診断することを確認します。
- アプリ側のリンク指定なしで、複数の呼び出し元から同じ外部ライブラリを使う場合は一度だけリンクし、未使用ならリンクしないことを確認します。JS には Native ライブラリをリンクせず、Native 専用処理への依存を診断します。[PostgreSQL の例](../../../tooling/package-manager.md#m32-の外部ライブラリの利用)では Web サーバーの利用制限も確認します。
- `[libraries]` の OS 別配列が既定値を置き換えることを確認します。静的版と動的版で同名の `.lib` を用意し、相対パスによる選択、名前のみの競合、指定先の欠損を検証します。
- [公開条件](../../../tooling/package-manager.md#m32-の公開レジストリへの登録条件)について、SDK 管理外のリンクがある版と、制約に合う公開版がない通常依存を拒否し、標準 API 経由の利用は許容することを確認します。
- [非公開パッケージ](../../../tooling/package-manager.md#m32-の非公開パッケージと自動同梱)をローカルレジストリから別の環境にインストールします。各対応 OS で作者の作業ディレクトリや探索パスの手動設定に頼らず、間接依存を含めて起動できること、同梱漏れと同名異内容の競合を診断することを確認します。
- 静的サイトと API は JS 生成を行わず、対話画面がある Web アプリだけが一度のビルドで Native 実行ファイルとブラウザ用 JS を出力します。画面の削除後は古い JS が残らず、サーバー専用の依存や秘密が公開物に混入しないことを確認します。
- [開発開始を `naxus debug` に統一](../../../tooling/cli.md#m32-の開発とビルド)し、Web では保存後の増分更新と HMR を確認します。遅延読み込みを含め、`debug` と通常の `build` で生成した JS の停止位置が同じ版のソースと一致し、JS を生成しなければマップも生成しないことを検証します。
- Debug の直後に `build --release` を実行し、マップを生成しないこと、配布物に古いマップ、埋め込みマップ、参照が残らないことをクリーンビルドと比較します。
- `apps/client`・`apps/server` と `contracts`・`error-code` の 4 メンバーで個別の検査・ビルド・起動を確認します。通常・開発用ともアプリ間の import、非公開名への依存、循環、未指定の資産取り込みを拒否し、SDK とアプリ固有の検査を区別します。
