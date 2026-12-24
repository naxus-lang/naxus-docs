# プロジェクト CLI

`naxus.toml` の entry 指定が優先です。main.nx と src/main.nx の両方が存在する場合は明示します。check は検査、compile はコード生成まで進みます。`mise run structure -- project` で設定解決、`parse_jobs` で並列数の検査を調べます。

[ADR 0077](../adr/compiler/0077-mise-project-cli.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)

## SSR 用のソース出力（M26.2.9 試作）

JS アプリで `naxus check --ssr-source` を実行すると、[RenderMode.Server を指定したルート](../packages/router.md#初回描画と-platformm2629-試作)の検査済みテンプレートから Native 用の `ServerViews` を生成し、標準出力に Naxus ソースを出力します。対象ルートがない場合はエラーになります。Native 側のビルドと HTML の配信は別の処理です。

## ブラウザ開発サーバー

M26.1.5 の Naxus 製開発 SDK で、`target = "js"` を指定したアプリのディレクトリに `naxus.toml` と `index.html` を置きます。[ブラウザ API の例](../packages/browser.md)と同じく、HTML は `<script type="module" src="./out/debug/main.mjs"></script>` でアプリを読み込みます。

```sh
naxus dev
```

- [ルーティング](../packages/router.md)を使うアプリは、深い URL からも読めるよう `<script type="module" src="/out/debug/main.mjs"></script>` を使います。登録済みパスは 200、未知の画面へのナビゲーションは 404 で同じ入口 HTML を返します。パス照合からクエリを除きます。`/out`、`/__naxus`、ピリオドを含む資産パスに画面の代替応答は適用しません。不明な資産は通常の 404 です。
- 表示された URL をブラウザで開きます。既定は `http://127.0.0.1:4200/` です。`naxus dev --port 0` で空きポートを選べます。終了は Ctrl+C です。Node.js は不要です。
- 入口、読み込んだソース、関係するマニフェスト、アプリのロック、HTML を監視します。変更時は Debug ビルドを実行します。M26.3.1 から、対応する固定文言の変更は自動で差し替えます。
- エラーは起動した端末に表示されます。配信中の正常版を保持し、初回に失敗したときは待機画面を表示します。修正して保存すると再試行します。
- JS 応答の `SourceMap` ヘッダーが開発用マップを指します。マップには対応するソースの内容が含まれます。ローカル開発専用です。配信対象は HTML、Debug の `main.mjs`、マップ、開発用スクリプト、更新番号と文言の差分に限定しています。任意の静的ファイルは配信しません。

### 固定文言の差し替え

`naxus dev` は [HMR](../GLOSSARY.md#hmrhot-module-replacement) を標準で使用します。専用のオプションや State 登録は不要です。上記のいずれかの module タグをそのまま一つ置きます。

| 保存した変更 | 動作 |
|---|---|
| 外部 HTML の固定要素で、子が空白以外を含むテキスト一つだけの位置 | 同じページで文言を更新します。後から作る画面にも反映します。 |
| 式との混在、属性、イベント、構造、分岐や反復内の文言、`track`、`option` や `textarea` の内容 | ページ全体を再読み込みします。 |
| `.nx`、State、DI 境界、ルート表、入口 HTML、依存関係 | 現在の URL を再読み込みし、アプリを初期化します。 |
| ビルド失敗 | 正常版を維持し、修正後に最後の正常版と比較します。 |

[統合例](../packages/store.md#検索表示設定コード例の共有範囲)のホームで「Store 一覧」を入力し、ライトとコレクションを選択します。`features/home/home.html` の `<h1>ドキュメント</h1>` を `<h1>記事一覧</h1>` に変えると、見出しだけが変わります。入力中の値、フォーカス、検索結果の行を保ち、保存や dispatch を追加しません。紹介から戻ると新しい見出しと共有の選択が残り、検索は全件に戻ります。初期状態に戻したい場合はブラウザで再読み込みします。

非互換の編集が混ざる場合、入口の記法が対象外の場合、サーバー描画ルートを含む場合、世代を飛び越した場合も全再読み込みです。実行 JS のマップ保持は直近128世代です。差し替えが連続すると128回目で再読み込みします。`naxus debug --stdio` では従来どおり全再読み込みし、停止位置を再設定します。

[開発環境の設計と実装範囲](../adr/compiler/0087-browser-rendering.md#m2631-の実装範囲)

## ブラウザデバッガー

M26.1.6 の Naxus 製開発 SDK（macOS arm64）で、[開発サーバー](#ブラウザ開発サーバー)と同じアプリのディレクトリで起動します。Node.js と MCP は不要です。

```sh
naxus debug --stdio
```

1回の起動で開発サーバー、専用の一時プロファイルを使う Chrome、1つのデバッグ対象タブを管理します。開発サーバーのポートは自動選択です。Chrome の実行ファイルは環境変数 `CHROME` で指定できます。`--headless` を追加すると画面を表示しません。

### 操作例

標準入力に UTF-8 の JSON を1行ずつ送ります。標準出力は JSON Lines です。要求には 0～2147483647 の整数 `id` を付け、応答を同じ `id` で照合します。イベントは `event` で区別します。複数操作を同じプロセスに送ってください。

都市検索の例では、`ready` の受信後に次の1行を送ります。

```json
{"id":1,"command":"break","file":"main.nx","line":10,"column":46}
```

成功応答を待って入力欄に「京」を入力します。`paused` で `App.render` の停止を確認したら、次の1行を送ります。

```json
{"id":2,"command":"stepInto"}
```

次の `paused` で `Search.sum` への移動を確認します。以下の例は配信世代が1、停止番号が2の場合です。実際のイベントに含まれる値を使用します。

```jsonl
{"id":3,"command":"stack","generation":1,"pauseId":2}
{"id":4,"command":"variables","frame":0,"pauseId":2}
{"id":5,"command":"continue","pauseId":2}
```

再開すると合計が30になります。`{"id":6,"command":"quit"}` または標準入力の EOF で終了します。

### コマンドとイベント

| command | 動作 |
|---|---|
| `status` | URL、配信世代、停止番号を返します。実行中の `pauseId` は `null` です。 |
| `break` | `file` と `line`、任意の `column` を指定します。元の位置は1始まり、列は UTF-16 単位です。ファイル名はマップの `sources` の表記を使います。 |
| `breakpoints` / `clear` | 一覧を取得するか、整数 `breakpoint` を指定して解除します。 |
| `pause` / `continue` | 停止を要求するか実行を再開します。実行中の `continue` は実行を維持します。 |
| `stepInto` / `stepOver` / `stepOut` | 呼び出し先に入る、呼び出しを越える、呼び出し元に戻る操作です。新しい停止は `paused` で確認します。 |
| `stack` | 停止中のフレームを先頭から返します。対応がない位置や関数名は `null` です。 |
| `variables` | `frame`（既定値0）の引数と有効なローカル変数を返します。 |
| `components` | `--components` で起動したセッションの親子関係と生成・破棄の進行状況を返します。 |
| `componentHistory` | 同じページで観測した生成・破棄履歴を `after` と `limit` で取得します。 |
| `quit` | 専用の子プロセスとパイプを解放し、一時プロファイルを削除します。 |

- `ready` は Chrome が読み込んだアプリとマップが対応した時点で届きます。既に実行済みの初期化処理まで遡りません。入力イベントなど、これから実行される処理に停止位置を設定します。
- 1つの元位置に複数の生成位置がある場合、生成順に調べ、Chrome の確定位置を同じ対応点へ逆引きできた最初の候補を採用します。応答には `requested`（列省略時は0）と `actual.source`、CDP の0始まりの `actual.generated` を含めます。空行や未対応の列は `unresolved-position` です。
- `paused` は停止番号、世代、先頭フレームを返します。`pause` などで生成ヘルパー内に停止することもあります。フレーム番号はその停止中だけ有効です。任意の `generation` と `pauseId` を照合し、古い指定には `stale-generation` または `stale-pause` を返します。省略時は現在の状態を対象にします。
- 再読み込み時は保存した元の位置で再設定し、`ready.breakpoints` に結果を含めます。移動したコードを推測で追跡せず、解決できない要求の `actual` は `null` です。ビルド失敗時は `buildFailed` を通知し、直前の正常版を保持します。停止中にページの再読み込み用スクリプトも止まっている場合は、再開してから更新されます。
- 操作エラーは `ok:false` と `error` で返します。Chrome の切断は `disconnected`、起動失敗は `error` で通知します。通常終了は0、起動・接続の失敗は1、起動引数の誤りは2です。

### コンポーネントの親子関係と生存期間

M26.3.2 の開発 SDK で、[統合例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/site)のディレクトリから起動します。画面を表示しない場合は `--headless` を併用できます。

```sh
naxus debug --stdio --components
```

専用タブの読み込み前から観測します。`ready` はマップとの対応を通知するため、初回描画が途中のこともあります。ホームが表示されたら次の1行を送ります。

```json
{"id":1,"command":"components"}
```

応答例の `components` を抜粋します。実際の応答は1行です。

```json
[
  {"id":1,"parent":null,"host":"app","declaration":2,"type":"AppComponent","state":"live","sinceMs":17},
  {"id":2,"parent":1,"host":"app","declaration":26,"type":"AppearanceComponent","state":"live","sinceMs":18},
  {"id":3,"parent":1,"host":"app","declaration":8,"type":"HomeComponent","state":"live","sinceMs":18},
  {"id":4,"parent":3,"host":"app","declaration":9,"type":"SearchComponent","state":"live","sinceMs":18},
  {"id":5,"parent":3,"host":"app","declaration":19,"type":"ExamplesComponent","state":"live","sinceMs":19}
]
```

- 応答の `id` は要求番号です。配列内の `id` は同じデバッグセッションの同じ `epoch` 内で再利用しない実体番号です。`declaration` はその実行 JS 内の宣言番号です。同じ型の兄弟や別ホストの実体は個別の番号を持ちます。
- `host` はマウント先の要素 ID、`parent` は所有するコンポーネントの実体番号です。配列順に意味はありません。分岐や行の内側の子も所有元に結び付けます。DOM だけの行は数えません。キー付き行の子は移動で番号を保ち、削除後の再追加で新しい番号になります。
- `state` は `creating`、`live`、`destroying` または初期化失敗後の `createFailed` です。解放を終えた実体は一覧から外れます。`sinceMs` と履歴の `ms` はページの時刻原点からの経過ミリ秒です。
- 実行中も停止中も受信済みの時点を返します。`sequence` がその時点のイベント番号です。大量の変更が進行中の場合は再取得できます。停止中に問い合わせても実行は再開しません。

ホームの初回生成が `sequence:10`、`epoch:1` だった場合、「紹介」を押してから次の1行を送ります。

```json
{"id":2,"command":"componentHistory","epoch":1,"after":10,"limit":100}
```

`events` の `seq` 順に、3の破棄開始、5と4の破棄、3の破棄完了、6の生成が届きます。1と2は存続します。ホームに戻ると検索は新しい実体です。

| 履歴の項目 | 意味 |
|---|---|
| `event` | `creating` と `created` が生成開始と完了、`destroying` と `destroyed` が破棄開始と完了です。失敗は `createFailed` または `destroyFailed` です。 |
| `instance` | ツリーの実体番号です。各イベントにも親、ホスト、宣言、型を含めます。 |
| `oldest` / `latest` | 同じページ内で保持する直近4,096件の先頭番号と最終番号です。初期状態は1と0です。 |
| `lost` | 指定位置より後で既に保持範囲を外れた件数です。生存一覧は履歴とは独立しています。 |

`after` は取得済みの最後の `seq`（既定値0）です。`limit` は1～1,000件（既定値100）です。範囲外は `invalid-cursor` または `invalid-limit` です。両コマンドで `complete:false` の場合は、通知に欠落や不整合があるか、宣言情報を確認できていません。欠落後は最後に整合した位置で止まるため、ページを再読み込みして観測し直します。

両コマンドで `generation`、`epoch`、`pauseId` を任意に指定できます。再読み込みは同一ビルドでも `epoch` を更新し、一覧と履歴を初期化します。旧ページの破棄を推測で補いません。古い指定は `stale-generation`、`stale-epoch`、`stale-pause` です。正常版が維持されるビルド失敗では番号を保ちます。接続後の準備中は `not-ready`、観測を有効にしていない場合は `components-disabled` です。切断後の再起動は別セッションです。

通常の `naxus dev` のタブには接続しません。専用サーバーは固定文言を変更した場合も全再読み込みします。入力欄の値、State、行のキー、ソースの絶対パスは両コマンドの応答に含めません。[実装と測定](../adr/compiler/0087-browser-rendering.md#m2632-の実装範囲)

### 復元できる名前とスコープ

`search.nx` の5行目、14列目に「京」の入力で停止したときの変数の例です。

```json
[
  {"name":"query","type":"string","scope":"parameter","available":true,"value":"京"},
  {"name":"total","type":"int","scope":"local","available":true,"value":"10"}
]
```

- 生成されたメソッドの元のクラス名・メソッド名、引数、`let` のスカラー変数を対応付けます。呼び出し元は別のフレームで取得します。同じ名前を使う別ブロックは宣言とスコープ終了位置で区別し、範囲外の変数と生成専用の一時値を除きます。
- `int` は符号付き64ビットの精度を保つ10進文字列です。`string`、`boolean`、有限の `double` はそれぞれ JSON の文字列、真偽値、数値です。CDP が特別な数値表現を返す場合はその文字列を使います。
- 宣言命令で初期化前なら `available:false` と `reason:"uninitialized"` を返します。対応する実行時の値を読めない場合は `reason:"unavailable"` です。最適化や定数化の有無は推定しません。対応する宣言自体が残っていない値、JS に実体がない DI オブジェクト、グローバルやクロージャの復元は対象外です。

[実装範囲と検証方法](../adr/compiler/0087-browser-rendering.md#m2616-の実装範囲)
