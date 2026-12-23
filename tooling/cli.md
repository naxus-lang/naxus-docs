# プロジェクト CLI

`naxus.toml` の entry 指定が優先です。main.nx と src/main.nx の両方が存在する場合は明示します。check は検査、compile はコード生成まで進みます。`mise run structure -- project` で設定解決、`parse_jobs` で並列数の検査を調べます。

[ADR 0077](../adr/compiler/0077-mise-project-cli.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)

## ブラウザ開発サーバー

M26.1.5 の Naxus 製開発 SDK で、`target = "js"` を指定したアプリのディレクトリに `naxus.toml` と `index.html` を置きます。[ブラウザ API の例](../packages/browser.md)と同じく、HTML は `<script type="module" src="./out/debug/main.mjs"></script>` でアプリを読み込みます。

```sh
naxus dev
```

- 表示された URL をブラウザで開きます。既定は `http://127.0.0.1:4200/` です。`naxus dev --port 0` で空きポートを選べます。終了は Ctrl+C です。Node.js は不要です。
- 入口、読み込んだソース、関係するマニフェスト、アプリのロック、HTML を監視します。変更時は Debug ビルドを実行し、成功するとページ全体を再読み込みします。入力やアプリの状態はリセットされます。
- エラーは起動した端末に表示されます。配信中の正常版を保持し、初回に失敗したときは待機画面を表示します。修正して保存すると再試行します。
- JS 応答の `SourceMap` ヘッダーが開発用マップを指します。マップには対応するソースの内容が含まれます。ローカル開発専用です。配信対象は HTML、Debug の `main.mjs`、マップ、再読み込み用スクリプトと更新番号に限定しています。任意の静的ファイルは配信しません。

[開発環境の設計と実装範囲](../adr/compiler/0087-browser-rendering.md#m2615-の実装範囲)
