# プロジェクト CLI

`naxus.toml` の entry 指定が優先です。main.nx と src/main.nx の両方が存在する場合は明示します。check は検査、compile はコード生成まで進みます。`mise run structure -- project` で設定解決、`parse_jobs` で並列数の検査を調べます。

[ADR 0077](../adr/compiler/0077-mise-project-cli.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)

## M32 の開発とビルド

**移行後の設計です。** 現行 SDK では[開発サーバー](#ブラウザ開発サーバー)と[ブラウザデバッガー](#ブラウザデバッガー)を別々のコマンドで起動します。以下の統一と通常ビルドでのソースマップの自動生成は未実装です。

Web・API・Desktop・CLI の開発開始コマンドを `naxus debug` に統一します。`main.nx` の宣言に従ってアプリを起動します。Web では、従来の `naxus dev` が担う開発サーバー、変更監視、増分ビルド、[HMR](../GLOSSARY.md#hmrhot-module-replacement) を `debug` から利用できます。`dev` を独立した公開コマンドとして残しません。

| 操作 | 用途 | ブラウザ用 JS を生成する場合のソースマップ |
|---|---|---|
| `naxus debug` | 開発中の実行とデバッグ | 自動生成し、ローカルの開発ツールで使用 |
| `naxus build` | Debug ビルド | 自動生成し、生成物を単独でデバッグできるようにする |
| `naxus build --release` | Release ビルド | 生成せず、配布物にも含めない |

[画面登録から必要な JS を生成](../adr/compiler/0087-browser-rendering.md#m32-の-js-生成とデバッグ)するため、開発者が JS の出力や位置情報を個別に指定する必要はありません。静的ファイルを配信するだけの Web など、JS を生成しない場合は対応するソースマップも生成しません。この表はブラウザ用のマップを扱います。Native のデバッグ情報は対象外です。

ソースマップには元のソースやファイル名が含まれることがあります。Debug の出力は開発用です。Release の配布物には別ファイルのマップ、JS に埋め込んだマップ、開発用マップへの参照を残しません。直前の Debug ビルドで生成したマップも配布対象から除きます。

統一後の `naxus dev` は未対応のコマンドとしてエラーにします。`debug` への自動転送や[移行専用の案内](../adr/compiler/0087-browser-rendering.md#m32-の旧記法と診断)は行いません。

現行の `naxus debug` は専用の Chrome と標準入出力を使います。統一後の専用ブラウザの起動方法と既存のツールとの接続手順は未決定です。

## M32 の開発ツールの表示言語

M32.1.1 で決定した設計です。現行 SDK には未実装です。英語を基準に日本語も標準で提供し、診断の原因と修正方法、操作結果、ヘルプを同じ言語で表示します。アプリの[多言語化](../packages/router.md#m32-の言語別-url)とは独立しており、`naxus.toml` の設定は不要です。

1. `NAXUS_LANG=en` または `NAXUS_LANG=ja` があれば優先します。
2. 未指定なら CLI・コンパイラ・パッケージマネージャーは端末の言語、[LSP](lsp.md) はエディタの言語を使います。
3. 対応していない言語では英語を使います。CI では英語を推奨します。

```sh
NAXUS_LANG=ja naxus check
NAXUS_LANG=en naxus check
```

どちらも同じ違反には[同じ診断コード](../compiler/diagnostics.md#m32-の診断コードと表示言語)を返します。

## M32 の Tailwind CSS の導入

M32.1.1 で決定した [M32.4.1.1 の設計](../ROADMAP.md#m324-web-配信と通信)です。現行 SDK には未実装です。Tailwind CSS v4 は Web アプリ単位で任意に導入できます。新規・既存ともに対象アプリのディレクトリで次の操作を一度行います。

```sh
naxus add --tool tailwindcss
```

Naxus CLI が[公式ビルドツールの登録と取得](package-manager.md#m32-の公式ビルドツール)を行い、共通 CSS と入口 HTML を設定します。新しいサイトで生成する記述は次のとおりです。

```css
/* styles.css */
@import "tailwindcss";
```

```html
<!-- index.html -->
<link rel="stylesheet" href="/styles.css">
```

既存サイトに追加する場合は既存のスタイルを残し、見出しや余白の既定値を変更する [Preflight](https://tailwindcss.com/docs/preflight#disabling-preflight) を初期状態では省きます。共通 CSS には次の形でテーマとユーティリティを読み込みます。再実行しても同じ読み込みを重複して追加しません。

```css
@layer theme, base, components, utilities;
@import "tailwindcss/theme.css" layer(theme);
@import "tailwindcss/utilities.css" layer(utilities);
```

別の開発者や CI は `naxus install` で固定した版を復元します。テンプレートではそのままクラスを使えます。[コンポーネント専用の CSS](../language/templates.md#m32-の-web-コンポーネントの-css) と併用でき、各コンポーネントに Tailwind を登録する必要はありません。

```html
<button class="rounded-lg bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">
    保存
</button>
```

[クラス名の検出](https://tailwindcss.com/docs/detecting-classes-in-source-files)には静的 HTML、外部テンプレート、画面用の `.nx`、共有部品、遅延読み込みする画面を含めます。条件で色を変える場合は `bg-blue-600` と `bg-red-600` のように完全な名前を切り替えます。`"bg-" + color + "-600"` という連結式だけでは、必要なクラスを自動検出できません。

| 操作 | Tailwind を使う Web アプリでの処理 |
|---|---|
| `naxus debug` | クラスの追加・削除とテーマ変更を監視し、CSS を再生成して HMR で差し替える |
| `naxus build` | 必要な CSS を生成し、Web の公開資産として配置する |
| `naxus build --release` | 生成した CSS を圧縮して配置する |

生成済みの CSS は通常の静的ファイルとして配信できます。静的サイトでは JS を無効にしたブラウザでも適用されます。配信先での CSS の再生成や Tailwind CLI のインストールは不要です。

## M32 のパッケージ公開

以下は M32.1.2 の[パッケージ配布の設計](package-manager.md#m32-のパッケージ配布)です。開発 SDK は[隔離した試験](#公開手順のローカル試験)で版を自動判定します。GitHub の権限確認、実行の認証、Actions の起動、タグ作成、Releases への登録と取得は未実装です。従来の [`publish --to <公開先> --commit <SHA> --run <ID>`](package-manager.md#ローカルレジストリ) は引き続き承認コミットを毎回ビルドし、`naxus.toml` の版を使います。

**初回の準備**　Naxus が公式の共通ワークフローを保守します。CLI はパッケージ作成時に、公式ワークフローの参照をコミット SHA で固定した呼び出し用 YAML を `.github/workflows/` に生成します。既存プロジェクトでも同じ設定を導入できます。作者はこのファイルをリポジトリのデフォルトブランチに反映し、GitHub Actions の実行と公開に必要な権限を用意します。

**公開のたびに行う操作**　作者は変更をコミットして GitHub にプッシュし、パッケージのディレクトリで次のいずれかを実行します。

| 操作 | 変更区分 |
|---|---|
| `naxus publish` | [初回の既定は `0.1.0`](package-manager.md#m32-の公開履歴と保守系列)。以後は[公開定義から自動判定](package-manager.md#m32-のバージョン自動判定) |
| `naxus publish --minor` | MINOR を指定。MAJOR が必要な場合は公開を拒否 |
| `naxus publish --major` | MAJOR を指定。`0.x` では `1.0.0` に移行。[対応環境の削減](package-manager.md#対応環境を減らす場合)には明示が必要 |

作者は自動判定と同じ区分か、より大きい区分を指定できます。例えば `1.2.3` で公開していたメソッドを削除すると、次の版には `2.0.0` への引き上げが必要です。`--minor` を指定すると、公開前に次のように診断します。

```text
$ naxus publish --minor
公開できません。ChartService.draw() が削除されています。
指定した区分  MINOR (1.3.0)
必要な区分    MAJOR (2.0.0)
```

CLI は未コミットの変更がないこと、対象コミットのプッシュと公開権限を確認します。対象パッケージ、コミット、[比較元](package-manager.md#m32-の公開履歴と保守系列)、公開 API の変更と予定版を示し、作者が承認すると GitHub Actions を起動します。公開済みのパッケージで比較元を特定できない場合、区分を明示しても公開できません。

Actions 上で指定コミットをクリーンビルドし、予定版と配布物を再検査します。成功すると対象コミットに Git タグを付け、GitHub Releases に公開します。公開操作は作者の `naxus.toml` や `naxus.lock` を書き換えません。`naxus-package.json` は配布用に自動生成するため、公開後の追加コミットやプッシュは不要です。

### 公開手順のローカル試験

macOS arm64 の開発 SDK と、使い捨ての Git リポジトリ、[試験用の公開履歴](package-manager.md#開発-sdk-の公開試験)を使います。本体で `python3 -B compiler/scripts/bootstrap/test-registry.py "$SDK"` を実行すると一連の操作を再現できます。

単一パッケージの Git リポジトリ直下で `naxus publish --workflow <確認済みのSHA>` を実行すると、手動確認用の `.github/workflows/naxus-package.yml` を生成します。新規・既存で操作は共通です。更新時は `naxus publish --workflow <新SHA> --replace <旧SHA>` と指定します。既存ファイルが旧 SHA の生成結果と一致しない場合は停止します。CLI は小文字の16進40桁を要求します。指定するコミットの内容と由来は利用者が事前に確認します。

呼び出し先の[共通ワークフロー](https://github.com/naxus-lang/naxus/blob/main/.github/workflows/package.yml)は読み取り専用です。対象 `commit`、比較元 `base`、予定版 `version`、照合値 `approval`、指定区分 `bump`（`--auto`、`--minor`、`--major`）と試験資料のリビジョン `fixture` を受け取ります。試験資料は同じリポジトリの別の検証用コミットに置いた `registry/` と `trust` です。ツールチェーンを[ワークフロー自身の SHA](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#job-context)から構築し、公開操作は CLI の `--verify` に限ります。通常の push では起動しません。

`fixture` にも40桁のコミット SHA を指定します。CLI は試験資料のチェックアウト結果と指定値、呼び出し元リポジトリと `trust` の先頭行を照合します。資料を置くブランチ名の指定、別のリポジトリの履歴、ワークフロー内での `--approve` は拒否します。

対象コミットの SHA を保存し、版と差分を確認します。初回の比較元は `-` です。`REGISTRY` と `TRUST` は作者の Git ツリーの外にある専用の試験先と履歴を指します。

```sh
naxus publish --trial "$REGISTRY" --commit "$SHA" --run plan --trust "$TRUST" --plan
# 表示された比較元、予定版、照合値を承認時に固定します
naxus publish --trial "$REGISTRY" --commit "$SHA" --run check --trust "$TRUST" --verify "$BASE" "$VERSION" "$APPROVAL"
naxus publish --trial "$REGISTRY" --commit "$SHA" --run trial-1 --trust "$TRUST" --approve "$BASE" "$VERSION" "$APPROVAL"
```

明示した引き上げは各コマンド末尾に同じ `--minor` または `--major` を付けます。毎回新しい隔離領域でビルドし、`--approve` の実行だけが登録します。登録版と独立の履歴を照合できるようにした後、利用側の単独プロジェクトで `naxus add books "^0.1.0" --trial "$REGISTRY" --trust "$TRUST"` を実行します。以降は `install`、`update` に同じ `--trial` と `--trust` を指定できます。

## PostgreSQL の Migration CLI

macOS arm64 の開発 SDK と libpq、PostgreSQL 19 の UTF8 データベースで検証しています。各コマンドはプロジェクト直下で実行します。アプリ起動時の自動移行はありません。配備はカタログ読取・データ検査・DDL に専用の接続を使います。[履歴と復旧の規則](../packages/postgres.md#移行履歴と復旧)も確認してください。

### 接続と初期化

libpq のサービスファイルをプロジェクトの外に用意し、必要に応じて環境変数 `PGSERVICEFILE` に絶対パスを指定します。サービス名は次の3つです。接続先、利用者、認証情報を版別 SQL、アプリ、コマンド引数に保存しないでください。

|サービス名|接続先と権限|
|---|---|
|naxus_observe|対象 DB の読取専用ロールです。管理表には `naxus_observer` ロールの USAGE・SELECT を付与します。このロールを事前に作成してください。対象スキーマの USAGE と検査対象表の SELECT が必要です。新しい表にも権限を設定してください。|
|naxus_migrate|同じ対象 DB で、名前が `naxus_migrate_` で始まる専用の移行ロールです。DB の CREATE が必要です。対象スキーマとその表等を所有します。アプリの読取・更新用に兼用しないでください。|
|naxus_shadow|再生専用の別ロールと、名前が `naxus_shadow_` で始まる空の使い捨て DB です。[差分生成の条件](../packages/postgres.md#入力と接続)に従います。|

どの接続にもスーパーユーザー、CREATEDB、CREATEROLE、REPLICATION、BYPASSRLS を使いません。1 DB に1つの管理対象スキーマを指定します。public、pg_ で始まる名前、information_schema、管理用の naxus_migration は対象外です。

~~~sh
naxus migrate init library
naxus migrate status
naxus migrate diff
naxus migrate dev --create-only v1
~~~

`init` は DB を変更しません。`migrations/namespace` にスキーマ名、`schema.nx` に [PgSchema の宣言](../packages/orm.md#宣言と移行の共有)の例を作成します。宣言を編集してから比較してください。`diff`、`dev`、`db push` は信頼済みの単一ファイル `schema.nx` を SDK の一時ディレクトリでコンパイルし、define に列とキーのリストを渡します。配備・復旧・状態表示・取込は SDK の入口だけを使います。使うときに専用ツールを組み立てるため、通常の CLI や DB を使わないアプリに libpq は不要です。

### レビューと適用

1. `status` は適用記録・失敗・未適用・ドリフトを表示します。`diff` はさらに、全版の再生結果から宣言への候補を表示します。照合先は読取専用です。未適用版があれば、その版を先に確認してください。
2. `dev --create-only v1` は `migrations/drafts/v1.sql` に新規出力します。要確認の操作は、確認した SQL 文をセミコロンまで1行ずつ `migrations/review` に記載して再試行します。データ検査で不適合なら生成できません。生成後は使用済みの承認文を取り除きます。
3. レビュー後、承認したファイルを `migrations/versions/v1.sql` に置き、別管理の `migrations/approved` に1行を追加します。書式は `v1 - SHA256 transaction` です。先頭だけ親版を `-` とし、2版目以降は `v2 v1 SHA256 transaction` のように直前の版を指定します。SHA256 は BOM なし UTF-8・LF のファイル全体の小文字16進64桁です。版名は半角英数字と下線で1〜80文字です。生成時に表示した行は承認前の案です。手編集した場合は再度内容を確認し、ハッシュを取り直して `diff` と開発 DB で再検証します。配備時に一覧を自動生成しないでください。
4. 破棄可能な開発 DB では `naxus migrate dev --confirm naxus_dev_demo` で宣言と承認済みの履歴の一致を確認して適用します。通常の配備ではサービスの接続先を配備環境に切り替え、`naxus migrate deploy` を実行します。どちらも未適用の承認済み版だけを使います。`deploy` は開発用 DB を拒否します。
5. 再実行時は適用済みの版を飛ばします。新たな差がある場合は前進移行を追加します。適用済み SQL を編集しないでください。

### 既存 DB と復旧

- `naxus db pull` は実体から宣言案を `migrations/pulled.nx` に新規出力します。関連名は仮名です。未対応の定義があれば停止します。既存の宣言を残して内容を比較してください。
- 取込後は、確認した宣言と空の開発 DB から初版案を作成できます。既存 DB への `naxus migrate baseline v1` は、履歴のない DB が承認済み初版の再生結果と一致する場合だけ、対象スキーマの DDL を再実行せずに初版を記録します。
- 途中停止時は `status` で最後の版と試行を確認します。直前の適用済み版の実体に戻っていれば `naxus migrate resolve --rolled-back v2`、手動修復で失敗版の実体まで進んでいれば `naxus migrate resolve --applied v2` で記録します。どちらも一致確認を省略できません。復旧後に改めて配備します。
- `naxus db push --no-history --confirm naxus_dev_demo` は管理表のない破棄可能な開発 DB だけで、履歴を残さず宣言に合わせます。`naxus migrate reset --confirm naxus_dev_demo` は対象スキーマのデータと移行履歴を削除し、承認済みの版を再適用します。いずれも実接続先の DB 名が `naxus_dev_` で始まり、確認名と一致する必要があります。reset は通常の dev から起動しません。再作成と各版は別々に確定します。

終了値は通常の成功・変更なし・最終版の確定確認で0です。未適用、検査失敗、要復旧、確定不明は1、使い方やファイル操作の失敗は2です。ビルド失敗時は起動前に停止します。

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

M26.1.6 から使える従来の起動例です。Naxus 製開発 SDK（macOS arm64）で、[開発サーバー](#ブラウザ開発サーバー)と同じアプリのディレクトリで起動します。Node.js と MCP は不要です。

```sh
naxus debug --stdio
```

1回の起動で開発サーバー、専用の一時プロファイルを使う Chrome、1つのデバッグ対象タブを管理します。開発サーバーのポートは自動選択です。Chrome の実行ファイルは環境変数 `CHROME` で指定できます。`--headless` を追加すると画面を表示しません。

### ブラウザ操作と通信

M26.3.4 の開発 SDK で、`target = "js"` のアプリの `naxus.toml` と `index.html` があるディレクトリから起動します。画面を表示するときは `naxus debug`、表示しないときは `naxus debug --headless` を使います。どちらも標準入出力で操作し、コンポーネントと状態の観測を開始します。通常の `naxus dev` は標準 HMR、デバッガーでは全再読み込みです。

`--stdio` を先頭に指定した従来の起動方法も使えます。この場合は従来どおり `--components`、`--trace-state` で観測範囲を選択し、以下の操作、通信制限と履歴は有効になりません。

#### 都市検索の再現

[都市検索](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/store)で次のコマンドを実行します。

```sh
naxus debug --headless
```

同じプロセスに UTF-8 の JSON を1行ずつ送り、各応答を待ちます。以下は `ready` の `generation` と `epoch` がともに1の場合です。先に入力欄の表示を待ち、初回描画の差分を読み捨てます。

```jsonl
{"id":1,"command":"wait","selector":"#search input","condition":"visible"}
{"id":2,"command":"diff"}
{"id":3,"command":"fill","selector":"#search input","text":"東京","generation":1,"epoch":1,"operationId":1}
{"id":4,"command":"wait","selector":"#search li","condition":"textEquals","text":"東京"}
{"id":5,"command":"diff"}
{"id":6,"command":"quit"}
```

入力の応答は `{"id":3,"ok":true,"operationId":1}`、表示の確認は `{"id":4,"ok":true}` です。操作の応答だけで DOM 反映や通信完了を判断できません。操作中の `paused` や再読み込み後の `ready` も届くため、次の行が直前の要求の応答とは限りません。

| command | 指定と結果 |
|---|---|
| `find` / `inspect` | `selector` または `elementId` を指定します。`find` は一致件数を返し、1件なら `result` に `elementId`、`visible`、`enabled`、`editable`、`focused`、該当する場合は `checked` も含めます。`inspect` は1件を要求します。 |
| `click` | スクロールして中央のヒットテストを確認し、マウスの押下と解放を送ります。 |
| `fill` | text、search、textarea の内容を選択し、`text` を一括入力します。空文字列は Backspace を使います。 |
| `press` | `key` に Enter、Tab、Escape、Backspace、ArrowUp、ArrowDown、ArrowLeft、ArrowRight を指定します。 |
| `select` | 単一選択の select で0始まりの `option` を選びます。変更時に合成した input と change を発火します。 |
| `compose` / `commit` | CDP による変換途中の `text` と確定文字列を指定します。実機の日本語入力とは区別します。 |
| `assert` / `wait` | 即時判定または条件待ちです。`timeoutMs` は1～30,000、既定5,000です。 |
| `cancel` | 保留中の `wait` に `cancelled` を返して終了し、別途 cancel 自身に応答します。 |
| `reload` | 専用タブを再読み込みします。次の `ready` を待って再検索します。 |
| `diff` | 前回の diff 以降の Action、動的な DOM 書き込み、通信開始の件数を返し、位置を進めます。初回はページの先頭からです。詳細保持範囲を超えた場合は `history-expired` を返して現在位置に進みます。 |
| `operationHistory` / `networkHistory` | 受理した変更操作の結果、または Fetch・XHR の履歴を読みます。 |

- セレクターは192文字までのタグ、ID、クラス、子孫、子要素と、type・role・formcontrolname・data-testid の引用符なしの単純な等値指定です。例は `#app input[type=search]` です。複数一致は0始まりの `index` で絞れます。要素参照は同じページで最大256件です。`elementId` には `epoch` が必要です。置換や期限切れは `stale-element`、対象なしは `element-not-found`、複数一致は `ambiguous-element` です。非表示、無効、読み取り専用への入力、中央を覆われた要素の操作を拒否します。
- 条件は `condition` に attached、absent、visible、hidden、enabled、disabled、focused、checked、unchecked、selected、count、textEquals、http を指定します。selected と count は整数の `expected`、textEquals は `text` と表示の一致を確認します。http は `networkId` と `expected` で完了済みの HTTP ステータスを照合します。例は `{"id":8,"command":"wait","condition":"http","networkId":1,"expected":200,"epoch":1}` です。入力値や不一致の表示文字列は返しません。
- click、fill、press、select、compose、commit、reload には現在の `generation` と `epoch` に加え、プロセス内で単調増加する1～2147483647の `operationId` が必要です。受理後の再使用は履歴が消えた後も `duplicate-operation` です。要求の `id`、停止の `pauseId`、Store の `actionId`、描画の `flushId` とは別です。変更操作や DOM 検査、条件待ちは同時に1件です。停止中も履歴やスタックを取得でき、別の要求番号で `continue` を送れます。
- 操作中のページ変更は `navigation` になる場合があります。`operation-unknown` や切断では副作用が発生済みの可能性があります。自動再送せず結果を確認します。結果不明時は再読み込みまで次の変更操作を制限します。別プロセスや再起動をまたぐ重複防止はありません。
- 操作はプロセスごとに1,024件、通信はページごとに2,048件を保持します。`after` は既定0、`limit` は1～100（既定20）です。`sequence` が今回の最終位置、`latest` が最新位置、`dropped` が指定位置から失われた件数です。通信の `networkId` は開始順です。pending は同じ位置で更新されるので、完了を待つか同じ範囲を読み直します。`previous` は転送元の番号で、0は転送元なしです。
- 通信はメインフレームの Fetch と XHR が対象です。文書、モジュール読み込み、開発用の `/__naxus/` を除外します。`outcome` は pending、success、http-error、redirect、network-error、cancelled、blocked、unknown です。HTTP 応答後に中止されることもあります。観測開始前や別タブは対象外です。`complete:false` は検出した欠落や不整合を示します。操作前後の件数だけで因果関係を判断しません。

#### 操作の範囲と分離

別のプロセスを起動すると、Chrome の一時プロファイル、開発サーバー、標準入出力、履歴が分かれます。同じアプリを並行して操作する場合は呼び出し側でプロセスを区別します。通常タブの接続やログイン状態の永続化はありません。

専用タブで CDP Fetch が捕捉する要求は開発サーバーの origin に限定します。ローカル試験 API が必要な場合だけ、例えば `naxus debug --headless --api-port 8081` で `http://127.0.0.1:8081/` の Fetch、XHR、プリフライトを許可します。API 側の CORS 設定が必要です。任意 URL への送信、任意 JS 評価、CDP 転送を CLI に公開しません。この制御は別ターゲット、WebSocket などを含む OS 全体の通信隔離を保証しません。信頼するプロジェクトとテスト用データを使ってください。

新しい履歴には入力値、DOM 本文、URL、Cookie、ヘッダー、通信本文、例外本文を記録しません。パスワード、ファイル、ワンタイムコードなどの入力を制限します。既存の `variables`、アプリ自身のログ、呼び出し側の標準入力記録には機密情報が含まれ得ます。資格情報を操作要求に書かないでください。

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
| `stores` | `--trace-state` の Store 実体と購読先を返します。 |
| `actionHistory` | Action の結果、Selector の判定、配信と描画予約を返します。 |
| `traceHistory` | [状態と描画](#状態と描画)の詳細を時系列で返します。 |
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

### 状態と描画

M26.3.3 の開発 SDK で [都市検索](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/store)のディレクトリから次のコマンドを実行します。専用 Chrome がページを読み込む前に Store とコンポーネントの観測を有効にします。画面を表示しない場合は `--headless` を追加します。

```sh
naxus debug --stdio --trace-state
```

初回表示後に1行目を送ります。画面の入力欄で「東京」、続いて「大阪」をそれぞれ一度の貼り付けで入力し、2行目を送ります。3行目は2回目の Action が `actionId:2` の場合です。実際の応答の番号を使ってください。

```jsonl
{"id":1,"command":"stores"}
{"id":2,"command":"actionHistory","after":0,"limit":10}
{"id":3,"command":"traceHistory","actionId":2,"epoch":1}
```

`stores` の各要素には Store の実体番号 `id`、宣言番号 `declaration`、型名 `type`、`scope`（`app` または `scoped`）、所有元のコンポーネント番号 `owner`（アプリ共有では `null`）、実装 `implementation`（`store` または `product`）、確定した変更の回数 `revision`、購読数 `subscriptions` と一覧 `subscribers` が入ります。購読の `instance` は [コンポーネントの実体番号](#コンポーネントの親子関係と生存期間)です。都市検索では親が3件、子が件数を1件購読します。画面スコープを作り直すと同じ型でも別の Store になります。

2回目の `actions` の要素を抜粋します。入力した文字は応答に含みません。

```json
{
  "actionId":2,"store":1,"state":"SearchState","type":"SetQuery",
  "result":"committed","revision":2,"changedFields":["query"],
  "selectors":[
    {"name":"keyword","result":"changed"},
    {"name":"results","result":"changed"},
    {"name":"count","result":"equal"}
  ],
  "deliveries":[
    {"instance":1,"selector":"keyword","subscriptionId":1},
    {"instance":1,"selector":"results","subscriptionId":2}
  ],
  "flushes":[2],"renderStatus":"finished"
}
```

- `actionHistory` は dispatch の開始順です。同期配信からさらに送信した場合は `parentActionId` が外側の Action を指します。`running` は実行中、`delivering` は確定後の配信中です。`committed` は確定、`unchanged` は同値で変更なしです。`actionFailed` と `selectorFailed` は確定前の失敗、`deliveryFailed` は確定後の失敗、`reentrantRejected` は同一 Store への再入拒否です。`deliveries` は配信を開始した個々の購読です。
- `traceHistory` の `events` では `dispatch`、変更候補 `fieldChanged`、評価開始 `evaluate`、結果 `selector`、確定 `commit`、通知 `notify` を追えます。`selector.result` は初回 `initial`、変化 `changed`、評価したが同値 `equal`、依存入力が変わらず省略 `skipped` を区別します。初回の配信は `initialNotify`、一度だけの読み取りは `snapshot` です。購読開始は `subscribe`、初回失敗は `initialFailed`、解除は `unsubscribe` です。
- `eventId` はイベント処理、`invalidate` は更新要求、`merged:true` は予約済み、`input` は親から子への変更伝播です。`eventBatch` は同じイベントの更新予約との対応です。同値の Action でもイベントから描画を予約できます。破棄による予約取消は `cancelled`、処理対象になった後の破棄は `skippedView` です。
- `flushId` は一括描画の単位です。`flush` の後、`render` が対象の処理を、`domWrite` が成功したテキスト・属性・プロパティの書き込みを示します。`source.path` は外部 HTML の相対表記、`offset` は0始まりの Unicode スカラー位置です。`binding` はコンポーネント宣言内の更新箇所です。埋め込みビューの `regionId` は移動で維持されます。`flushed.writes` は動的な値の書き込み数、`structures` は範囲の挿入・移動・削除の回数です。静的な要素の組み立てやブラウザ自身の入力は集計に含みません。伝播や描画の失敗には `propagationFailed`、`renderFailed`、反復上限には `unstable` が残ります。
- [フォーム](../packages/forms.md)の直接投影 `direct` と部分更新 `patch` には Selector の再実行がありません。部分配信 `patchNotify` や通常の配信中にも同期的に書き込めます。初期化や同期書き込みの `domWrite` では `flushId` がない場合があります。
- 複数の Action が同じ描画を共有できます。`traceHistory` の `actionId` 指定は、その Action と関連する一括描画の文脈を含みます。個別の書き込みに単一の原因を推定しません。関連する予約が観測されていないときの `renderStatus` は `none`、予約中は `pending`、処理終了は `finished` です。取消や書き込み0件も終了に含みます。

[都市検索の検証例](../packages/store.md#検証例)では「東京 → 大阪」で件数が `equal` となり、件数の通知もテキストの書き込みもありません。「札幌 → 名古屋」では一覧が `equal`、件数は `skipped` です。[統合例](../packages/store.md#検索表示設定コード例の共有範囲)の検索は `keyword` の購読先で実行されます。

#### 履歴の取得と停止中の扱い

観測は受信済みの時点までです。停止中は式の評価やページの再開を行いません。途中までの Action は再開後に同じ位置から読み直せます。`ready` の時点で初期化が終わっているとは限りません。

| コマンド | 保持範囲とカーソル |
|---|---|
| `stores` | 現在の実体と購読。応答の `sequence` は詳細履歴の受信位置です。 |
| `actionHistory` | 直近4,096件。`after` は取得済みの `actionId` です。`firstSeq` は開始イベントの番号、`detailsExpired` は開始位置が詳細履歴から外れたことを示します。 |
| `traceHistory` | 直近16,384件。`after` は取得済みの `seq` です。`actionId` で絞り込むと、既定の開始位置はその dispatch です。 |

履歴の `limit` は走査する件数で、既定100、最大1,000です。絞り込みで結果が空でも `next` を次の `after` に使い、`latest` まで進めます。`oldest` より前に失われた件数が `lost` です。各履歴と `componentHistory` は独立しています。`complete:false` なら通知欠落、形式・宣言の不整合、観測上限などを検出しています。ページを再読み込みして観測し直してください。

3コマンドとも任意の `generation`、`epoch`、`pauseId` と、既存の世代・停止エラーを共有します。通常の `dev` は標準 HMR、専用の `debug` は全再読み込みです。ビルド失敗時は正常版と履歴を維持し、手動再読み込みを含む新しいページで実体番号と履歴を初期化します。切断後の再起動は新規セッションです。`--components` 単独や観測オフでは `trace-disabled` です。履歴引数のエラーは `invalid-cursor`、`invalid-limit`、`invalid-filter`、`unknown-action`、`expired-action` です。

### 復元できる名前とスコープ

`search.nx` の5行目、14列目に「京」の入力で停止したときの変数の例です。

```json
[
  {"name":"query","type":"string","scope":"parameter","available":true,"value":"京"},
  {"name":"total","type":"int","scope":"local","available":true,"value":"10"}
]
```

- 生成されたメソッドの元のクラス名・メソッド名、引数、`let` のスカラー変数を対応付けます。呼び出し元は別のフレームで取得します。同じ名前を使う別ブロックは宣言とスコープ終了位置で区別し、範囲外の変数と生成専用の一時値を除きます。
- 整数は10進文字列です。開発版の `int` と `i32` は符号付き32ビット、`i64` は符号付き64ビットの精度を保ちます。`string`、`boolean`、有限の `double` はそれぞれ JSON の文字列、真偽値、数値です。CDP が特別な数値表現を返す場合はその文字列を使います。
- 宣言命令で初期化前なら `available:false` と `reason:"uninitialized"` を返します。対応する実行時の値を読めない場合は `reason:"unavailable"` です。最適化や定数化の有無は推定しません。対応する宣言自体が残っていない値、JS に実体がない DI オブジェクト、グローバルやクロージャの復元は対象外です。

[実装範囲と検証方法](../adr/compiler/0087-browser-rendering.md#m2616-の実装範囲)
