# TOOLING-0006 アプリの target から js を外し、Web のビルドで必要な JS を生成する

| 項目 | 内容 |
|---|---|
| 状態 | Open |
| 重要度 | High |
| 分類 | プロジェクト設定・ワークスペース |
| 関連工程 | M27.2・M27.14.1・M27.14.2・M27.14.4 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

本体 `902bd45` の `compiler/src/project/manifest.nx` 10–11、156–169、291–305 行と [現行の設計](../../../adr/compiler/0087-browser-rendering.md#パッケージの種別とターゲット)では、アプリの `target` は `native`（既定）か `js` です。`compiler/src/driver/compiler-driver.nx` 48–66 行はアプリの設定で生成先を選びます。`compiler/src/cli/project-cli.nx` 90–96 行は実行と JS 位置情報の可否を、`compiler/src/project/module-target.nx` 9–22 行は依存モジュールの実装をこの設定で判定します。

アプリ `714e99f` の `naxus.workspace.toml` 1–5 行と `apps/{client,server}/naxus.toml` 1–9 行はブラウザ、API と共有モジュール 2 件の構成です。`tools/boundaries.py` 6–12、89–115 行はこの構成を固定しています。移植元 `2a8ad33` は `apps/client/src/server.ts` 272–319 行と `apps/server/src/main.ts` 16–21、147 行で Web 配信と API を別々に起動します。

## 影響範囲

現在の `apps/client/main.nx` 1–11 行はブラウザで画面をマウントします。`target = "js"` の行だけを消しても、Native の Web サーバーを起動し、同じアプリ内の画面から JS を生成する経路はできません。[SSR の試作](../../../packages/router.md)も JS アプリの検査結果を Native に渡す手順です。既存の JS 単独の例（`compiler/examples/js-calculation/naxus.toml` 4 行）とモジュール選択試験（`compiler/scripts/bootstrap/test-js.py` 40–92 行）にも移行の影響があります。

## 改善案

1. **M27.14.1**　Web アプリは Native を既定とし、アプリの選択肢から `js` を外す方針で検討します。利用者が Web の設定にブラウザの入口を明示する案は依存を追いやすく、登録が必要です。標準ライブラリへの画面登録から導く案は重複を減らせますが、生成対象の判定と診断が複雑になります。公開ディレクトリと資産の配置、旧設定を警告付きで一時受理する案と移行先を示して拒否する案の影響を提示します。既存の JS 単独利用とモジュールの `[target.js]` の扱いも区別し、仕様変更前に利用者の回答を待ちます。
2. **M27.14.2**　合意後に本体・SDK が Native の起動処理とブラウザで動く処理をそれぞれ検査し、後者がある場合だけ既存の JS 生成器を呼びます。依存モジュールの実装選択、診断位置、増分ビルドと開発時の更新を実行先ごとに検証します。静的配信、SPA、SSR は Web で利用する機能として組み合わせます。
3. **M27.14.4**　`apps/client` に Native の Web サーバーの入口と既存のブラウザ画面を置きます。`apps/server` は独立した Native の API サーバーを維持します。配信動作は WEB-0008、最終的な資産の組み立ては TOOLING-0004、動的 SSR は WEB-0011 で扱います。

## 解決条件と検証方法

- [現行の検査とビルド](../../../tooling/package-manager.md#開発版のアプリケーションとモジュールm2611)と比較し、既定の Native、旧 `target = "js"` と JS 単独の例で合意した互換動作または移行診断を検証します。誤って Native に読み替えません。
- 静的サイトと API は JS 生成を行わず、対話画面がある Web アプリだけが一度のビルドで Native 実行ファイルとブラウザ用 JS を出力します。画面の削除後は古い JS が残らず、サーバー専用の依存や秘密が公開物に混入しないことを確認します。
- `apps/client`・`apps/server` と `contracts`・`error-code` の 4 メンバーで個別の検査・ビルド・起動を確認します。通常・開発用ともアプリ間の import、非公開名への依存、循環、未指定の資産取り込みを拒否し、SDK とアプリ固有の検査を区別します。
