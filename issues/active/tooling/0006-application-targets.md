# TOOLING-0006 アプリの target から js を外し、Web のビルドで必要な JS を生成する

| 項目 | 内容 |
|---|---|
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

## 影響範囲

現在の `apps/client/main.nx` 1–11 行はブラウザで画面をマウントします。`target = "js"` の行だけを消しても、Native の Web サーバーを起動し、同じアプリ内の画面から JS を生成する経路はできません。[SSR の試作](../../../packages/router.md)も JS アプリの検査結果を Native に渡す手順です。既存の JS 単独の例（`compiler/examples/js-calculation/naxus.toml` 4 行）とモジュール選択試験（`compiler/scripts/bootstrap/test-js.py` 40–92 行）にも移行の影響があります。

## 改善案

1. **M32.1.1**　[移行方針](../../../ROADMAP.md#m321-アプリとモジュール)に従い、アプリの `target` は互換受理せず廃止します。標準ライブラリの画面登録をたどり、別のブラウザ入口や `[web]` の設定は求めません。JS 単独出力はコンパイラの機能として維持します。モジュールの `[target.js]` を廃止し、[標準ライブラリとコンパイラで実行先の差を扱います](../../../adr/compiler/0087-browser-rendering.md#m32-の標準ライブラリと実装選択)。一般のモジュール用の切り替え規則は追加しません。[外部ライブラリのリンク条件](../../../adr/compiler/0087-browser-rendering.md#m32-の外部ライブラリと配布)を維持し、旧設定に代わる書式と移行診断を決めます。
2. **M32.1.3**　合意後に本体・SDK が Native の起動処理とブラウザで動く処理をそれぞれ検査し、後者がある場合だけ既存の JS 生成器を呼びます。標準機能の実装と依存の検査、診断位置、増分ビルドと開発時の更新を実行先ごとに検証します。静的配信、SPA、SSR は Web で利用する機能として組み合わせます。
3. **M32.4.2**　`apps/client` に Native の Web サーバーの入口と既存のブラウザ画面を置きます。`apps/server` は独立した Native の API サーバーを維持します。配信動作は WEB-0008、最終的な資産の組み立ては TOOLING-0004、動的 SSR は WEB-0011 で扱います。

## 解決条件と検証方法

- [現行の検査とビルド](../../../tooling/package-manager.md#開発版のアプリケーションとモジュールm2611)と比較し、旧 `target = "native"` は設定の削除、旧 `target = "js"` は画面登録または JS 単独出力への移行を案内して拒否します。単独出力でも Native 専用処理を拒否し、既存の計算例の出力を照合します。
- 同じ一般モジュールから標準機能を呼び、Native と JS を交互にビルドします。変更後も実行先ごとの結果がクリーンビルドと一致すること、必要な実装が欠けた場合は別の実装や古い生成物を使わず診断することを確認します。
- アプリ側のリンク指定なしで、複数の呼び出し元から同じ外部ライブラリを使う場合は一度だけリンクし、未使用ならリンクしないことを確認します。JS には Native ライブラリをリンクせず、Native 専用処理への依存を診断します。[PostgreSQL の例](../../../tooling/package-manager.md#m32-の外部ライブラリの利用)では Web サーバーの利用制限も確認します。
- 静的サイトと API は JS 生成を行わず、対話画面がある Web アプリだけが一度のビルドで Native 実行ファイルとブラウザ用 JS を出力します。画面の削除後は古い JS が残らず、サーバー専用の依存や秘密が公開物に混入しないことを確認します。
- `apps/client`・`apps/server` と `contracts`・`error-code` の 4 メンバーで個別の検査・ビルド・起動を確認します。通常・開発用ともアプリ間の import、非公開名への依存、循環、未指定の資産取り込みを拒否し、SDK とアプリ固有の検査を区別します。
