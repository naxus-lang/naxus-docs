# Web とデスクトップの共通 UI IR

Status: Proposed

[M26.5.1](../../ROADMAP.md#m265-web-とデスクトップの共通-ui-ir) の設計レビューは 2026-12-25 に完了しました。同じ .nx と .html から、Web では直接 DOM を更新するコードを、Desktop では OS の部品や独自描画を使う Native コードを生成する方針です。コンパイル時の共通 UI IR、HTML 要素・属性情報、描画先固有の情報を分け、アプリの状態やイベントの意味を維持したまま実装を交換できるようにします。

**実装状況**　M26.5.2 の開発版で[共通 UI IR の抽出](../../compiler/template-ir.md#開発版の共通-ui-ir)と Web 生成経路の切り替えを実施しました。[Web の回帰検証](../../development/benchmarks.md#m2652-共通-ui-ir-の抽出前後)では再確認対象を区別しています。Desktop の Phase 1 は macOS 開発 SDK で[都市検索の実証に合格](#m3111-の検証結果)しました。[M31.2 で macOS の独自描画に E 方式を選びました](#m312-の描画方式)。[M31.3 で標準入力の比較基準を記録しました](#m313-の標準入力の比較基準)。[M31.4 で可変幅の配置と長い一覧を検証しました](#m314-の配置と可視行の再利用)。[M31.4.1 の初回対応](#m3141-の-css-と横一列の配置)を開発版で検証し、[M31.5 の兄弟コンポーネント](#m315-の兄弟コンポーネントと-store)で Web との状態変化を照合しました。[都市検索の独自入力と自動打鍵](#phase-4-の都市検索での独自入力比較)は比較版で検証しました。[M31.15 の都市検索](#m3115-ui-レンダラーの確認)では標準入力を残して独自描画を比較しました。[M31.17](#m3117-文字計測と単一行編集の確認) で独自の単一行入力を開発 SDK に統合しました。[M31.18](#m3118-複数行編集の確認) で複数行編集を確認し、[M31.19](#m3119-ファイル一覧付きテキストメモの確認) でファイル操作と接続しました。[M31.20](#m3120-開発-sdk-への統合と完成判定) で両例を開発 SDK に統合しました。[ADR 0087](0087-browser-rendering.md#テンプレートと直接-dom-更新) に記録した Web の描画設計を引き継ぎます。以下の変更前経路の参照点は M26.4.4 完了時の [naxus `fad427f`](https://github.com/naxus-lang/naxus/commit/fad427f16dfd997b64061049f86eed6b378648fd) と [naxus-benchmarks `ad15efe`](https://github.com/naxus-lang/naxus-benchmarks/commit/ad15efe846b335412589194502016295bc0f114c) です。

## 初期構想と最終構想

**初期構想**　Apple Silicon Mac で、Web と同じ親子コンポーネント、状態、外部 HTML から都市検索を動かします。macOS の標準部品と標準配置を使い、JavaScript・WebView は組み込みません。入力、通知、行の同一性、購読解除を Web と比較できる最初の実装を残します。

**最終構想**　Naxus が HTML・CSS の対応範囲を定め、スタイル、配置、文字編集、イベント、描画を自ら制御するレンダリングエンジンを持ちます。macOS・Windows・Linux でアプリとエンジンを共有し、ウィンドウ、IME、フォント、表示面などの差を OS 別アダプターに閉じます。標準部品や外部ライブラリは、必要な機能と置換後の検証結果に応じて一つずつ交換できます。ブラウザ全体との完全互換は初期目標に含めません。

**全段階で維持する境界**　共通 UI IR はコンパイル時に Web と Desktop の両生成器が読む検査結果です。Web は直接 DOM 更新と対応する Server ルートの初期 HTML 生成を続けます。Desktop は生成した Native コードで実体を管理します。実行時に汎用の式評価器や共通の仮想 DOM を配布しません。利用者の .nx・.html に OS の型や描画ライブラリの呼び出しを加えません。

[Phase 1](#phase-1-macos-標準部品で都市検索を動かす) → [Phase 2](#phase-2-標準入力と独自描画を組み合わせる) → [Phase 3](#phase-3-css-とレイアウトを-naxus-側へ移す) → [Phase 4](#phase-4-文字編集とイベント配送を-naxus-側へ移す) → [Phase 5](#phase-5-os-別の接続を分離して複数-os-へ展開する) ｜ [工程表との対応](#工程表との対応)

## 現行経路と制約

[ドライバー](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/driver/front-end.nx)の M26.4.4 時点の検査経路（173–219 行）です。下の二つの出力は同じ要求内の ViewPlan を読みます。

~~~text
SourceGraph + 設定 → ViewPlan を作成 → JS 設定・platform 解決・依存制約収集
  → Templates.check
      @Component の宣言・入出力を登録 → ルート表
      → 外部 HTML ごとに TemplateParser → TemplateTree
        → TemplateChecker + TemplateExpressions + BrowserTypes
        → ViewPlan.save（parts と uses）
      → ViewScopes.check（mount、ルート、子への到達、スコープ）
  → analysis.check（.nx）→ effects.check → 必要時に定数分岐を畳む
  → Server ルートあり → HtmlViews.emit → fragment（画面と外枠）
                         → 描画用 .nx ソース、ルート版を graph に記録
  → editor 等の早期終了を除き、JS 対象 → JsEmitter.emit
      → JsReachability → JsViews.emit / dom / expr → JS と位置対応
      → ブラウザで mount または既存 DOM に接続 → 直接更新・破棄
~~~

- [Templates](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/templates.nx) は現在 JS 以外の Component を拒否します。styleUrl は文字列検査までです。[パーサー](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/template-parser.nx)は固定文字、要素、属性、参照、イベント、ブロックを所有者付きの順序列にします。[検査器](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/template-checker.nx)は直接 import した子と通常要素を区別し、[ブラウザ定義](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/browser-types.nx)と template.types から属性・プロパティ・イベント型を引きます。[式検査](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/template-expressions.nx)には入力要素や MouseEvent の知識もあります。
- [ViewPlan](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/view-plan.nx) は宣言、ViewBinding（型・必須・Output）、ルート、到達集合、Selector 順も持ちます。ViewPart は file、html、局所 index、owner、child、kind、名前・値、uses の半開区間を持ちます。**start は元の p.value** です。TemplatePart の名前範囲や要素全体の範囲はそのまま残りません。TemplateUse は開始・終了、参照先ファイルと宣言、型名を持ちます。演算子や組み込みに負の参照もあり、完成した式木とは異なります。
- [JS 生成](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/codegen/js/js-views.nx)は use の範囲から原文を切り出し、フィールド、行、要素、構造体の格納位置を解決します。イベントの最後の use は呼び出すメソッドです。[到達性解析](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/codegen/js/js-reachability.nx)もこの並びに依存し、フック、子の入出力、Store 連携先も残します。
- [初期 HTML 生成](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/codegen/html/html-views.nx)は Server ルート用メソッドを生成します。対応する単一フィールドの文字列は文脈別にエスケープし、整数は十進化します。イベントの登録は JS 側です。テキスト境界、ノード番号、初期値、ルート版を接続側と共有します。[テンプレート IR の設計例](../../compiler/template-ir.md)にある分岐・行の HTML 展開は現行試作の対象外です。**都市検索は通常の mount で、SSR の成功例には使えません。**

## 共通部分と描画先の境界

| 項目 | 共通の検査結果・守る意味 | Web | macOS 実証 |
|---|---|---|---|
| 起動・解決 | ルートの型、子、DI スコープ、到達する宣言 | main.nx の BrowserApplication.mount、ルート表 | 別の入口で同じ SearchComponent を M31.1 のウィンドウへ接続 |
| 構造 | 親と兄弟順、固定文、見出し・ラベル・段落・一覧の役割、動的範囲 | 元のタグ、空白、属性、子ホスト、範囲境界を維持 | OS 標準配置で見出し、ラベル付き入力、テキスト、リスト、ボタンへ変換。整形用空白だけを配置から除外 |
| 値 | 型付き読出し、補間、Input、Output、呼出先、比較、キー | DOM プロパティと属性を区別、構造体の JS 配置、直接書込み | 文字列と整数を Native の値で渡し、部品の現在値と比較 |
| 入力 | 文字編集時の現在値、ボタン作動、同期通知 | 生の input、click、同値書込みの抑止。確定入力は別経路 | ホストの編集通知とボタン action、選択・変換中の文字を保護 |
| 状態・寿命 | Action、Selector 依存順、購読所有者、行の同一性、取消 | JS Store、マイクロタスク、DOM 移動・解除 | Native Store、UI スレッドの次の更新機会、部品とコールバックの解放 |
| Web 専用機能 | 元の指定への参照と位置 | SSR、Hydration、フォーム、ルーター、HMR、Source Map、観測 | 意味を実装できない指定は位置付きエラー |
| CSS | 当面は構造とスタイルを分離 | ブラウザが処理 | M31.1.1 は OS 標準。M31.4.1 から段階対応 |

### Native の外部ライブラリを交換する境界

Naxus がコンポーネントの状態、実体の識別、イベント順、購読の寿命を管理します。外部ライブラリは担当する処理ごとにアダプターを介して呼びます。アプリの公開 API、共通 IR、保存する状態にライブラリ固有の型、ポインター、列挙値を露出させません。Web の直接 DOM 更新と初期 HTML 生成はこの Native 用の経路を通りません。

| 担当 | Naxus 側で決める入出力 | アダプター内に閉じるもの |
|---|---|---|
| CSS 解析・スタイル解決 | 指定と元位置から、対応するスタイル値または診断を返します | パーサー固有の構文木、セレクターの内部表現 |
| レイアウト | 利用可能な寸法、スタイル、内容の計測結果から、実体ごとの配置と表示範囲を論理座標で返します | 計算用ツリー、キャッシュ、ライブラリの節点番号 |
| 文字計測・UI 描画 | 文字列と幅から改行・寸法・選択位置を求め、配置結果から標準部品を更新するか描画命令を作ります | フォント参照、字形、標準部品への変換 |
| GPU 描画基盤 | 描画先、描画領域、使用する資源と命令を受け取り、処理の完了を通知します | GPU 固有の描画面、バッファ、テクスチャ、同期処理 |
| OS 連携 | 表示領域、入力、フォーカス、画面の状態変化を通知し、部品の役割・ラベル・操作を OS に渡します | ウィンドウ、標準部品、IME、イベントループ、アクセシビリティ API |

M31.1.1 では一つの AppKit アダプターが標準部品の計測・配置・描画をまとめて担当できます。表の責務ごとに最初から独立したエンジンを作る必要はありません。独自描画を追加するときも、文字の計測と描画で同じ改行・文字位置を使い、入力位置とのずれを防ぎます。

実装はビルド時に選びます。例えば配置計算だけを外部ライブラリから自前の処理へ移す場合、変更箇所は配置アダプターとそのビルド設定です。実行中の交換や汎用プラグイン ABI は設けません。対象の実装が必要な機能を持たない場合は元の指定に診断を出します。

OS 部品や GPU 資源は作成したアダプターが解放します。呼び出し中だけ借りた文字列や配列を後で使う場合は、受け手がコピーまたは明示的に保持します。破棄時は先にイベントの配送を止め、処理中の描画が参照する資源は完了後に解放します。

### HTML・CSS から独立した GPU 描画基盤

GPU 描画基盤は HTML・CSS、共通 UI IR、コンポーネントの更新処理に依存させません。Native UI はこの基盤の利用者の一つです。依存の向きは次のとおりです。

~~~text
コンパイル時  共通 UI IR → Desktop Backend → Native コード
実行時        Native コード → Desktop UI Runtime → 標準部品
                              └→ UI 描画命令 → Naxus Graphics → OS 別の描画実装
              独立した 2D 描画例 ──────────────→ Naxus Graphics → OS 別の描画実装
~~~

UI 側で要素の位置や色を解決し、GPU 側にはタグ名、CSS の指定、節点 ID を渡しません。描画先はウィンドウ全体、指定領域、画面外の画像を扱えるようにします。将来は 3D の描画結果に UI を重ねる構成と、UI 内の一領域に 3D を表示する構成の両方を想定します。共通 UI IR にカメラやメッシュの記法は追加しません。

フレームの開始はホストが管理します。UI の変更時だけ描く場合と、独自の描画処理が連続してフレームを要求する場合を分け、毎フレームの Store 更新やレイアウト再計算を前提にしません。表示領域の変更や終了時には旧描画先への新規送信を止め、送信済みの処理が終わってから旧資源を解放します。

[M31.2](../../ROADMAP.md#m311-から-m317-までの基本機能) では HTML・CSS と UI ランタイムを組み込まない小さな 2D 描画例で、描画・サイズ変更・終了時の解放を確認しました。M31.1.1 の都市検索は引き続き OS 標準部品で実証できます。3D 用の描画方式や公開 API は将来の具体的な用途に合わせて決めます。ゲームエンジンの開発は今回の対象外です。

### 将来のスマホ対応に備える範囲

共通 IR にマウス、固定ウィンドウ、常時実行を前提とする操作を持ち込みません。iOS・Android の生成器や専用構文は今回追加しません。

- **操作**　通常ボタンの (click) は意味としての作動を表します。Web は既存の click を維持し、将来のスマホではタップや支援機能からの作動を同じハンドラーへ一度だけ送ります。マウス座標、ホバー、複数指の操作は必要になった時点で対象別に定義します。
- **入力**　モデル値、編集中の文字列、選択・変換範囲を区別します。物理キーの有無に依存せず、OS から受けた編集と確定・取消を扱います。編集状態は入力部品の実体に属し、Store への通知はバインディングの意味に従います。
- **配置**　画面ごとの利用可能な幅・高さ、表示倍率、端の余白、ソフトウェアキーボードで隠れる範囲をホストから受け取れるようにします。回転や分割表示による再配置だけで Store や入力部品を作り直しません。
- **寿命**　アプリ、表示中の画面、コンポーネントの寿命を分けます。画面の休止中は描画予約を抑え、同じ実体の復帰時は最新状態を反映して購読の重複を防ぎます。終了後の再起動では新しい実体を作ります。復元対象や永続化の方法は将来決めます。

### 表現と変換

1. 構文から検査する時点で、元ファイル・版・全体・名前・値・部分式の範囲を確保します。検査器が識別した式の種類をその場で記録し、原文や生成 JS の再解析を避けます。部品の公開型とイベント型を問い合わせる窓口を分け、Web は現行スキーマを引き続き使います。Native は対応するタグと操作の明示表を使います。
2. 共通 IR は要求内の表を参照します。節点 ID はコンポーネント宣言とテンプレート局所番号の組です。親 ID、ソース順、範囲所有者、式 ID を持ちます。式は種別、結果型、宣言 ID または局所参照 ID、順序付き引数、位置を持ちます。型検査済みのメソッド本体と Selector 依存表は参照で共有します。JS の短縮番号や文字列化したメソッド名を共通 ID にしません。
3. 同じ節点 ID で次の三つを関連付けます。属性名を保存することと、各描画先でその属性の意味に対応することは別々に判定します。全指定について、共通操作への変換、対象別処理、元位置でのエラーのいずれかを決めます。全体の検査に成功してから生成し、描画先固有の式参照もその対象の到達性に含めます。

| コンパイル時の情報 | 保持する内容 | 利用先 |
|---|---|---|
| 共通 UI IR | 宣言、要素の役割、親・兄弟順、型付き式、入出力、更新先、イベント、分岐・反復、キー、所有者、寿命、元位置 | Web と Desktop の生成器。スコープ、Action、Selector の検査結果を参照します。 |
| HTML 要素・属性情報 | 元のタグ、id、class、固定属性、動的属性の式 ID、空白とソース範囲。親子・兄弟は IR の節点を参照 | Web の DOM と初期 HTML、Desktop の部品選択と将来の CSS 照合に使います。 |
| 描画先固有の情報 | Web の DOM API、イベント型、接続用の境界や番号、Desktop の対応部品・操作への変換と診断位置 | 選択した生成器が処理します。ライブラリのハンドルは実行時のアダプターが所有します。 |

例えば、検査時には `@for` に `li` の宣言が一つあります。実行時の Desktop には東京・京都・大阪の三つの行実体ができ、それぞれが同じ宣言を参照します。反復実体とキーで行を探し、破棄後の再生成は新しい世代とします。DOM ノード、Native の要素実体、選択範囲、購読トークン、レイアウトの矩形は実行時だけに存在します。Web に Desktop の実体ツリーは追加しません。

### 都市検索を展開した例

[親 HTML](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search.html) と [子 HTML](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search-input.html) の説明用表記です。P と C は別ファイルで、@ の後は元の行です。字下げは所有関係を表します。ここでは整形用空白と詳細な位置表を省きます。

~~~text
P = SearchComponent  scope SearchScope  store Store<SearchState>
  Heading(1, "都市名検索")                                      @P1
  Child(C, value:string ← P.query, searched:string → P.search(payload)) @P2
  q = Paragraph("検索語「", Text(P.query:string), "」")          @P3
  Paragraph("検索結果 ", Decimal(P.count:int), " 件")            @P4
  If(Greater(P.count:int, 0):boolean)                          @P5
    Then List                                                  @P6
      For(P.results:List<City>, city:City, key=City.id(city):int) @P7
        Item(Text(City.name(city):string))                     @P8
    Else Paragraph("該当する都市はありません。")                      @P12
  Button("検索条件をクリア", activate → P.clear())                 @P14
C = SearchInputComponent  required Input value:string  Output searched:string
  Label("都市名 ", field = TextInput(current ← C.value))         @C1
  Ref(keyword → field), Edit(field) → C.change(ReadCurrent(keyword):string) @C1
  Button("検索語と件数をコンソールで確認", activate → C.report())      @C2
HtmlAttribute(q, "data-query", P.query:string)                 @P3
HtmlAttribute(both buttons, "type", "button")                  @P14,C2
Web(q)     → setAttribute("data-query", P.query)               @P3
Desktop(q) → 段落実体の検査用属性を更新                         @P3
~~~

ここで keyword は入力部品の局所参照です。SearchState.keyword は別の Selector です。searched の $event は string です。ボタンの type="button" は送信を伴わない通常の操作に対応します。子の report は共有 Store の snapshot と子の count をログに出し、状態を変更しません。

### 未対応指定を見落とさないための規則

2026-12-29 に [M32.2.2 の生成先別の検査](../../compiler/template-ir.md#m3222-の生成先別の検査)を採用しました。共通 IR が `UiRole` を定義し、Web CSR、初期 HTML、Desktop がそれぞれ網羅的な `match` で役割を扱います。列挙型で分岐の欠落を検出し、属性・型・配置による可否は選択された生成先で検査します。未対応も明示します。生成器は検査を通った操作を受け取ります。これにより、他の生成先の制約を共通の構文規則に加えずに済みます。

- **data-query**　Web は従来の setAttribute を維持します。macOS ではこの名前だけを明示的に認め、段落の実体に文字列を保持し、試験から読み戻せるようにします。表示や検索条件には使いません。更新と破棄も段落に従います。任意の data-*、aria-* への一般化は避けます。代替は Native でエラーにする方式ですが、現例を無変更で共有できません。DOM 相当の外部アクセスが必要ならこの案も再検討します。
- **入力**　都市検索の [子 HTML](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search-input.html) は `[value]` と `(input)` を使います。[JS 生成器](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/codegen/js/js-views.nx) は `nxListen` と [nxProperty](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/runtime/js/nxProperty.mjs) を使い、実値と同じ場合に代入を省きます。[nxInput](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/runtime/js/nxInput.mjs) が変換中の通知を抑える `valueChange`・フォームとは保証が異なります。生編集（Edit）、確定（Commit）、現在値読出し（ReadCurrent）、モデル反映（WriteValue）を区別し、都市検索は Edit ごとに現在値を読みます。変換中の外部更新や取消は実機で別途検証します。
- **初期の対応範囲**　#keyword の value 読出しとテキスト input、通常ボタンの click に対応を限定します。生の input を確定時だけの valueChange に置換しません。Native で同じ意味を保証できない要素の click、ブラウザイベントオブジェクトやその type、DOM API は拒否します。プログラムからの値反映では再送しません。
- **診断順**　構文、名前・型、描画先の対応可否の順に検査し、変換不能な指定を生成前に拒否します。Web の既存の検査順・文言・位置は維持します。例として P3 の値を count に変えれば count に string 必須、未対応の data-other なら属性名に「macOS では属性 data-other に未対応」と出します。未対応の styleUrl は .nx の指定、ブラウザ専用 import は .nx の依存箇所、イベント引数は HTML の該当式に報告します。片方のエラーで他方の対応範囲を狭めません。
- 元の版の Unicode スカラー半開区間から CLI は 1 始まり、LSP は 0 始まりの UTF-16 列に変換します。生成物の座標で代用しません。既存の [テンプレート診断](../../language/templates.md) と同じく、失敗時は直前の正常な出力を維持します。

## 通知順と寿命

現行の [親](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search-component.nx)、[子](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search-input-component.nx)、[State](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/search-state.nx)、[Store](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/packages/@naxus/store/selection.mjs)、[所有者付き購読](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/runtime/js/nxValues.mjs)、[描画ランタイム](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/runtime/js/nxMount.mjs) を基に、両生成先で以下の順序と寿命を守る設計とします。

1. マウントごとに SearchScope を作り、親子で同じ Store を使います。親 onInit は keyword、results、count の順に購読し、その都度現在値を同期受信します。子は Output を接続し、初期 Input を設定して必要なら onChanges、続いて onInit で count を購読します。Store 購読は親 3、子 1 です。Output 接続は別に数えます。
2. 編集通知 → 部品の現在値取得 → 子 change → searched.emit → 親 search → dispatch(SetQuery) → SearchState.setQuery の順に同期実行します。親のクリアは clear → search("") から同じ経路に合流します。
3. 変更フィールドから依存順に Selector を評価し、値の等しい結果は変更集合に加えません。全結果を確定してから登録順に、変更された値だけを生存中の購読先にコピーして渡します。全変更時は親 showQuery → showResults → showCount → 子 record です。[Store の配信規則](../../packages/store.md)に従い、途中解除先は飛ばし、途中追加先には現在値を一度渡します。初回通知も含めて同一 Store への再入 dispatch を拒否します。Action・Selector の失敗時は前の snapshot を保持します。購読先の失敗時は確定済みの値を保ってその配信を中止し、例外を伝え、次の dispatch を可能にします。
4. **更新予約は通知途中にも発生します。** Web では購読コールバックの終了ごとに所有者を更新集合へ入れ、ハンドラー正常終了時にも子へ入力を伝播し、finally で更新を予約します。最初の予約がマイクロタスクを一つ確保します。初期描画前の値は初期化に使います。flush では入力伝播が落ち着いてから生存対象の最終値を反映します。macOS も同期処理の途中で再描画せず、UI スレッドで予約をまとめます。同じターンの複数操作で通知履歴は残し、表示は最終値を使います。
5. 分岐は選択側だけを生かし、行は反復実体内のキーで識別します。残るキーは実体・フォーカス・購読を維持し、値と順序は更新します。イベントは最新の行を読みます。重複キーは更新前に検出し、次の正常入力で復旧できることを確認します。反映した一覧から削除した後、同じキーが戻れば新しい実体を割り当てます。同一ターン内で反映されずに消えた中間値だけを理由に行を破棄しません。
6. 破棄開始時に無効化し、予約から除外します。子を逆順に破棄し、所有する解除処理を逆順に実行して Store、Output、入力イベントを外し、onDestroy、部品・スコープ参照の解放へ進みます。初期化失敗でも作成済みの範囲を解放し、一つの解除に失敗しても残る解除を続けます。遅延コールバックは生存と世代を確認し、再生成先に配信しません。

## 共通 UI IR の抽出方法と選択肢

| 案 | 変換コスト・重複 | 描画先への依存と回帰リスク |
|---|---|---|
| ViewPlan を両方で直接読む | 追加の表が少なく、当初の Web 変更が小さい | 負の参照、イベント末尾、タグ、JS 用のキーの解釈が二重化します。後から変更すると両生成器への影響を追いにくくなります。 |
| **共通 UI IR、HTML 要素・属性情報、描画先固有の情報に分ける** | 節点と use の一巡を目標にし、型・ソース・宣言を共有します。移行中は旧形式との一時的な重複が生じます。 | 対応可否を明示できます。変換時に位置・到達性・順序を失う危険があるため、旧出力との照合を先行します。 |

M26.5.1 では後者を選びました。M26.5.2 では検査時に元位置と型付き式を記録し、旧表と新しい表から取り出した各項目を照合しました。到達性、JS、初期 HTML の順に読み取りを切り替え、旧節点表を取り除きました。イベントの呼出先は `call` として記録し、演算子、局所参照、組み込みの操作を参照番号の符号から推定する必要がなくなりました。既存の診断と Source Map 用に値の開始位置を維持します。各表の利用方法は[開発版の共通 UI IR](../../compiler/template-ir.md#開発版の共通-ui-ir)を参照してください。

## 各 Phase の構成と置き換え

各図は同じ都市検索を各段階の構成でビルドした場合の経路です。W は Web の生成物、D は Desktop の生成物で、同じ記号の実行時の行へ続きます。二つのターゲットは別々にビルドできる設計にします。都市検索の Web 版は通常の mount を使い、初期 HTML と Hydration は対応する別の画面で検証します。図中の部品名や API 名は責務を説明するための例です。

交換は一度に一つの責務または部品を対象にします。同じ入力を使う旧実装と新実装をビルド時に選び、[共通の照合例](#共通の照合例)と各段階の追加条件で比較します。説明できない差があれば旧実装を残し、新しい部分の切り替えを止めます。動作中の画面から別実装への移し替えは要求しません。

### Phase 1 macOS 標準部品で都市検索を動かす

**M26.5.1 → M26.5.2 と M31.1 の成果を M31.1.1 で接続**　共通 UI IR の抽出と Web の照合を行う間に、macOS ではウィンドウとイベントループを単独で検証できます。

~~~text
【コンパイル時】
Naxus Application
├─ .nx（親子 Component・State・Action・DI）＋ .html（親子テンプレート）
│  └─ Naxus Compiler → 構文解析・型検査 → 宣言・式・イベント・スコープの解決
│     └─ 共通 UI IR ＋ HTML 要素・属性情報 ＋ 描画先固有の情報
│        ├─ Web Backend → JS 生成 ＋ 対応する Server ルートの初期 HTML 生成 → W
│        └─ Desktop Backend → Native コード生成 → LLVM・リンク → D
└─ Web の CSS → ブラウザへ（Desktop は OS 標準配置、CSS 指定は未対応）

【実行時】
W  Web UI Runtime → Component・Store・イベント・購読・破棄
   └─ mount または Hydration → 直接 DOM 更新 → ブラウザの CSS・配置・描画 → Web 画面

D  Desktop UI Runtime → Component・Store・イベント・購読・破棄
   └─ 生成済みの更新処理 → UI Element Tree（要素・分岐・キー付き行の実体）
      └─ macOS UI Adapter → AppKit の標準配置・部品生成
         ├─ 見出し・段落・件数・一覧 → 標準テキスト・行の部品
         ├─ ラベル付き入力 → NSTextField（編集・選択・IME）
         ├─ 確認・クリア → NSButton（作動通知）
         └─ 各部品を NSWindow に配置 → macOS 画面

入力の戻り経路
NSWindow → AppKit の編集通知／ボタン作動 → macOS UI Adapter
→ 所有者を確認 → 生成済みの change／report／clear → Component・Store → D の更新処理
~~~

**何を作り、何を借りるか**

1. [ViewPlan](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/view-plan.nx) の検査結果を共通 UI IR に移し、Web の到達性解析、直接 DOM 更新、初期 HTML 生成を切り替えます。Desktop Backend を Web のビルドに組み込みません。
2. Web の `BrowserApplication.mount` と Desktop のウィンドウへの接続から、それぞれルート型 `SearchComponent` を解決します。[ViewScopes](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/template/view-scopes.nx) の BrowserApplication 判定、[StoreChecks](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/src/store/store-checks.nx) の JS パッケージ判定と `di/js/scoped` 固定を対象別の公式宣言の解決に分けます。同名の利用者定義は公式宣言として扱いません。
3. Desktop Backend は、親子の生成、`SearchScope`、Store、入力伝播、イベント登録、差分更新、破棄のコードを生成します。Desktop UI Runtime は実体とその寿命を管理します。AppKit は配置、計測、描画、入力を担当し、検索や件数計算は .nx のままです。
4. 親 HTML の 14 行目の `button` から「通常の作動 → `clear()`」を生成します。Naxus のボタン実体に対応する NSButton をアダプターが作り、作動を一度だけ返します。破棄時は配送を止めてから接続を解除し、部品を解放します。次の Phase で交換するのは、この実体に対応する表示と操作の実装です。

**切り替えの条件**　[Web の回帰検証](#m2652-m2644-完了後の-web)と [Native 実証](#m3111-m311-と-m2652-の成果を使う実証)を分けます。都市検索で `3 → 2 → 1 → 0 → 3`、入力値、通知順、購読解除、ウィンドウ間の独立を照合します。独自描画、CSS、GPU はこの実証の前提にしません。

### Phase 2 標準入力と独自描画を組み合わせる

**M31.2・M31.3 の検証結果を利用**　独立した描画比較の結果を使い、文字入力は M31.3 で検証します。次の図はその結果を Phase 1 のアプリへ組み込む場合の構成です。M31.2 単体でこの画面全体を完成させる必要はありません。

~~~text
【コンパイル時】
Naxus Application
├─ .nx（親子 Component・State・Action・DI）＋ .html（親子テンプレート）
│  └─ Naxus Compiler → 構文解析・型検査 → 宣言・式・イベント・スコープの解決
│     └─ 共通 UI IR ＋ HTML 要素・属性情報 ＋ 描画先固有の情報
│        ├─ Web Backend → JS 生成 ＋ 対応する Server ルートの初期 HTML 生成 → W
│        └─ Desktop Backend → Native コード生成 → LLVM・リンク → D
└─ Web の CSS → ブラウザへ（Desktop は OS 標準配置、CSS 指定は未対応）

【実行時】
W  Web UI Runtime → Component・Store・イベント・購読・破棄
   └─ mount または Hydration → 直接 DOM 更新 → ブラウザの CSS・配置・描画 → Web 画面

D  Desktop UI Runtime → Component・Store・イベント・購読・破棄
   └─ 生成済みの更新処理 → UI Element Tree（要素・分岐・キー付き行の実体）
      └─ macOS Layout Adapter → 各実体の位置・寸法・表示範囲
         ├─ 標準部品の領域 → NSTextField／NSTextView → AppKit の描画面 A
         └─ 独自描画の領域 → 見出し・段落・件数・行・ボタン・背景
            └─ UI Renderer → 文字・矩形・枠線・画像・クリップの描画命令
               └─ Naxus Graphics → E 方式（Metal で領域を保持・更新し、可視範囲を合成）→ 描画面 B
A と B → macOS Window Host が同じ座標・重なり順で表示 → macOS 画面

入力の戻り経路
macOS Window Host
├─ 標準入力領域 → AppKit の編集・選択・IME → change
└─ 独自描画領域 → 位置判定・フォーカス・作動判定 → report／clear
各経路 → 生存中の実体のハンドラー → Component・Store → D の更新処理
~~~

**標準部品からの移し方**

1. macOS の独自描画には [M31.2 で選んだ E 方式](#m312-の描画方式)を使います。独立した 2D 描画例と都市検索の部品移行は別に扱います。
2. 都市検索では、背景・見出し・検索語・件数を先に移し、次に一覧の行、最後に確認・クリアボタンを移します。標準配置側から計測と描画に必要な矩形を受け取ります。入力欄は NSTextField に残し、別の文書編集例では NSTextView を比較対象にできます。
3. クリアボタンの Naxus 実体、表示文字列、`clear()` への接続を維持します。NSButton に任せていた描画を背景・枠線・文字の命令へ移し、同じ矩形をポインターの位置判定に使います。ホバー、押下、取消、フォーカス表示、キーボード作動、支援機能からの作動を一緒に移します。移行済みの部品には旧 NSButton のイベント経路を残しません。
4. キー付き行は実体を保ったまま描画対象を切り替えます。再描画や一時的な画面外への移動で行を破棄しません。AppKit の入力欄と独自描画領域の境界では、クリップ、表示倍率、座標変換、フォーカス移動を統一し、一つの操作を一方だけへ渡します。

**切り替えの条件**　入力中の選択と日本語変換を保ち、作動一回につきクリアの Action が一回、押下取消ではゼロ回になることを照合します。並べ替え、倍率変更、スクロールの後も表示と操作位置が一致し、旧部品・旧描画面からの再通知がないことを確認します。M31.3 では日英混在文の改行、カーソル、選択、候補位置、確定・取消、二重入力の有無を実機で記録し、Phase 4 の比較基準にします。

### Phase 3 CSS とレイアウトを Naxus 側へ移す

**M31.4・M31.4.1**　Phase 2 で AppKit が渡していた矩形を、HTML の要素関係、CSS、表示領域、文字や標準部品の計測結果から計算します。CSS は独立した入力とし、Web では引き続きブラウザが解決します。

~~~text
【コンパイル時】
Naxus Application
├─ .nx（親子 Component・State・Action・DI）＋ .html（親子テンプレート）
│  └─ Naxus Compiler → 構文解析・型検査 → 宣言・式・イベント・スコープの解決
│     └─ 共通 UI IR ＋ HTML 要素・属性情報 ＋ 描画先固有の情報
│        ├─ Web Backend → JS 生成 ＋ 対応する Server ルートの初期 HTML 生成 → W
│        └─ Desktop Backend（S を取り込む）→ Native コード生成 → LLVM・リンク → D
└─ .css
   ├─ Web 用の CSS → ブラウザへ
   └─ Desktop 用の CSS → 解析・対応範囲と元位置の検査 → スタイル規則 S

【実行時】
W  Web UI Runtime → Component・Store・イベント・購読・破棄
   └─ mount または Hydration → 直接 DOM 更新 → ブラウザの CSS・配置・描画 → Web 画面

D  Desktop UI Runtime → Component・Store・イベント・購読・破棄
   └─ 生成済みの更新処理 → UI Element Tree（要素・分岐・キー付き行の実体）
      └─ Style Resolver ← S の規則・現在のタグ／属性・親子／兄弟順・操作状態
         └─ Computed Style（実体ごとのスタイル値）
            └─ Layout Engine ← 表示領域・文字計測・標準入力の希望寸法
               └─ Layout Tree（実体ごとの矩形・クリップ・表示範囲）
                  ├─ 入力矩形 → macOS UI Adapter → NSTextField／NSTextView → A
                  └─ 表示対象の矩形とスタイル → UI Renderer → 描画命令
                     └─ Naxus Graphics → macOS 描画実装 → B
A と B → macOS Window Host が同じ座標・重なり順で表示 → macOS 画面

入力の戻り経路
macOS Window Host → Layout Tree の矩形・クリップで対象を特定
├─ 標準入力 → AppKit の編集・選択・IME → change
└─ 独自描画部品 → フォーカス・作動判定 → report／clear
各経路 → 生存中の実体のハンドラー → Component・Store → D の更新処理
~~~

**スタイルから配置までの移し方**

次の HTML と CSS は配置の計算例です。元の都市検索にクラスやラッパーを追加する必要はありません。

~~~html
<div class="search-panel">
  <input class="search-input">
  <button class="clear-button" type="button" (click)="clear()">クリア</button>
</div>
~~~

~~~css
.search-panel { display: flex; gap: 8px; padding: 16px; }
.search-input { flex: 1; }
.clear-button { width: 100px; background: #2563eb; color: white; border-radius: 6px; }
~~~

1. 都市検索の無変更版を比較用に残し、別の配置例でツリー、タブ、分割ペイン、テキスト欄、長い一覧を組み合わせます。そこで必要な寸法・余白、色・フォント、Flexbox の範囲を決めます。未対応のセレクターやプロパティ、値は CSS の元位置で診断します。CSS 読み込み自体が未対応の段階では .nx の `styleUrl` を指します。
2. HTML 要素・属性情報から生成したタグ、id、class、属性の現在値を、実行時の要素に関連付けます。例えば `.search-panel > button.clear-button` には要素の親子関係、`ul li:first-child` には現在の要素順が必要です。これは情報を残す理由を示す例です。対応するセレクターの範囲は別途決めます。分岐や反復の内部境界を HTML の兄弟要素に数えません。
3. Style Resolver が適用する規則を決め、実体ごとにスタイル値を求めます。Layout Engine は利用可能な幅・高さと内容の寸法から位置と大きさを計算します。出力する矩形を、標準入力の配置、独自描画、クリック判定、アクセシビリティの位置情報で共有します。配置が変わっても入力実体と購読は維持します。
4. 上の例で、パネルの外幅を 600、左右の内側余白を各 16、間隔を 8、ボタンの外幅を 100 とします。他の余白・枠と最小幅の制約を除いた場合、入力の外幅は `600 − 32 − 8 − 100 = 460` です。入力は x = 16、ボタンは x = 484 から配置します。ウィンドウ幅が変われば再計算し、入力欄は標準部品の位置更新、ボタンは描画と操作範囲の更新に同じ結果を使います。
5. 初期に外部の CSS 解析器やレイアウトライブラリを使う場合も、入出力は元位置付きの規則、計測結果、実体ごとの矩形に揃えます。後で独自実装と同じ条件で比較し、対象のアダプターとビルド設定を交換します。ライブラリの内部節点と Naxus の要素実体は別管理にします。

**切り替えの条件**　ウィンドウ幅、表示倍率、表示言語を変え、折り返し、配置、選択、入力位置、操作対象を照合します。長い一覧では表示範囲に応じて描画量を抑え、画面外の行と削除した行の寿命を区別します。CSS 指定を持たない元の都市検索でも操作と通知に差がないことを確認します。

### Phase 4 文字編集とイベント配送を Naxus 側へ移す

**M31.3 の成果を利用し、M31.5〜M31.8 の操作で検証**　Phase 3 に残した標準入力欄を部品単位で交換します。OS の IME とフォントを引き続き利用します。M31.17〜M31.19 で単一行、複数行、文書編集アプリの順に独自編集を組み込みます。標準版を既定とする設定の変更は、比較結果を基に別途判断します。

~~~text
【コンパイル時】
Naxus Application
├─ .nx（親子 Component・State・Action・DI）＋ .html（親子テンプレート）
│  └─ Naxus Compiler → 構文解析・型検査 → 宣言・式・イベント・スコープの解決
│     └─ 共通 UI IR ＋ HTML 要素・属性情報 ＋ 描画先固有の情報
│        ├─ Web Backend → JS 生成 ＋ 対応する Server ルートの初期 HTML 生成 → W
│        └─ Desktop Backend（S を取り込む）→ Native コード生成 → LLVM・リンク → D
└─ .css
   ├─ Web 用の CSS → ブラウザへ
   └─ Desktop 用の CSS → 解析・対応範囲と元位置の検査 → スタイル規則 S

【実行時】
W  Web UI Runtime → Component・Store・イベント・購読・破棄
   └─ mount または Hydration → 直接 DOM 更新 → ブラウザの CSS・配置・描画 → Web 画面

D  Desktop UI Runtime → Component・Store・イベント・購読・破棄
   └─ 生成済みの更新処理 → UI Element Tree（要素・分岐・キー付き行の実体）
      ├─ S ＋ 現在の属性・操作状態 → Style Resolver → Computed Style
      │  └─ スタイル値 ＋ 表示領域 ＋ Text Engine の計測結果 → Layout Engine → Layout Tree
      ├─ macOS のイベント ＋ Layout Tree の操作範囲 → Event System
      │  └─ Focus Manager → 作動／キー／選択／ドラッグの配送先
      └─ Text Editor ← フォーカスのある入力実体への編集・IME 通知
         └─ 本文・カーソル・選択・変換範囲・Undo／Redo・スクロール位置
Text Editor ⇄ Text Engine ⇄ macOS フォント接続（字形・改行・文字位置）
Layout Tree ＋ 文字位置 ＋ 編集・操作状態 → UI Renderer → 描画命令
→ Naxus Graphics → macOS 描画実装 → macOS Window Host → macOS 画面

入力の戻り経路
macOS のキー・ポインター → macOS Event Adapter → Event System → Focus Manager
macOS IME ⇄ NSTextInputClient を介した接続 ⇄ Text Editor（変換範囲・候補位置）
Text Editor の編集／ボタンの作動 → 生成済みハンドラー → Component・Store → D の更新処理
~~~

**入力欄の移し方**

1. 標準入力で M31.3 の操作列を記録します。Naxus の入力実体がモデル値、編集中の文字列、選択・変換範囲を区別できるようにし、同じ操作列を独自編集側へ与えます。親からの値反映では編集通知を再送しません。
2. NSTextField／NSTextView に委ねた編集を Text Editor に移します。Text Engine の同じ計測結果から、折り返し、クリック位置に対応する文字、カーソル、範囲選択の矩形を求めます。IME へ返す候補位置は、スクロール位置と表示倍率を反映して画面座標へ変換します。変換中のキーをアプリのショートカットに二重配送しません。
3. 都市検索の生編集は下図の経路で同期通知します。元の .nx にある Action と Selector をそのまま使います。確定入力を要求する別のバインディングでは、変換中の文字を部品に保持し、確定時だけ対応する通知を送ります。
4. 検証範囲を小さなテキスト編集アプリへ広げます。ファイルを開き、一覧をバックグラウンドで更新しながら日本語を編集し、選択、ドラッグと取消、スクロール、文書切替、クリップボード、保存・再表示を試します。複数ウィンドウではペインの分離・再結合と倍率の異なる画面への移動を試します。

~~~text
入力実体の現在値 → 子 change(keyword.value) → searched.emit → 親 search
親のクリアボタン → clear → search("")
両経路 → dispatch(SetQuery) → SearchState.setQuery → 依存する Selector の評価
→ snapshot 確定 → 変更された購読先へ登録順に配信（通知途中から更新を予約）
→ ハンドラー終了時の子 Input 伝播 → 予約をまとめて入力を安定化
→ 生存する要素・分岐・キー付き行の更新
→ 必要なスタイル解決・文字計測・配置 → UI Renderer → Naxus Graphics → 表示
~~~

| 変更 | 再計算と再描画の範囲 |
|---|---|
| 色だけの変更 | 該当するスタイルと描画を更新します。寸法を再計算しません。 |
| 幅・文字列の変更 | 影響する文字計測、折り返し、配置と描画を更新します。 |
| 行の並べ替え | キーを維持し、兄弟順に依存するスタイル、配置、操作範囲と描画を更新します。 |
| カーソル点滅・スクロール | カーソル領域または表示範囲を更新します。点滅ごとに Store を更新しません。 |

**切り替えの条件**　Web、標準入力、独自入力で同じ編集通知列の結果を比較します。日英混在文、変換継続、確定、取消、候補矩形、変換中の終了を自動検査します。[OS の IME を通す自動打鍵](#desktop-の共通ツールによる自動打鍵)、合成した編集通知、物理操作や候補パネルの目視は区別して記録します。保存取消・失敗時に原本と未保存の内容を保ち、ペイン移動後も選択・フォーカス・編集中の文書を保つことを確認します。未確認の操作が残る入力部品は標準実装を利用できます。

### Phase 5 OS 別の接続を分離して複数 OS へ展開する

**今回の範囲**　[M31.11〜M31.20](../../ROADMAP.md#m3111-以降の独自-ui-エンジン) では、Phase 5 のうち OS 接続の分離を先に進めます。M31.11 で macOS の Platform Adapter を実装し、M31.1 のウィンドウとイベントループを通します。以降は描画、文字、入力、ファイルなどの機能を統合するたびに macOS 側の接続を追加します。Windows・Linux 用の仮実装は用意しません。

下図は移植後の最終構想です。今回リンクするのは macOS 版だけです。移植先の OS API 名は候補です。

~~~text
【コンパイル時】
Naxus Application
├─ .nx（親子 Component・State・Action・DI）＋ .html（親子テンプレート）
│  └─ Naxus Compiler → 構文解析・型検査 → 宣言・式・イベント・スコープの解決
│     └─ 共通 UI IR ＋ HTML 要素・属性情報 ＋ 描画先固有の情報
│        ├─ Web Backend → JS 生成 ＋ 対応する Server ルートの初期 HTML 生成 → W
│        └─ Desktop Backend（S を取り込む）→ Native コード生成 → LLVM・リンク → D
└─ .css
   ├─ Web 用の CSS → ブラウザへ
   └─ Desktop 用の CSS → 解析・対応範囲と元位置の検査 → スタイル規則 S

【実行時】
W  Web UI Runtime → Component・Store・イベント・購読・破棄
   └─ mount または Hydration → 直接 DOM 更新 → ブラウザの CSS・配置・描画 → Web 画面

D  Desktop UI Runtime → Component・Store・イベント・購読・破棄
   └─ 生成済みの更新処理 → UI Element Tree（要素・分岐・キー付き行の実体）
      ├─ S ＋ 現在の要素情報 → Style Resolver → Computed Style
      ├─ Text Editor ⇄ Text Engine → 文字計測・字形・改行・カーソル位置
      ├─ スタイル値 ＋ 文字計測 ＋ 表示領域 → Layout Engine → Layout Tree
      └─ Event System ⇄ Focus Manager ⇄ 入力実体・Text Editor
Layout Tree ＋ 文字位置 ＋ 編集・操作状態 → UI Renderer → 描画命令 → Naxus Graphics

各担当が OS 別アダプター（Platform Adapter）を呼ぶ
Window Host ⇄ ウィンドウ・倍率・表示面・イベントループ
Event System／Text Editor ⇄ 入力・IME・支援機能・クリップボード
Text Engine ⇄ フォント探索・読み込み・OS 固有の文字処理
Naxus Graphics ⇄ 描画資源・表示面への送信・完了通知
アプリの OS 連携 ⇄ ファイル選択・通知・終了要求

対象ごとに一組をリンク
├─ macOS   → AppKit・macOS の IME／フォント・Core Graphics／Metal 等 → macOS 画面
├─ Windows → Win32・Windows の IME／フォント・D3D12 等 → Windows 画面
└─ Linux   → Wayland 等・Linux の入力／フォント・Vulkan 等 → Linux 画面

入力の戻り経路
各 OS → 選択したアダプター → Event System・Focus Manager／Text Editor
→ 対象実体の生成済みハンドラー → Component・Store → D の更新処理
~~~

**macOS 固有の処理の分け方**

1. ウィンドウ生成、サイズ・倍率変更、終了要求は Window Host に返します。OS のイベントループが通知する入力を共通の操作と編集通知へ変換します。キーやマウスの生のコード、IME 固有の範囲表現はアダプターで変換します。
2. フォントや描画デバイスの取得は OS 側に残します。Text Engine は計測と字形を、Naxus Graphics は描画面・資源と送信完了を扱います。ファイル選択やクリップボードは専用の接続を使い、描画命令の経路を通しません。

**macOS での完了条件**　都市検索とファイル一覧付きテキストメモを、開発 SDK から独自 UI でビルドします。共通の要素ツリー、配置、編集状態、描画命令に AppKit や Metal 固有の型を持ち込まず、終了時はイベント配送を止めてから各資源を解放します。アプリ側で OS 固有ヘッダーを追加したり、生成コードを手修正したりせずにビルドできることを確認します。自動打鍵用のホストは試験時に限ってリンクします。

**共通規則と macOS の所有範囲**　[課題 #28](https://github.com/naxus-lang/naxus-docs/issues/28) の共通処理は `naxus/compiler/desktop-core/src` の非公開 Native モジュールに置きます。開発 SDK のビルド時に、同じ SDK の `@naxus/reactive/reactive-policy.nx` を変更せずに作業先に置き、Native オブジェクトに含めます。次表の接続ファイルは同じリポジトリの `compiler/runtime` 内です。`naxus_macos_core.h` は同じ構成のモジュールと結合します。アプリから直接利用する ABI は設けません。

| 対象 | Naxus で扱う規則と状態 | macOS での変換、所有と解放 |
|---|---|---|
| 要素 | `elements.nx` の `stage` で親、世代、種類と配置順を検査し、確定後は `retire` で子から外します。 | `naxus_ui_tree.h` の `NXTree` が `NSNumber` や行キーの `NSArray` を順序番号に引き直します。確定前の失敗では下書きだけを解放し、`clearTree` で要素と対応表を破棄します。 |
| Store | `dispatch.nx` が変更スロットとセレクターの依存を照合し、`subscriptions.nx` が登録順と解除を管理します。`elements.nx` は [#17](https://github.com/naxus-lang/naxus-docs/issues/17) の `ReactivePolicy.deliver` で配送前に接続・購読を再確認し、初回と変更時だけ通知します。 | `naxus_desktop_store.h` の `NXScope` は `NXMethod` と値の `NSDictionary` を保持します。変更表は配送・巻き戻し後に解放し、`detach:` で購読と保留通知を除き、`clearBindings` と `dealloc` で登録表を解放します。通常の値とメソッドの生成経路は [#30](https://github.com/naxus-lang/naxus-docs/issues/30) と接続します。 |
| 配置・入力 | `layout.nx` が寸法、最小値と Flex の余白配分を解決し、`input.nx` がフォーカス候補、当たり判定、押下と起動を決めます。 | `naxus_ui_layout.h` で計測値を論理座標に変換し、パネルごとに一時表を解放します。`naxus_ui_events.h` と `naxus_desktop.m` で `NSEvent` と `NSControl` を対応させ、終了時に responder と配送先を外します。 |
| 編集・履歴 | `editor.nx` の `Change` が初期 UTF-8 本文、未確定の差分と履歴を所有します。`Selection` の始点・終点と変換範囲は Unicode スカラー単位です。取消は選択方向とスクロール位置を復元し、確定は変更時だけ履歴と通知を各 1 件増やします。 | `naxus_desktop_input.h` と `naxus_desktop_multiline.h` が IME と通信します。`naxus_ui_edit.h` の `NXEditBuffer` は表示用の `NSMutableString` と下位サロゲートの位置を更新し、UTF-16 の `NSRange` に変換します。リセット・破棄時に両方の表と差分の文字列を解放します。 |
| 描画 | `paint.nx` が表示段階、塗り、境界、フォーカス枠、文字の順序・色・寸法を決めます。 | `naxus_ui_renderer.h` がフレームとクリップを付け、描画用の `NSString` を保持します。リストは要素・配送先を保持せず、更新と終了で手放します。字形の取得と GPU への送信は接続側で行います。 |

カーソル移動と削除は書記素の境界を用います。macOS では `rangeOfComposedCharacterSequenceAtIndex:` の結果をスカラー位置に戻して共通処理へ渡します。標準の書記素 API と [#23](https://github.com/naxus-lang/naxus-docs/issues/23) の文書・ペイン間の所有は別途設計します。スタイル辞書、子の走査と再計測、Store 値の変換は移行中です。

`naxus-benchmarks/benchmarks/desktop-core/check.sh` でソース、生成 IR、外部シンボル、実行ファイルのリンク先を検査し、Apple の型やリンクを混入させた負例も確認します。独立実行の本文・方向付き選択・履歴・通知を macOS の同じ操作列と比較します。合成入力、OS 経由の IME、VoiceOver、実画面の倍率変更はそれぞれ区別して記録します。

**後日行う移植と配布**

1. 移植先で、まずウィンドウと独立 2D 例、次に都市検索、最後に文書編集アプリを接続します。既存の Component、Store、スタイル解決、配置、編集、UI 描画の各処理を共用します。OS 固有の操作が必要な場合は対象と元位置を示し、共有テンプレートに暗黙の動作差を作りません。
2. M31.9 の配布検証では各 OS 用に実行ファイル、リソース、必要なランタイムをまとめます。SDK のない環境での導入、起動、更新、削除を確認し、署名などの手順を OS 別に記録します。

**移植後の比較条件（M31.10）**　3 OS で同じ文書と操作を使い、入力、選択、通知順、終了後の解放を検証します。ビルド、起動、入力から表示までの遅延、フレーム間隔、メモリ使用量を OS ごとに測ります。Windows は Defender 有効の通常の NTFS を基準とします。OS 固有のフォントや IME の差は、共通の動作条件と分けて記録します。

### 都市検索の各部品を引き継ぐ順序

| 対象 | Phase 1 | Phase 2 | Phase 3 | Phase 4 | Phase 5 |
|---|---|---|---|---|---|
| 共通 UI IR と HTML 情報 | 型・式・所有者と HTML の関係を抽出 | 同じ節点から標準／独自の描画へ接続 | CSS がタグ・属性・兄弟順を参照 | 同じ入力・作動の意味でコード生成 | 各 OS で同じ検査結果の形式を使用 |
| Web | 直接 DOM 更新と初期 HTML を照合 | 直接 DOM 更新を維持 | CSS はブラウザで処理 | 既存の入力経路を維持 | Desktop の OS 依存を持ち込まない |
| 見出し・検索語・件数 | AppKit のテキスト | Naxus が文字を描画 | CSS と配置結果を反映 | 共通の文字計測を利用 | OS 別のフォントに接続 |
| 確認・クリア | NSButton | 独自描画と作動判定 | 計算した矩形で作動判定 | 共通のイベント配送 | OS ごとの操作を同じ作動へ変換 |
| 検索結果 | 標準部品とキー付き実体 | 行を独自描画 | 表示範囲を計算 | 変更範囲だけ更新 | 同じキーと寿命を維持 |
| 検索入力 | NSTextField | 標準入力を維持 | 計算した矩形に標準入力を配置 | Text Editor と macOS IME | Text Editor と各 OS の IME |
| 配置 | AppKit | AppKit と領域の共有 | Naxus 側の Layout Engine | 文字計測と連携 | 各 OS の寸法・倍率に追従 |
| 描画・表示 | AppKit | 標準入力と Naxus Graphics を合成 | CSS の値を描画命令に変換 | 入力描画も統合 | OS 別の表示面へ送信 |

## 文書画面の統一と部品の識別

**移行方針（検証中）**　[共通試験](../../ROADMAP.md#m322-共通-ui-ir-と開発環境)と [M32.3.0〜5](../../ROADMAP.md#m323-デスクトップの統一) で、Desktop のアプリ画面はすべて共通 UI IR から生成する構成にします。M31.20 の二例は起動経路が違います。本体 `7f2e31c` の `compiler/` を基準に整理します。

| 対象 | 現行 | 統一後 |
|---|---|---|
| 都市検索 | `examples/store-desktop` が `DesktopApplication` に画面を登録し、`ViewPlan` から Native コードを生成します。 | この経路を広げ、同じ画面の標準部品と独自描画を引き続き比較します。 |
| テキストメモ | M31.20 の `examples/text-editor` は `@naxus/desktop/document` を呼びます。`runtime/document/bridge.m` は既存の delegate を拒み、`window.m` がイベントを取得します。一覧とペインを macOS 側で組み立てます。 | 一覧、編集欄、ペインの配置とイベントの接続を共通 UI IR で表します。アプリが起動・終了とファイル操作を管理し、部品の着脱や別窓への移動でイベントループを作り直しません。文書専用の起動経路を撤去します。 |

### 通常の Native 処理との接続

**通常メソッドと起動（M32.3.0）**　[DESKTOP-0012](https://github.com/naxus-lang/naxus-docs/issues/30) の案 C を採用します。通常の Native 生成器がアプリの入口とメソッド本体を一度だけ生成します。起動前の初期化やファイル読込も同じ命令列に含みます。Desktop は共通 UI IR から画面、入出力、着脱、イベント接続を生成し、`mount` の位置でイベントループに入ります。ハンドラーはテンプレートで解決した宣言と引数型から特定します。ライフサイクルとセレクターを含む各呼出先を入口に加えて到達性を求めます。直接ビルドとプロジェクトのビルドは、その命令列から選んだ Native 入力と Desktop アーカイブを一つの `NativePlan` にまとめます。

**内部の値と所有権**　画面の実体が表示用の値と通知先を保持します。イベントの引数は同期呼び出しの間だけ借用し、画面に残す文字列や行は画面側でコピーします。結果を受け取った接続側は表示用の値に変換した後、所有する Native の文字列、文字列を含む構造体と一覧を解放します。UI のコールバックを含む生成単位では文字列の返値を借用に変える最適化を抑止します。通常メソッドの引数、返値、構造体、列挙型、例外、ハンドルの後始末は Native の規約に従います。イベントの境界まで届いた失敗はそこで例外の所有物を解放し、次の入力で新しい呼び出しを始めます。子を外すときは通知を解除してから終了処理を呼びます。

**検証**　macOS 開発 SDK で `compiler/scripts/bootstrap/test-desktop-structure.py` と `compiler/scripts/bootstrap/test-desktop-native.py "$NAXUS_SDK" --keep "$OUT"` を実行します。後者の出力先には新しいディレクトリを指定します。`--lifecycle` を加えると、通常のアプリ起動中に初回の失敗、再試行、子から親への通知を通し、最後に未処理の例外で起動を失敗させて終了処理を検査します。

**画面操作**　各構成の `files/store-desktop` と `transfer/store-desktop` で `naxus run`（Release は `--release`）を起動し、クリアボタンで `input.txt` を読み込みます。ファイルがない場合の操作、起動したまま日本語の本文を用意した後の再試行、入力部品から親への通知、終了時の解放を確認します。ここで確認する入力部品は単一配置です。同型の子の複数配置と文書画面の移行は後続の判断に残します。

**文書画面への適用（M32.3.4〜5）**　読込結果を複数行エディターへ渡し、保存と失敗時の復旧を確認してから、検索・一覧・分割ペインを統合します。アプリがイベントループを一つ持ち、文書が本文と履歴、各ペインが選択とスクロールを保持します。表示先を移すときは旧接続からの入力を止めます。[撤去判定](../../ROADMAP.md#m323-デスクトップの統一)では旧版を比較に使い、移行先から文書専用経路を呼び出しません。

### 部品の配置と寿命

**配置の識別**　M31.5 の Desktop と初期 HTML は、同じ型の子の重複や入れ子を制限していました。Desktop の対応範囲は [M32.3.1](#m3231-の-desktop-の実体) に記載します。SSR の入力欄はファイル番号と要素番号だけでは同じテンプレート内の複数の実体を区別できません。制限を外す前に次の動作を試験します。

- 親の実体、テンプレートの配置位置、反復のキーを使って同型の子を区別する案を検証します。SSR と Hydration では同じ配置に入力とフォーカスを戻し、別の行や別世代の HTML に誤って接続しません。識別子の具体的な形式は未決定です。
- 画面を閉じた後の予約や通知を破棄し、同じ場所に作り直した部品には届けません。編集ペインの移動では文書の寿命と表示先の寿命を分け、選択、未保存の本文、履歴を維持します。
- OS の窓、IME、ファイルパネル、フォント計測、支援機能と描画面の接続はアダプターに残します。再利用できる編集処理や Graphics は維持し、アプリ固有の画面構成やイベントループをアダプターに持ち込みません。

### M32.2.1 の共通試験

本体 `7f2e31c` に共通 UI IR と CSR 生成器の変更を加えた版で確認しました。対象はコンパイル時の配置と CSR の寿命管理です。新しい言語仕様、公開 API、共通の仮想 DOM は追加していません。

[定義と実体の区別](../../compiler/template-ir.md#部品の定義と実体)に従い、子の入出力、部分木の範囲、分岐の相手、反復キー式を検査済みの参照から読みます。`compiler/src/template/template-parser.test.nx` の `placements` は Web 用の表の有無を切り替え、別ファイルの同じ局所番号、同一の子定義、双方向結合、出力先、分岐内の反復と不正な参照を照合します。実ファイルの解決では `test-templates.py` で同じ子を複数の親から参照し、一経路だけ DI スコープがない場合の拒否と復旧を確認します。

`compiler/scripts/bootstrap/fixtures/component-instances/` に Naxus の例と `steps.json` があります。開発 SDK の絶対パスを `DEST` に指定し、本体直下で `python3 -B compiler/scripts/bootstrap/test-component-instances.py "$DEST"` を実行します。`instance-server/` の Naxus アプリがローカルで HTML と検索応答を返します。試験側がコンパイル済み ES Module をそのまま Chrome に読み込ませ、操作、通信の保留・再開と観測を行います。現行 SDK では試験用ポートをビルド前に定数として指定します。静的 JS の配信は [WEB-0008](../../issues/active/web/0008-native-origin.md) で扱います。

`cases` に各ケースの操作列を定義し、毎回新しい画面から始めます。`L` と `R` は順に入力値、応答件数、表示順の各行（編集値と初期値受信後の通知回数）です。省略した側は前の値を維持し、`null` は除去を表します。`events` はその操作で観測するログの全順序です。`row` は表示順、`selection` はフォーカス先の値と選択の開始・終了です。番号は 0 から始まり、終了位置は含みません。`hold` と `reply` は保留・解放する要求の試験用の名前です。
Chrome で Debug・Release ともに9ケース、各86操作を照合しました。

- `live`、`recreated`、`late-notification` は要求ごとの `Subject` を新旧両順で通知します。左を閉じても右は入力でき、行を逆順にしても同じ入力要素、編集値、選択範囲、フォーカス、Store の購読順が残りました。削除した行や閉じた側の通知は0回です。空表示を経て同じキーを再追加すると新たに初期値を受け取ります。
- `nested` は二重反復の同一行に同じ型の子を二つ置きます。キーを保って名前を変更し、各子の編集値の独立と、出力先が新しい行データを読むことを確認しました。
- `http-live`、`old-first`、`new-first`、`explicit-cancel` は同じ `POST /test/search` の応答を Chrome で保留します。左を残す対照例では「東」の完了処理が1回です。再生成または明示取消の後は旧要求の通信中断を観測し、解放順によらず旧処理が0回、「京」の新処理が1回、右への誤配送が0回でした。結果の適用前に完了処理への進入を記録します。
- `queued` は通信中断だけでは検査できない場合です。デバッガーで本文「1」の読込後、要求の有効性を調べる直前に停止します。登録済みの閉じる・開く処理と描画更新を実行し、旧所有者が無効で要求が登録から外れたことを確認して再開します。旧処理は0回、新処理は1回でした。

M32.3.1 は Native の状態と解除先を配置ごとに分け、同じ操作と期待値を照合します。M32.6.1 は初期表示と要求間の分離、M32.6.4 は接続後の操作に加え、接続前の入力・フォーカスと別世代からの復旧を検証します。初期 HTML の拒否条件を維持します。文書専用経路の撤去は M32.3.5 です。

### M32.3.1 の Desktop の実体

[#22](https://github.com/naxus-lang/naxus-docs/issues/22) の案 C では [配置と寿命](../../compiler/template-ir.md#desktop-の配置と寿命) を共通の検査結果から読みます。Native は定義ごとに描画とイベントを生成し、配置ごとに親、接続先、入力の取得元を渡します。固定の子も反復行も窓単位の Naxus の値の表で管理します。実体ごとに描画コード、辞書、解除用クロージャを作りません。明示的に所有する object は通常の Native の初期化と解放を実体ごとに実行します。

同型の兄弟、入れ子、真偽値フィールドの分岐、整数列をキーにする反復と二重反復を対象にします。行の出力から親へ渡す値は、その行または外側の行の文字列とイベント値です。Flex パネル内の子、未対応の式やキーは、該当する HTML の元位置で生成前に診断します。部分更新、仮想化、文書やペインの寿命は別の工程です。

#### 共通操作の再生

macOS の開発 SDK を指定し、naxus の `compiler` で実行します。同時に別の Chrome 試験や性能測定を走らせません。

~~~sh
python3 -B scripts/bootstrap/test-desktop-structure.py
python3 -B scripts/bootstrap/test-desktop-instances.py "$NAXUS_SDK"
~~~

[操作試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-desktop-instances.py)は SDK の検査表を照合し、複製に試験用の通信宣言を 1 ファイルだけ追加して再照合します。コンパイラ・ランタイム・ライブラリは変更せず、この同じ複製で Web CSR、Desktop、対向の Naxus サーバーをビルドします。Web はブラウザーの既存クライアントを使います。Desktop は応答の購読先と要求番号を実体に登録します。試験用の接続先は明示したポートの `127.0.0.1` だけです。通信宣言は通常の SDK に含めず、通信を使わない実行ファイルには OS の通信アダプターをリンクしません。Desktop の公開 HTTP API は未決定です。

Desktop の生成器は、試験用パッケージ `@naxus/desktop/http-client` に解決した宣言から対象メソッドを選びます。アプリが独自に定義した同名の `HttpClient` は通常の Native メソッドとして処理します。[構造試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-desktop-structure.py)では、宣言やシンボルの照合を外すと失敗することを確認します。

[共通の操作列と期待値](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/fixtures/component-instances/steps.json)を変えず、Chrome はヘッドレスで、macOS は同じ生成 LLVM と SDK の AppKit アダプターを非表示の窓に接続して検査します。標準部品は AppKit のフィールドエディター、独自描画は入力欄自身へ同じ操作を送り、入力先と選択範囲も照合します。CLI の生成物についてはビルドの成功を確認します。非表示試験は前面での物理キー入力や日本語変換の確認を含みません。

- 通信の対照例では生存中の要求を 1 回だけ処理します。本文の読み込み後に配送を保留し、実体の再生成または明示取消を挟みます。旧応答を先に解放した場合も、新応答を先に解放した場合も、旧処理と別の実体への誤配送は各 0 回、新処理は 1 回です。完了時に同じ要求を再度配送しても表示や通知は変わりません。
- 共通操作の外でも、POST の送信後、応答を受け取る前に部品を破棄します。OS 側で取消完了を受け、要求・購読・予約が残らず、残った部品は編集を続けられることを確認します。
- [desktop-state](https://github.com/naxus-lang/naxus-benchmarks/tree/main/benchmarks/desktop-state) は同型の入力欄を増やしたときのコード共有、Store の共有と個別の切断・再接続を別に確認します。旧ブラウザー例だけは比較用 SDK を使います。

### M32.3.4 の文書とペイン

[テキストメモ](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/text-editor)で、[複数行の入力](../../packages/desktop.md#複数行の本文を編集する)、保存と復旧、一覧と分割ペインを順番に検証します。開発 SDK の内部接続を使います。

| 所有者 | 保持するもの | 更新と解除 |
|---|---|---|
| アプリ | 開いている文書、ファイル入出力と未保存時の判断 | 保存に成功したときだけ保存先と保存時の本文を更新します。破棄を選んだ場合も、次の読込が成功するまで現在の文書を保持します。 |
| 文書 | 本文、保存時との差、取り消し・やり直しの履歴 | 同じ実体の同じ本文に結び付いた二つの編集欄で履歴を共有します。別の文書を読み込んだときは本文が同じでも履歴を初期化します。 |
| ペイン | カーソル、選択の始点と終点、スクロール位置 | 他のペインからの変更を自分の選択位置に反映します。分離・再結合ではこれらの値を移し、移動前の入力接続を無効にします。 |

検索中のファイル一覧は通常ファイルの名前をワーカーで取得し、実体の世代が一致する場合だけ結果を渡します。アプリは前回の一覧と比較して、残ったファイル名のキーを維持します。終了時は購読とタイマーを解除し、実行中の取得が終わるまで待ちます。分離した窓を閉じるとペインが元の位置に戻り、アプリのイベントループは増えません。

[試験手順](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-desktop-edit.py)では、Debug と Release の通常ビルドを直接ビルドと比較します。操作は非表示の窓で行い、変換入力、ファイルパネルの応答、全画面の切替通知を合成します。書き込み途中の失敗は試験プロセスだけにファイルサイズの上限を設けて起こします。

**終了の判断**　主窓を閉じる操作とアプリの終了要求は、どちらもルートの任意の [`onClose(): boolean`](../../packages/desktop.md#閉じる前に確認する) に渡します。同じ文書を扱う二つの操作で保存判断を共有でき、編集部品がアプリの終了を決めずに済みます。通常の Native 呼び出しを使い、許可された場合だけ終了時の購読解除と破棄に進みます。判断の処理中にエラーが起きた場合も窓を維持します。子の同名メソッドは呼びません。

文書例では変換中に終了を拒否します。未保存なら保存・破棄・取消を確認し、保存先の選択を取り消した場合や書き込みが失敗した場合も現在の本文と履歴を保ちます。分離窓を閉じる操作はペインの再結合として扱います。

### M32.3.5 の文書専用経路の撤去

[都市検索](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/store-desktop)とテキストメモのどちらも、`App.run` から `DesktopHost.open` を呼びます。生成した画面は共通の `ui_run` に入ります。ペインの分離や再結合ではアプリの delegate を差し替えず、同じループで両方の窓を処理します。

M31.20 の文書窓と専用イベント取得、`@naxus/desktop/document`、専用のリンク入力は撤去します。共通の複数行編集、描画と OS 接続は引き続き開発 SDK に含めます。旧版を比較するには [撤去前の例と同じ版の SDK](https://github.com/naxus-lang/naxus/tree/1a20fddd7d77ea5e4e8b6b6482e825f2098be7fa/compiler/examples/text-editor) を使います。現行版に旧経路への切り替えはありません。

[構造検査](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-desktop-structure.py) は macOS のイベント取得と delegate 設定が共通ループの外に増えていないことを確認します。[編集試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-desktop-edit.py) は例のコピーと専用の文書を使い、Debug と Release で生成 IR、通常ビルドとの一致、SDK の配布内容と旧シンボルの不在を照合します。[前面での試験](https://github.com/naxus-lang/naxus-benchmarks/tree/main/benchmarks/desktop-sdk) は別に実施します。アプリ内の合成キーを実機の日本語 IME に渡す試験では、物理キーボードの動作は確認できません。

## 工程表との対応

Phase はアーキテクチャの変化を表します。工程の完了判定には [M26.5](../../ROADMAP.md#m265-web-とデスクトップの共通-ui-ir)、[M31.1〜M31.7](../../ROADMAP.md#m311-から-m317-までの基本機能)、[M31.8〜M31.10](../../ROADMAP.md#m318-以降の拡張と配布)、[M31.11〜M31.20](../../ROADMAP.md#m3111-以降の独自-ui-エンジン) と [M32](../../ROADMAP.md#m32-web-とデスクトップのアプリ開発基盤) の条件を使います。

~~~text
M26.4.4 完了 → M26.5.1 設計完了 → M26.5.2 抽出・Web 回帰 ─┐
M31.1 ウィンドウ・イベント・終了 ──────────────────────────┴→ M31.1.1 都市検索（Phase 1）
M31.2 独立 2D 比較 ───────────────────────────────────→ 描画実装の選択（Phase 2 で利用）
M31.3 文字・IME の基準 ──────────────────────────────→ 標準入力との比較（Phase 2・4）
~~~

| 工程 | Phase | 工程で確認する範囲と次への引き渡し |
|---|---|---|
| M26.5.1 | 1〜5 の設計 | 都市検索で生成先の境界、型・元位置、診断、通知と寿命を定め、設計を完了しました。 |
| M26.5.2 | 1 | 共通 UI IR を抽出し、Web の直接 DOM 更新、初期 HTML、Hydration と M26.4 の性能を照合します。M31.1.1 に検査結果と比較例を渡します。 |
| M31.1 | 1 | SDK からウィンドウを開き、サイズ変更、フォーカス移動、バックグラウンド処理中の操作、終了と解放を検証します。 |
| M31.1.1 | 1 | M31.1 と M26.5.2 を接続し、都市検索に必要な親子、Store、イベント、解除を標準部品で通します。 |
| M31.2 | 2 | 独立 2D 例で比較し、macOS の基本方式に E を選びました。Phase 2 の部品ごとの置き換えに使います。 |
| M31.3 | 2・4 | 日英混在文、選択、実機 IME を検証し、後の独自編集で同じ条件を再利用します。 |
| M31.4 | 3 | 部品の組み合わせと可変幅・言語・長い一覧を検証し、必要な CSS の範囲を決めます。 |
| M31.4.1 | 3 | 対応 CSS を段階導入し、未対応指定を元位置で診断します。M31.1.1 は標準配置のまま実施できます。 |
| M31.5 | 4 | 都市検索で使った機能から、DOM に依存せず再利用できる範囲を広げます。Web との状態変化の一致と画面破棄時の解除を検証します。 |
| M31.6 | 4 | フォーカス、ショートカット、選択、ドラッグと取消、IME 変換中の誤作動を確認します。 |
| M31.7 | 4 | 文書の選択から保存・再表示、クリップボード、失敗時の保全を確認します。 |
| M31.8 | 4 | 複数ウィンドウ、ドッキング、異なる倍率への移動で編集状態が保たれることを確認します。 |
| M31.9 | 5 | [macOS のローカル導入](#m319-の-macos-ローカル導入試験)まで検証し、残る配布検証は保留します。 |
| M31.10 | 5 | 3 OS の性能比較は移植後まで保留します。 |
| M31.11 | 5 | macOS の Platform Adapter でウィンドウ、入力、倍率変更、終了を処理します。 |
| [M31.12](#m3112-naxus-graphics-の確認) | 2・5 | 独立 2D 例で Naxus Graphics と macOS の描画面を E 方式で接続します。 |
| [M31.13](#m3113-ui-ランタイムと要素ツリーの確認) | 3・4 | 生成した更新処理と要素ツリーを接続し、通知・実体・購読の寿命を管理します。 |
| [M31.14](#m3114-css-の解決とレイアウトの確認) | 3 | スタイルを解決し、配置結果を描画・入力・支援機能で共用します。 |
| [M31.15](#m3115-ui-レンダラーの確認) | 2・3 | 都市検索の配置結果を描画命令に変換し、Naxus Graphics に渡します。 |
| [M31.16](#m3116-イベント配送とフォーカスの確認) | 2・4・5 | 入力を共通のイベント配送とフォーカス管理に渡し、操作の重複を防ぎます。 |
| [M31.17](#m3117-文字計測と単一行編集の確認) | 4・5 | 単一行の独自編集を都市検索に統合し、2 欄の例に広げます。 |
| [M31.18](#m3118-複数行編集の確認) | 4・5 | 複数行編集、変換、選択、履歴とスクロールを接続します。 |
| [M31.19](#m3119-ファイル一覧付きテキストメモの確認) | 4・5 | 独自編集をファイル一覧付きテキストメモに組み込み、文書保全とペイン移動を照合します。 |
| [M31.20](#m3120-開発-sdk-への統合と完成判定) | 2〜5 の macOS 部分 | 開発 SDK で両アプリを動かし、対象範囲の独自 UI エンジンの完成を判定します。 |

**工程の依存関係**　M26.4.4 で Web の回帰判定を整備しました。M26.5.2 では抽出直前の製品から SDK を作り直して比較しました。M27 は Desktop の CSS や M31 全体の完成を待ちません。

M31.9 の残作業と M31.10 を保留し、M31.11〜M31.15 で macOS 用 Platform Adapter、独立描画、要素ツリー、CSS の解決と配置、UI レンダラーを確認しました。M31.16 でイベント配送とフォーカスを、M31.17 で単一行入力を統合しました。M31.18 で複数行編集を確認しました。M31.19 でファイル一覧付きテキストメモに独自編集を組み込みました。M31.20 で両例の通常ビルドと macOS 開発 SDK の対象範囲の完成を確認しました。標準部品版を比較用に残し、既定の切り替えと Windows・Linux への移植時期は別途判断します。M30 は停止を維持します。再開後の M30.2.1 への引き渡しは文書編集例で判断し、M31.8 以降の完了を条件にしません。M29 の並行作業とは独立です。

## 検証計画と合格条件

### 共通の照合例

各操作で文字列全体を一度に置換し、編集通知を 1 回発行します。クリアだけは親のボタンを押します。次の操作は表示反映後に行います。表は期待値です。A〜G は試験側で付ける実体番号です。

| 操作 | 入力欄・検索語・data-query | キーと表示名／実体 | 件数 |
|---|---|---|---:|
| 初期 | 空文字 | 1 東京 A、2 京都 B、3 大阪 C | 3 |
| 京 | 京 | 1 東京 A、2 京都 B | 2 |
| 大阪 | 大阪 | 3 大阪 D | 1 |
| 札幌 | 札幌 | 一覧なし、「該当する都市はありません。」 | 0 |
| クリア | 空文字 | 1 東京 E、2 京都 F、3 大阪 G | 3 |

同期処理の終了時に snapshot、Action 回数、Selector 評価・変更、購読先ごとの配信順、子の値を記録します。反映後に部品の実値、表示順、実体番号、書込み、フォーカスと選択を採取します。入力中は同じ入力実体と選択を維持し、クリックによる標準のフォーカス移動は環境別に記録します。時計時刻や OS のイベント数は一致条件に含めません。

別系列で「京」の再送（dispatch は通り、変更・配信・固定値書込みなし）、東京 → 大阪（件数同値）、札幌 → 名古屋（空表示維持）、同一ターンの連続編集、子の report を確認します。子だけを破棄して購読が 4 → 3、再生成で 4、画面破棄で 0 になることを確認します。予約直後の破棄、旧部品の操作、保持した Store への追加送信で旧所有者への配信・書込みが 0、別ウィンドウの状態が独立していることも確認します。

### M26.5.2 M26.4.4 完了後の Web

1. 抽出直前の製品から SDK を作り直し、変更前後の版、入力、SDK、ブラウザ版、測定条件を記録します。旧版や Safari 改善前後の比較専用 SDK は通常の回帰基準に流用しません。
2. [既存試験群](https://github.com/naxus-lang/naxus/tree/fad427f16dfd997b64061049f86eed6b378648fd/compiler/scripts/bootstrap)の test-templates.py、store_diagnostics.py で型・宣言・重複・Unicode 位置、診断順、失敗時の出力保持を照合します。store_browser.py、component_browser.py、blocks_browser.py と [既存の検索試験](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/features/search/store.test.js) で上記に加え、行移動・同一キーの値変更・重複・初期化失敗・IME・解除を Debug と Release で比較します。フォーム、ルート遷移、統合例も対象です。
3. Server ルートの別例で初期 HTML のエスケープ、境界・版・初期値、既存ノード再利用、遅延接続時の初回操作を確認します。画面不一致では outlet 内、外枠不一致ではマウント先全体の再生成を照合し、未対応 SSR の診断も維持します。
4. 未使用フォーム import 有無で生成 JS の一致、使用中のフック・イベント・Selector・遷移先の残存を確認します。番号圧縮後の Source Map と停止位置、互換な固定文変更の HMR と非互換時の再読込、デバッガーの全再読込、所有者・状態履歴、観測オフの生成物を比較します。
5. [性能判定基準](../common/0007-performance-measurement.md)に従い、ビルド・起動・単一更新・一覧・遷移を再測定します。Chrome、Safari、Firefox ごとに同じ環境で予熱し、前後の順序を交替します。入力待ち、処理、次の描画待ちを分け、レイアウト、ペイント、メモリ、観測ありの測定は別走行にします。意味の差異と再現する低下を解消し、判定不能は未確認として残します。[既存の記録](../../development/benchmarks.md#ブラウザ別の回帰判定)と[実行手順](https://github.com/naxus-lang/naxus-benchmarks/blob/ad15efe846b335412589194502016295bc0f114c/benchmarks/frontend/README.md)に従い、DOM 反映と実際の提示を別に記録し、提示を取得できない場合は未取得とします。Playwright CLI は測定側に限定し、通常走行とデバッガー・トレースを分けます。
6. [ADR 0087 の全件逆順](0087-browser-rendering.md#m2644-の全件逆順)に沿い、[nxRepeat](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/runtime/js/nxRepeat.mjs) に移動順の選択を残します。共通 UI IR はキー、所有者、最終順と破棄を表し、ブラウザを判定しません。余分なラッパーや境界ノードで単一 li の条件を壊さず、moveBefore がある経路と Firefox の代替経路を維持します。
7. moveBefore がなく、既存の Safari の vendor・UA 判定に一致し、ul 直下で同数の既存単一 li 行が完全に逆順になる場合だけ専用経路を使います。is 属性、iframe、object、embed、登録済みカスタム要素などの除外条件を維持します。フォーカス行を固定し、その前に置く行は再挿入を先送りします。一時的な取り外しで行を破棄せず、子と購読を維持します。10,000 行の通常・中央フォーカスと適用外の一覧を照合します。Safari の改善前後の専用比較と通常の回帰判定を分け、Chrome・Firefox の RECHECK 項目を再確認します。

### M26.5.2 の照合結果

変更前後とも、テンプレート・コンポーネント・Store の診断 78 件、ルートとフォーム、初期 HTML の再利用と不一致時の修復、Source Map、HMR、デバッガーを含む 13 本の試験を通過しました。7 例の Debug・Release 計 14 ファイルで JS が一致しました。別の Server 例では Store の有無ごとに、描画用ソース、HTML 出力、接続用 JS、Client に切り替えた JS が一致しました。

都市検索の `city.test.js` は Debug と Release の両方で A〜G の行実体、配信順、配信途中の予約、反映までの旧表示、書込み、フォーカスと選択、破棄後の追加送信を確認します。`store.test.js` と合わせて同値再送、同件数、空表示維持、連続編集、購読 4 → 3 → 4 → 0、別のマウントへの隔離を確認しました。合成イベントを使った結果です。実機の日本語入力と Desktop での動作は未確認です。

### M31.1 ウィンドウ終了時の判定

AppKit のイベントループに接続し、メインスレッドで編集、フォーカス、サイズ変更、ウィンドウを閉じる要求とアプリ終了要求を区別して受け取ります。通常完了と計算中の終了を分け、終了拒否・保留中の編集を維持します。終了許可後は配送を止め、メインスレッドを待機させずに処理停止を確認し、接続解除、編集終了、入力値と編集履歴の消去、部品の切り離しを行います。

- Naxus が所有する実体、購読、予約、ワーカー、イベント接続、ウィンドウを解放し、終了受理後の UI 通知を 0 件にします。実機での操作と合成操作を区別します。
- OS だけが保持する切断済み標準部品は個別に記録します。保持元を調査し、値・接続が空で、同一条件の AppKit 単体に比べて多くなく、反復で増加しないことを確認します。保持元不明や値の残存は許容しません。独自入力への移行時も OS との接続を再検証します。

### M31.20 開発 SDK への統合と完成判定

2026-12-27 に Apple Silicon Mac の開発 SDK で確認した当時の構成です。テキストメモの移行後の構成は [M32.3.5](#m3235-の文書専用経路の撤去) を参照してください。各ディレクトリで `naxus build`、`naxus build --release` を使います。追加のオブジェクト指定やホストの準備は不要です。

| naxus のプロジェクト | 起動 | アプリと SDK の分担 |
|---|---|---|
| `compiler/examples/store-desktop` | `NX_UI_PAINT_STAGE=4 naxus run` | Web 版 store の features を共有します。DesktopApplication から共通 ViewPlan を使い、検索欄と結果を独自描画します。未指定・0 は同じバイナリで標準表示です。 |
| `compiler/examples/text-editor` | `naxus run` | アプリがタイトルと一覧フォルダを渡し、文書コマンドの順序、保存の要否、@naxus/io での読込・書込を管理します。作業ディレクトリの documents 直下の .txt が一覧の対象です。 |

**M31.20 時点の開発 SDK 内部の契約（[移行対象](#文書画面の統一と部品の識別)）**　`@naxus/desktop/document` が文書ウィンドウの C ABI を宣言します。Native リンカーは `nx_desktop_` で始まる C 呼び出しからデスクトップライブラリと I/O の依存を選びます。生成 UI と同じ選択処理で Debug・Release のアーカイブを切り替えます。アプリ名と入口の配置を変えてもビルドでき、デスクトップ呼び出しをなくすと AppKit への依存も消えます。プロジェクトの設定形式と Web 生成経路は共通のままです。

**macOS との境界**　文書ウィンドウはメインスレッドでアプリの delegate とイベントループを一つ所有します。macOS 接続がパネル、ペイン移動、一覧の非同期更新、フォーカス、IME を担当します。本文の編集状態は単一行と共通です。複数行とファイル行の描画は UI に依存しない Graphics の帯を使います。終了時は一覧の通知を切ってワーカーの完了を待ち、描画面と入力先を切り離します。標準のメニュー、ツールバー、ファイルパネル、窓の配置には引き続き AppKit を使います。文書ウィンドウはプレーンテキスト用で、任意の HTML・CSS から文書アプリ全体を生成する機能や公開 API は対象外です。

**検証方法**　naxus-benchmarks の `benchmarks/desktop-sdk/run.py` で通常の実行ファイルを起動し、OS の終了要求と正常終了を確認します。操作と時間を記録する別ビルドだけに観測コードをリンクします。通常版を再生成して観測前のバイナリと照合します。独自版の編集・一覧・保存には SDK 内の実装を使います。M31.19 の標準・独自の比較例も残します。

**HTML と CSS の範囲**　都市検索は h1、p、label、input、button、ul と li、子コンポーネント、補間、条件分岐、キー付き反復を使います。配置用 div は最上位に限り、直下の部品は p、input、button に対応します。CSS のセレクターは div、input、button、h1、p、label または単一の固定クラスです。プロパティは次の 17 種で、要素ごとに利用条件があります。

- パネルは display、flex-direction、height、min-height、padding、gap、overflow-y。縦スクロールとクリップには column と高さが必要です。
- 部品は width、height、min-width、min-height、font-size、font-family、color、background-color。直下の部品には flex、flex-grow、flex-shrink、flex-basis も使えます。
- 寸法、色、フォント、伸縮の値は [M31.4.1 の範囲](#m3141-の-css-と横一列の配置)です。Flex の入れ子・折り返し、Grid、一般の HTML やブラウザ CSS との互換性は対象外です。

**回帰と解放**　Debug・Release の通常版は両アプリとも OS の終了要求で正常終了しました。別ビルドでは合成した挿入・削除、48 件のファイル一覧、読込、ペインの分離・再結合、保存した実ファイルの内容を照合しました。終了時の所有者、独自入力のレイアウトと描画器、一覧の描画器とディレクトリ更新、観測した保持帯への弱参照はすべて nil です。都市検索の段階 3・4 は各 15 回開閉して残存入力欄 0 個でした。別の desktop-events では AppKit 単体・SDK とも切断済みの標準入力欄が毎回 1 個残り、増加しませんでした。

- **状態と描画**　都市検索の編集は標準・独自とも Web と 11 時点、兄弟と Store は 19 時点で一致しました。CSS、配置、フォーカス、複数行の選択と折り返し、ファイル保存の失敗・取消、非同期更新、ペイン移動、Chrome の回帰が通りました。独立した Graphics は 1 倍・2 倍で各 290 フレーム、実窓は送信・完了各 10 回を確認しました。
- **入力経路**　検索の合成操作は標準・独自各 43 手順、2 欄は各 14 手順、Apple 日本語 IME のアプリ内仮想キーは各 39 手順が通りました。メモは別コピーで NSOpenPanel と NSSavePanel の取消、分離・再結合後の仮想キーによる変換取消、「大阪」の確定と改行を確認しました。初回のパネル試験はメインキュー内でモーダル表示して時間切れになり、試験側をタイマー起動に修正しました。アイドル時間や前面条件を満たせない試行があり、単独再試験で両構成が通りました。IMKCFRunLoopWakeUpReliable の通信ログは引き続き出ています。設定は変更していません。
- **確認の限界**　物理キー、候補パネルの目視、実パネルでの選択確定、VoiceOver、異なる倍率の実画面間の移動は未確認です。ワークスペースと構成検査のうち依存、検査対象一覧、並列数の照合は成功しました。全体の test-runtime.py は [COMMON-0002](../../issues/archive/2026/common/0002-runtime-suite.md) で JS 専用 article-app のコンパイル時に中断しました。

**性能**　Apple M4、macOS 27.3.1、Apple Clang 21.0.0 で、観測用 Release を各 1 回予熱し、順番を反転して各 10 回起動しました。親子とも CLOCK_UPTIME_RAW を使い、時刻の基準が異なった初回と並行負荷を検出した試行は除外しました。単位は ms、各列は 10 起動の中央値です。

| アプリ | 起動から初回 flush | 入力呼び出し | 入力開始から flush | 幅変更から flush |
|---|---:|---:|---:|---:|
| 都市検索・標準 | 225.71 | 0.22 | 1.61 | 3.10 |
| 都市検索・独自 | 240.35 | 0.55 | 2.16 | 3.55 |
| テキストメモ・独自 | 265.31 | 1.44 | 2.15 | 2.69 |

起動にはプロセス生成、メモは 48 件の一覧反映を含みます。入力は検索語「京」と 2 行の「京都」「大阪」の挿入・削除各 10 往復、再描画は窓幅を 20 ポイント広げて戻す 5 往復で、各起動の中央値を使いました。入力呼び出しには同期描画を含み、次列は同じ開始点から状態反映と Core Animation の flush までを測ります。物理キーの待ち時間、GPU 単独の実行時間、画面への提示時刻は含みません。標準版に対して都市検索の独自版は入力から flush まで約 0.55 ms 長く、速度面での同等性は確認していません。

**判定**　両例の通常ビルド、ホストなしの起動と終了、操作、Debug・Release の対象回帰、性能測定、終了時の解放を確認し、M31.20 の macOS 開発 SDK の対象範囲は完成としました。独自版の既定化、配布、Windows・Linux の対応は別途判断します。

### M31.19 ファイル一覧付きテキストメモの確認

2026-12-27 に Apple Silicon Mac で、[M31.8 のペイン](#m318-の編集ペインの分離と再結合) に [M31.18 の複数行入力](#m3118-複数行編集の確認) を組み込みました。naxus-benchmarks の `benchmarks/desktop-dock/build.py` は既定で NSTextView、出力先の後に `--custom` を指定すると NXMultilineInput を使います。開発 SDK の内部ヘッダーを使う比較例です。都市検索の `NX_UI_PAINT_STAGE` と公開 API は変わりません。

- **担当範囲**　両方式とも [M31.7 の文書処理](#m317-のテキストメモ) を使います。Naxus が保存と切替の順序、読み書きの結果を扱い、macOS ホストが NSOpenPanel、NSSavePanel と編集欄を接続します。独自版の確定・取り消し・やり直しは編集欄からの通知で保存時の本文と照合します。新しい本文の検証に成功してから履歴を初期化します。Graphics に文書やウィンドウの管理を追加していません。
- **一覧更新と入力**　一覧を取得したワーカーからの返却を待たせ、分離中に保存して別の文書へ切り替えました。次の文書で変換を始めてから返却を許可し、保存後の再取得で追加行と現在のファイル名が表示され、本文・変換範囲・選択・入力先が保たれることを確認しました。
- **ペイン移動**　選択位置から離れて閲覧中に別窓へ移すと、表示条件の変更による再描画で縦位置が 1,200 pt から 513 pt に戻りました。独自版はこの再描画中にカーソルへの自動スクロールを抑えます。左右への再結合、分離窓を閉じての復帰、最小寸法との往復、移動後の取り消しとやり直しを照合しました。接続した 2 画面はともに 2 倍で、倍率変更の通知は合成です。
- **文書保全**　標準・独自の Debug・Release 各 3 回で、パネル応答を指定した保存取消と、試験プロセスのファイルサイズ上限による途中書き込み失敗を検査しました。原本のバイト列、保存先、未保存の本文、選択、履歴、表示位置と入力先を保ち、一時ファイルが残らず、再試行、別名保存、再表示、終了時の保存と切断が通りました。
- **OS 経由と合成操作**　独自版の検査用コピーで NSOpenPanel と NSSavePanel を実際に表示し、パネルの取消操作を呼び出して両構成で取消応答と文書保全を確認しました。保存成功時の選択先は試験側で指定し、実ファイルを読み書きしました。メモの変換操作は合成です。再結合後の仮想打鍵は入力先が編集欄でもアプリと窓が非アクティブで開始できませんでした。複数行単体も日本語入力ソースで開始条件を満たせず、物理キー、候補表示の目視、実パネルでの選択確定、異なる倍率間の移動、性能は未確認です。
- **回帰**　都市検索の段階 0〜4、兄弟と Store、CSS 配置 26 時点、フォーカス、合成の検索各 43 手順と 2 欄各 14 手順、複数行単体、標準メモ、一覧、Graphics とイベント配送の試験が通りました。都市検索の編集比較 11 時点は初回の Release 独自、再試験の Debug 独自で前面待ちが時間切れになりました。Apple 日本語 IME の 39 手順も起動時の操作待ちまたは手順 2 の開始条件で止まりました。desktop-events の切断後に残る欄は従来どおり AppKit 単体と SDK 各 1 件です。構成検査 test-runtime.py は [COMMON-0002](../../issues/archive/2026/common/0002-runtime-suite.md) で中断しました。

### M31.18 複数行編集の確認

2026-12-27 に macOS 開発 SDK の Debug・Release で、日英混在の複数行エディターを確認しました。比較例は naxus-benchmarks の `benchmarks/desktop-multiline` です。標準の NSTextView と独自の NXMultilineInput を同じ試験で扱います。独自版は SDK 内部のヘッダーを文書ホストで直接使います。テンプレートの役割や `NX_UI_PAINT_STAGE` は追加せず、都市検索の既定は標準、段階 4 は単一行入力までです。

- **編集状態**　`naxus_ui_edit.h` の NXEditBuffer が本文、UTF-16 の選択と起点、変換範囲、履歴、スクロール量を保持します。複数行では変換の取消で変換前の本文と選択方向を復元し、履歴と通知を増やしません。確定した変更は 1 回の通知と 1 件の履歴にまとめます。
- **macOS 接続**　`naxus_desktop_input.h` の NXEditorControl が単一行と複数行の IME、編集コマンド、ペーストボードを扱います。`naxus_desktop_multiline.h` は OS のフォントと Core Text で改行、空行、折り返しを処理します。同じ行の字形と位置を描画、ドラッグ、上下移動、候補矩形で使います。折り返し境界の挿入位置は次の行の先頭に属します。本文や幅の変更時に全文を組み直し、表示範囲を描画します。Graphics と Platform Adapter のオブジェクトは前工程と一致しました。
- **合成操作**　標準と独自で改行、行をまたぐ選択、幅変更時の本文と選択、専用ペーストボード、確定、元に戻す・やり直すを照合しました。独自版では変換中の外部更新、取消、空行と末尾 CRLF、縦スクロール後の入力、候補矩形からの位置判定、描画面停止時の代替経路も確認しました。選択色のある画素行は 1 倍で 38、2 倍で 76 でした。15 回の着脱後の残存欄は 0 個で、切断後の通知もありません。
- **OS 経由**　入力設定を変更せず Apple 日本語ローマ字入力で試験アプリ内に仮想キーを送りました。「あ」を取り消し、oosaka を「大阪」に変換し、変換中の幅変更後に候補矩形と挿入位置を照合しました。Return で確定し、次の Return で改行しました。両構成で合格しました。`IMKCFRunLoopWakeUpReliable` のログを観測し、原因は未特定です。
- **回帰**　都市検索の Web 比較 9 時点、兄弟と Store 19 時点、標準・独自各 11 時点、合成の各 43 手順と 2 欄各 14 手順が通りました。都市検索の Apple 日本語 IME 39 手順は Debug 両方式と Release 標準で初回合格しました。Release 独自は初回の手順 18 で変換中の文字列が期待値と一致せず、両方式の再試験 2 回で全手順に合格しました。初回の原因は未特定です。標準メモ、一覧、ペイン分離・再結合も通りました。desktop-events では従来どおり AppKit 単体と SDK の双方で切断済みの欄が毎回 1 個残りました。
- **範囲**　試用版は保存機能を持ちません。ファイル一覧付きメモへの接続は M31.19 です。物理キー、候補パネルの目視、一般のクリップボード、VoiceOver、実画面間の倍率変更、大文書の性能は未確認です。構成検査の test-runtime.py は [COMMON-0002](../../issues/archive/2026/common/0002-runtime-suite.md) で中断しました。

### M31.17 文字計測と単一行編集の確認

macOS 開発 SDK の都市検索で `NX_UI_PAINT_STAGE=4` を指定すると、段階 3 の独自ボタンとともに単一行入力を使います。未指定・0 は標準表示、1〜3 の入力も標準です。アプリの .nx、HTML、生成コードは共通です。試験専用の入力実装を廃止し、通常の開発 SDK の静的ライブラリに組み込みました。既定の切り替えは別途判断します。

- **編集状態**　`compiler/runtime/naxus_ui_edit.h` は Foundation だけを使い、欄ごとに本文、UTF-16 の選択範囲と起点、変換前の状態、変換範囲、横位置と履歴を持ちます。左右移動は結合文字をまとめます。履歴の単位は一つの編集または変換開始から終了までです。標準版の連続入力のまとめ方とは異なります。
- **計測と表示**　`naxus_desktop_line.h` はシステムフォントで組んだ一つの CTLine を描画、カーソル、選択、クリックの逆変換、候補矩形に使います。横位置を画素に合わせ、可視部分だけを Naxus Graphics の 1 帯に描きます。カーソルだけの移動や点滅では描画面を作り直しません。入力の描画面への送信に失敗した場合は同じ行を直接描きます。Graphics 側に要素や入力の知識は加えていません。
- **入力と通知**　`naxus_desktop_input.h` の NXLineInput が NSTextInputClient で macOS の IME と接続し、候補矩形を画面座標に変換します。変換中はアプリの編集操作とボタンのキー作動を抑え、変換後に本文が変わった場合だけ生成済みハンドラーへ通知します。親から異なる値が届くとその欄の履歴を消して全文を選択します。変換中は上書きせず、変換終了後の次の描画更新でモデルと再照合します。解除時は送信先を外してから変換状態、履歴、描画面を破棄します。

2026-12-27 に macOS 開発 SDK の Debug・Release で以下を確認しました。

- **標準版との比較**　`benchmarks/desktop-city` の全 5 段階で Chrome と 9 時点、`desktop-state` の段階 3・4 で兄弟と Store の 19 時点、`desktop-edit` で確定後の 11 時点が一致しました。同値の入力通知の試験では明示的に通知を送ります。Web の変換中の input は別扱いです。追加文字の取消は検索 0 回、選択置換の取消で「京」が空になった場合は 1 回でした。変換中に親が「大阪」を指定し、追加分を取り消して再描画すると「大阪」が反映されました。親からの反映、変換中の解除、古い配送と終了による追加の Action は 0 回です。
- **文字位置**　日英混在文の Tokyo を合成ドラッグで選択し、描画面上の選択色の左右端が 1 倍・2 倍で計測結果から 1 画素以内でした。実窓は 2 倍です。窓幅 360・560 pt で横位置 447.5・247.5 pt のとき、候補矩形の左端から変換開始位置を復元しました。入力描画面を止めた場合も変換と位置の逆変換を確認しました。
- **2 欄と寿命**　`desktop-focus` で各欄を往復しながら Undo・Redo と親からの置換後の履歴を比較しました。独自入力ではメモの選択が検索欄の変換取消後にも残り、メモの変換中に検索欄を外して作り直しても、確定・Undo でメモの本文と選択が戻りました。試験専用 NSApplication でボタンを含む巡回も確認しました。都市検索の段階 3・4 を各 15 回開閉し、各回とも窓・所有者・入力欄の残存は 0 個でした。独自入力の行、編集状態、描画器と保持した帯も解放されました。
- **自動打鍵と未確認事項**　`desktop-edit/automation.py` の合成操作は両方式で検索各 43 手順、2 欄各 14 手順が通りました。Apple 日本語 IME の 39 手順は両方式とも手順 2 で入力ソースの条件を満たしませんでした。診断では両方で ABC を確認し、設定は変更していません。物理キー、候補パネルの目視、VoiceOver、一般のクリップボード、実画面間の倍率変更、性能は未確認です。欄をまたぐドラッグ＆ドロップは標準入力の回帰試験だけを実施しました。複数行は M31.18 で扱います。

### M31.16 イベント配送とフォーカスの確認

macOS の都市検索で `NX_UI_PAINT_STAGE=3` を指定すると、確認とクリアの描画に加え、操作も Naxus が担当します。未指定・0 は標準表示、1・2 もボタンは標準のままです。検索欄には引き続き標準入力を使います。

- **位置と操作状態**　`compiler/runtime/naxus_ui_events.h` が配置とクリップの交差を左上基準で判定します。左端と上端を含み、右端と下端は含みません。押したボタンがドラッグを受け、外へ出ると押下表示が消え、戻ると復帰します。内側で離したときだけ作動します。外側での解放、Escape、フォーカスやキーウィンドウの喪失で取り消します。`naxus_ui_renderer.h` がホバーの枠、押下の背景、フォーカスの青い二重枠を描画命令にします。Graphics は操作状態を参照しません。
- **macOS 接続**　`naxus_desktop_button.h` の NXActionView が座標を変換し、ポインター、キー、支援機能からの作動を同じ生成済みイベントへ渡します。寸法用の NSButton はウィンドウに追加せず、target と action も設定しません。描画器の停止時は独自の接続を外してから標準ボタンを組み込み、巡回順を更新します。終了・切断後の作動は受け付けません。
- **キーと編集**　M31.6 のテンプレート順と OS のキーボードナビゲーション設定を維持し、Tab と Shift＋Tab で有効な移動先を選びます。フォーカス中の Space と Return は押下と同じキーを離したときに 1 回だけ作動します。リピートと重複した解放は無視します。入力中のキーは編集先に残し、未確定文字がある間は編集メニューのショートカットも無効にします。

2026-12-27 に macOS 27.3.1 arm64 の開発 SDK で Debug・Release を確認しました。

- **作動と取消**　`benchmarks/desktop-city/run.py` で全 4 段階を Web の 9 時点と照合しました。実窓への合成操作で、領域外での解放、Escape、窓の非アクティブ化、キー押下中の Tab では作動せず、ドラッグで戻って解放、Space、Return はクリアの Action が各 1 回でした。支援機能のヒット先への合成作動も各 1 回です。標準セルは NO、段階 3 の NXActionView は YES を返しました。戻り値による再送はありません。描画器の停止後と窓の終了後は古い表示部品から作動しませんでした。
- **表示と巡回**　ホバー、押下、フォーカスの枠を実画素で確認し、クリップ境界、幅変更、スクロールを検査しました。CSS の配置は M31.15 の 26 時点と一致しました。`desktop-focus` は通常の設定に加え、試験プロセスの NSApplication がキーボードナビゲーション有効を返す条件でも実行しました。ボタンを経由する順方向・逆方向の移動、2 欄の履歴、選択文字のコピーと取消が通りました。編集後のドロップ試験では取り消しグループが閉じるまで最長 50 回、20 ms 間隔で待ち、閉じたことを確認します。
- **編集と通知**　合成した変換中にボタンへキーを渡しても作動せず、取り消し・やり直し・すべてを選択のショートカットで未確定文字と変換範囲が保たれました。兄弟と Store の 19 時点、標準・独自入力の各 11 時点が Web と一致し、合成操作は各 43 手順と標準 2 欄の 14 手順を通過しました。
- **回帰と解放**　1,000 行のうち可視 8 行、先頭の変更で 2 帯更新・13 帯再利用でした。15 回の開閉で窓、入力欄、要素、独自ボタン、操作状態、計測用ボタンの弱参照は残りませんでした。独立した Graphics の 1 倍・2 倍各 290 枚、配置例、ブラウザ回帰も通過しました。`desktop-events` では AppKit 単体と SDK とも切断済み入力欄が各回 1 個残り、反復による増加はありませんでした。
- **確認範囲**　Apple 日本語 IME の仮想キー試験は両構成とも手順 2 で待機時間を超えました。標準表示と段階 3 の対照試験で、入力欄のコンテキストが有効なときの入力ソースはどちらも ABC でした。システム設定は変更していません。OS 経由の日本語変換、物理操作、VoiceOver の読み上げ、実際の異倍率画面間の移動、性能は未確認です。全体のランタイム照合は [COMMON-0002](../../issues/archive/2026/common/0002-runtime-suite.md) で中断しました。

### M31.15 UI レンダラーの確認

2026-12-27 に macOS の開発 SDK で都市検索を確認しました。通常起動は標準部品のままです。比較用の環境変数 `NX_UI_PAINT_STAGE` は窓の生成時に読みます。1 は背景・見出し・入力のラベル・検索語・件数・該当なしの表示、2 はさらに結果行、3 はさらに確認とクリアのボタンを描きます。未指定・0・その他の値は標準表示です。入力欄はどの段階でも標準のままです。

- **共通処理**　`compiler/runtime/naxus_ui_renderer.h` は確定ツリーを順にたどり、配置矩形とその可視部分、解決したスタイル、文字列、押下状態から塗り・枠・文字の命令を作ります。命令は文字列と値だけを保持します。画面外の行にも要素と標準部品は残るため、要素の生成・計測・配置・走査は総行数に依存します。可視範囲に限定するのは描画命令と画素の生成です。
- **macOS 接続**　`naxus_desktop_paint.h` は高さ 32 pt の帯ごとに交差する命令列を前回と値で比較し、変更した帯のキーを更新します。Naxus Graphics の要求時に文字と図形を BGRA に変換し、`NXGraphicsFrame` を通じて E 方式で表示します。表示面は毎回合成します。スクロール時は文書座標の再投影後に、寸法・倍率変更時は再配置後に更新します。描画器を使えない場合は標準表示に戻します。
- **操作の境界**　描画を移した標準部品では通常描画を抑え、背景などのレイヤーもマスクします。計測、ヒットテスト、キーボード、支援機能、フォーカス、ボタンの作動は引き続き AppKit が担当します。押下表示の変更は再描画だけを要求します。独自の作動経路は加えません。その後、[M31.16](#m3116-イベント配送とフォーカスの確認) で段階 3 の操作を移しました。
- **描画の自動検査**　naxus-benchmarks の `benchmarks/desktop-city/run.py` で Debug・Release とも標準表示と 3 段階を比較しました。初期表示の presentationLayer、IOSurface と帯に分けない全面描画の全画素、各部品内の文字の有無、幅変更と行の反転を検査しました。460 × 460 pt の窓で 1,000 行のうち可視 8 行だけに文字命令を作り、同じ状態では 15 帯すべてを再利用し、先頭行の文字変更では 2 帯を更新して 13 帯を再利用しました。先頭行が 8 pt だけ見える高さまで縮めて戻しても行の実体を維持し、削除時は親と表示部品の接続を解除しました。
- **通知と解放**　Web と初期・4 操作の同期直後と反映後の計 9 時点を照合しました。支援機能のヒットテストが返したセルへの合成作動では標準表示と同じく戻り値は NO で、クリアの Action は 1 回でした。戻り値を根拠に再配送しません。描画器の停止後は別窓で標準部品に戻して操作できました。15 回の開閉で窓、入力欄、要素、描画器、保持テクスチャの弱参照は毎回残りませんでした。
- **回帰**　CSS 8 例と元位置診断 24 件を通過し、M31.14 の 26 時点と寸法が一致しました。縦パネルのスクロール時にはボタン背景の青い画素がクリップを越えないことも確認しました。兄弟と Store の 19 時点、標準・独自入力の各 11 時点を Web と照合しました。合成操作は各 43 手順と標準 2 欄の 14 手順が成功しました。独立描画の 1 倍・2 倍各 290 枚、配置例、窓の終了と再生成、ブラウザ回帰も通過しました。別の desktop-events では従来と同じく SDK と AppKit 単体の双方で切断済み入力欄が毎回 1 個残りました。
- **OS 経由の入力**　Apple 日本語 IME の試験は両構成で手順 2 の待機中に時間切れとなり、仮想キーによる変換は未確認です。標準表示と段階 3 の対照実行で、入力欄のコンテキストが有効なときの入力ソースはどちらも ABC でした。システムの入力ソースは変更していません。
- **検証範囲**　比較対象は同じ描画命令の全面描画で、標準部品との画素一致は求めていません。物理操作、VoiceOver の読み上げ、実際の異倍率画面間の移動、処理時間は未確認です。

### M31.14 CSS の解決とレイアウトの確認

[M31.4.1 の CSS](#m3141-の-css-と横一列の配置) と、CSS 指定のない都市検索に共通の配置計算を使います。対応するセレクターとプロパティは従来どおりです。Web の生成経路に変更はありません。

- **スタイルの解決**　`desktop-styles.nx` は固定のタグとクラスをコンポーネント内で照合します。タグ、クラスの順で、同順位ではソース順に生成した宣言を `naxus_ui_tree.h` が更新候補に適用します。`flex: 1` はその位置で展開します。Flexbox の子は確定した要素ツリーの直下から取得します。従来の配列の区切りを示す `flex-child` は生成しません。開発 SDK のコンパイラとランタイムをそろえ、アプリを再生成します。
- **配置**　`naxus_ui_layout.h` は窓の内容領域の左上を原点とする論理座標で、要素ごとの矩形、クリップ、両者の交差を保持します。横方向では主軸の幅を配分した後、縦方向では各部品の幅を決めた後に、文字の折り返しを含む高さを求めます。縦スクロールバーが幅を取る場合は内側の幅で再計測します。スクロール時は文書内の配置を保ち、表示位置とクリップを更新します。画面外の行はツリーに残ります。
- **macOS 接続**　`naxus_desktop.m` と `naxus_desktop_style.h` がフォントと表示値を反映し、文字、標準部品、スクロール領域を計測します。共通の計算結果を標準部品と表示領域に適用し、AppKit が描画と位置判定を行います。支援機能には可視部分を画面座標に変換して返し、完全に隠れた部品は空矩形を返します。Naxus Graphics に UI や CSS の依存は追加しません。

2026-12-27 に Apple Silicon、macOS 27.3.1 で次の自動試験を実施しました。

- **共通処理と診断**　`benchmarks/desktop-css/run.py` で AppKit・Metal をリンクせず、計測値を与えて優先順位、小数の伸縮、表示幅の再計算、スクロールとクリップを検査しました。CSS の負例 24 件では `check` と `build --release` が元ファイルの同じ行と列を示しました。エディタの未保存変更、失敗時の直前の生成物、Web でのブラウザ用 CSS の受理も確認しました。
- **実窓での合成操作**　最適化なし・ありの各 8 例で、共通の矩形を部品の位置と `visibleRect`、通常のヒットテスト、ウィンドウの `accessibilityHitTest:` が返す対象と `accessibilityFrame` に照合しました。実測倍率は 2 倍です。横一列・伸縮・縦方向の 3 例で、変更前後の入力幅とボタンの左端が延べ 26 時点で一致しました。スクロール量 0、38、54 pt でボタンの表示高は 0、16、32 pt、`clip` では 24 pt でした。
- **幅・言語・行順**　幅 340 pt で日本語から英語に変えると説明文の高さは 22 → 60 pt、確認ボタンの幅は 34 → 141 pt、入力幅は 266 → 159 pt になりました。幅 800 pt で説明文は 22 pt に戻りました。東京と京都の実体を保って反転し、窓を縮めて京都が 10 pt、東京が 0 pt だけ見える状態を検査しました。検索欄、編集中の実体、「京」の選択と 4 件の購読は同じです。CSS のない都市検索でも幅変更、重複キー拒否と並べ替え後の矩形を照合しました。
- **回帰と終了**　Debug・Release で Web と都市検索 9 時点、兄弟と Store 19 時点、標準・独自入力各 11 時点が一致しました。都市検索の 15 回の開閉で残った入力欄は毎回 0 個、別の `desktop-events` では SDK・AppKit 単体とも切断済みの入力欄が毎回 1 個でした。フォーカス、Chrome のキー付きブロック、旅のメモと時刻表、独立した Naxus Graphics の回帰も通過しました。
- **自動打鍵と未確認事項**　両構成で標準・独自入力それぞれの通常 43 手順、標準 2 欄の 14 手順を合成し、Apple 日本語 IME に専用プロセス内で仮想キーを送る各 39 手順も通過しました。IME 試験では従来と同じ IMKCFRunLoopWakeUpReliable の通信ログが出ています。物理入力、候補パネルの目視、VoiceOver の読み上げ、異倍率画面間の移動、性能は未確認です。独自の描画命令への変換とイベント配送は M31.15・M31.16 で扱います。

### M31.13 UI ランタイムと要素ツリーの確認

Desktop 生成器は共通 ViewPlan の親番号をモジュール内の番号に変換し、子の描画関数にホストの番号を渡します。生成した更新処理は、画面ごとのルートの下に子ホスト、選択中の分岐、一覧、反復、キー付き行と通常の要素をテンプレート順に出力します。文字列の補間は要素の値として扱います。既存の直接の子と分岐の制約は残ります。内部の呼び出し規約を変更したため、開発 SDK のコンパイラとランタイムは同じ版を使い、以前の生成物は作り直します。

`compiler/runtime/naxus_ui_tree.h` は Store と同じ Foundation の値を使い、AppKit と Naxus Graphics に依存しません。親は子を保持し、子から親への参照は弱参照です。更新候補の親とキーをすべて検査してから、親実体・種類・所有者の世代が一致する実体を再利用します。行のキーは反復の番号と track 値の組です。削除した部分は子から逆順に切り離します。重複キーのエラーは検査関数から値で返し、候補が保持していた実体を解放した後に通知します。macOS 側は確定したツリーをたどって表示部品を更新し、切断時に編集接続と部品を外します。M31.13 時点の配置と描画は従来の経路です。

2026-12-27 に macOS の開発 SDK で `benchmarks/desktop-city/run.py` を実行し、Debug と Release で Chrome と AppKit の[共通の照合例](#共通の照合例)を比較しました。

- 初期と 4 操作の同期直後・反映後の計 9 時点で一致しました。初回は親 3 件と子 1 件を登録順に受信し、各操作では親の検索語・一覧・件数、子の件数の順に通知しました。同期直後の更新予約は 2 件、反映後は 0 件です。初期とクリア時のフォーカスは照合から除きました。
- Web の DOM、Native の行実体と表示部品は、初期 A・B・C → 京 A・B → 大阪 D → 札幌 なし → クリア E・F・G となりました。Native では同一ターン内の消失と復帰、並べ替え、重複キー拒否と復旧も確認しました。AppKit をリンクしない単体試験で、別の反復内の同一キー、値更新、削除・切断後の弱参照を確認しました。
- 終了後は両方で購読と予約が 0 件で、保持した Store への再送でも通知はありません。Native の終了後に監視対象の要素・画面・窓が残らず、各 15 回の開閉後に残った入力欄は AppKit 単体とともに毎回 0 個でした。

兄弟を持つ都市検索でも、個別の切断・再接続、古いイベント、終了後の再送を含む 19 時点が両構成で一致しました。標準・独自入力の確定後の各 11 時点、CSS、フォーカス、Chrome のキー付きブロックの回帰試験も通りました。都市検索の編集とボタン操作は合成です。物理キーボード、実機 IME、描画性能は今回の判定に含めません。

別の実窓試験では、macOS アダプターの終了要求と取消を検査しました。この試験の反復開閉では、切断済みの入力欄が SDK と AppKit 単体で各回 1 個残りました。都市検索の観測とは区別します。Naxus Graphics の独立例は Debug と Release で各 10 件の送信と完了が一致し、終了後の資源解放も確認しました。

### M31.12 Naxus Graphics の確認

2026-12-27 に Apple M4、macOS 27.3.1 で開発 SDK の Debug・Release を確認しました。独立例は naxus-benchmarks の `benchmarks/desktop-graphics/sdk/run.sh` で起動します。M31.2 の日英混在テキスト、矩形、操作列をそのまま使います。UI ランタイムや共通 UI IR への依存はありません。

- **共通処理**　`compiler/runtime/naxus_graphics.h` は可視行、保持枠数、行番号・幅・描画内容のキーによる再利用判定を C で定義します。描画元は内容や配置によって表示画素が変わるときにキーを変えます。独立例では行番号ごとに図形が固定なので、文字列の表示末尾と編集状態を使います。再利用できない行だけ、不透明な BGRA 画素を描画元に要求します。
- **macOS 接続**　M31.11 の窓に描画用レイヤーを取り付けます。`naxus_graphics_macos.m` は Metal の非公開テクスチャに行を循環配置し、可視範囲を毎回新しい IOSurface にコピーします。コマンドの完了を同期的に待ち、成功時だけ CALayer の寸法・倍率・内容をまとめて反映します。終了受理時に表示を切り離して保持資源を解放します。開発 SDK 内部の接続で、公開 API は未決定です。
- **画面外の自動検査**　各ビルドで 1 倍・2 倍それぞれ 290 枚の全画素が Core Graphics の全面描画と一致しました。文字変更時は 1 行を更新し 14 行を再利用しました。連続縮小 11 回では延べ 94 行を更新し 60 行を再利用しました。範囲外の要求と描画失敗で直前の表示を保ち、失敗後の再試行で全 15 行を描き直しました。
- **実窓と合成操作**　実測 2 倍でプログラムからスクロール位置を変更し、AppKit のサイズ変更通知を 4 回受けました。4 ポイントのスクロールで 1 行を更新し 15 行を再利用しました。幅 720 から 688 ポイントへの縮小で全 15 行を再利用しました。IOSurface の画素に加え、9 時点で Core Animation の presentationLayer の内容・寸法・倍率を照合しました。各ビルドで GPU 送信 10 件がすべて完了し、終了後の保持テクスチャ・描画器・窓の弱参照と試験用の行の残存はゼロでした。
- **回帰と未確認**　M31.2 の画面外比較・追加 96 枚と C・D・E の実窓開閉、M31.11 のアダプター試験、都市検索の Web と標準・独自入力の確定後 11 時点を確認しました。手動操作、物理画面への提示、実際の異倍率画面間の移動、性能は今回の判定に含めません。

### M31.11 macOS アダプターでの確認

開発 SDK の `compiler/runtime/naxus_platform.h` は単一窓のイベント、終了応答、ワーカーと取消フラグを C の型で定義します。呼び出し側は復帰までコンテキストを保持し、入力文字列を保存する場合は同期通知中にコピーします。共通側で終了の拒否・保留・取消・許可、再入と重複要求の抑止、倍率の重複排除を行います。通知の失敗時は配送を止めてワーカーを取り消し、終了処理後に失敗を返します。

`naxus_platform_macos.m` が AppKit の窓、標準入力 2 欄、メニュー、倍率の取得、メインキューとワーカーを担当します。終了保留は次のメインキューで再判定します。終了許可後はワーカーの停止を非同期で確認し、編集履歴と接続を破棄します。都市検索の `ui_run` とイベントループの起動・停止を `naxus_macos_loop.h` で共有します。都市検索の標準入力と比較用の独自入力は従来のままです。公開 API は未決定です。

2026-12-27 に Apple Silicon、macOS 27.3.1 で以下を確認しました。

- **実窓と合成操作**　`benchmarks/desktop-events/run.py` で通常完了、計算中の閉じる操作とアプリ終了、拒否後の編集、保留後の許可・取消、15 回の開閉に合格しました。実窓を 530 × 200 ポイントに変更し、倍率は実測 2 倍から 1 倍を合成して 2 倍に戻しました。受理後の UI 通知は 0 件で、破棄後の完了と倍率通知も抑止しました。所有者、窓、ワーカー、保留要求の残存はありません。SDK の C 入口を直接呼ぶ通常終了と通知失敗時の取消も Debug・Release で確認しました。
- **OS の保持**　空で切断済みの上欄が AppKit 単体と同じく 1 個残り、反復で増えませんでした。別起動で `leaks --traceTree` により SPSafariPlatformSupport の AutoFill 用の強参照を確認しました。旧経路の初回比較ではアプリ終了時に単体 0 個、旧 SDK 1 個の差が出ました。再試験では同数でした。
- **既存経路**　既定の試験は通常の C ABI で起動し、試験用 C 関数で応答します。旧 Naxus ハンドラーの生成後の IR 変更は比較用の `--legacy` に限定しました。都市検索では Web と標準・独自入力の確定後 11 時点が Debug・Release で一致しました。通常の合成操作は各 43 手順、標準 2 欄は 14 手順に合格しました。
- **OS 経由と未確認**　都市検索で Apple 日本語 IME に専用プロセスの仮想キーを送り、両方式で各 39 手順に合格しました。IMKCFRunLoopWakeUpReliable の通信エラーが OS ログに出ましたが、検査結果に差はありませんでした。手動試験は行っていません。物理キー、候補パネルの目視、異倍率の実画面間の移動、独自入力の一般クリップボードは未確認です。

### M31.1.1 M31.1 と M26.5.2 の成果を使う実証

- [AppKit 予備試験](../../ROADMAP.md#m31-デスクトップアプリ開発基盤)は C ABI 経由のホスト検証です。[M26.4.4 時点の Store](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/packages/@naxus/store/naxus.toml) は target.js のみで、[アプリ設定](https://github.com/naxus-lang/naxus/blob/fad427f16dfd997b64061049f86eed6b378648fd/compiler/examples/store/naxus.toml) も JS です。別入口と対象解決、Native の Component 検査、スコープ、Store・EventEmitter・購読解除、ログ、部品生成とイベントの往復を先に確認します。JS 制限の解除だけでは実証できません。
- 親子・状態・テンプレートのファイル一覧と内容の一致を確認します。ホスト側に検索処理を複製せず、生成物・リンク依存・起動経路を調べて JS 実行と WebView 利用がないことを確認します。UI スレッド上で共通例の履歴と値が一致し、終了後に Naxus 所有の部品・購読・予約が残らず、OS による標準部品の保持が M31.1 の条件を満たすことを合格条件とします。
- 未対応属性・ブラウザ API・イベント・CSS の負例を用意し、元位置への診断と生成停止を確認します。合成入力とは別に実機の日本語変換、確定、取消、選択保持、変換中の終了を検証します。実機で確認できない項目は合格扱いにしません。画素一致や描画方式の比較はこの実証の対象外です。

#### macOS 開発 SDK での実装

既存の Native 対象を使い、公式の `@naxus/desktop/desktop-application` を入口で直接読み込み、`this.ui.mount<SearchComponent>()` の後に 0.0 を返します。DesktopApplication は暫定 API です。汎用の C export や新しいターゲットは導入していません。Store の宣言を共有し、Scoped は各対象の公式宣言に解決します。同名の利用者型は対象外です。

- 検査済みのメソッドと [ViewPlan](../../compiler/template-ir.md#開発版の共通-ui-ir) から LLVM を生成します。対象は固定の親子1組、ルートのスコープに属する Store 1つ、入力、ボタン、ラベル、段落、見出し、件数の正負による分岐とキー付きの単一テキスト行です。都市のデータと検索条件は State のコードだけにあります。実行時の式評価、HTML 解析、JS、WebView は使いません。
- 生成した main は非公開関数のポインタを ui_run に渡します。NSApplication.run が配送を所有します。フレームはメインスレッドで処理し、再入は入力文字列をコピーして FIFO に積み、配送前に所有者の世代と部品を照合します。終了要求も同じ順で処理します。都市検索では生成側が終了を許可し、ワーカーは起動しません。拒否・保留とワーカー停止は M31.1 の試験で別に検証します。
- 各マウントがフィールド、確定値、購読、出力、更新予約を所有します。依存関係とハンドラーはコンパイル時に解決します。Store 内の再入は拒否します。Action・Selector の失敗は変更を戻し、購読先の失敗は確定値を維持します。配送境界でエラーを記録します。描画前にキー重複を検査し、同じキーの標準部品を維持します。入力欄は現在値と同じ値の再設定を避け、変換中の文字列を上書きしません。
- [照合試験](https://github.com/naxus-lang/naxus-benchmarks/tree/48049cf376f785cc3f1171f1e67f30ad44a972b2/benchmarks/desktop-city)で共通ファイル、依存、Chrome と AppKit の同期直後と反映後、同値、再入、破棄と再生成を確認します。初期とクリア時のフォーカスは環境別に記録します。物理キーボードによる日本語 IME は別判定です。

#### M31.1.1 の検証結果

2026-12-26 に Apple Silicon Mac の開発 SDK で[都市検索](https://github.com/naxus-lang/naxus/tree/41f96f0ef9a3cb84357543816ee6a9a0cd8cf053/compiler/examples/store)の実証を合格としました。公開 API、配布 SDK への採用、描画方式の決定は別に扱います。

- Debug・Release とも、親子と状態の .nx 6件と .html 2件を共有しました。初期 → 京 → 大阪 → 札幌 → クリアの件数は 3 → 2 → 1 → 0 → 3 です。Web と Native の値、通知順、行の同一性、子の破棄・再生成と終了時の購読数 4 → 3 → 4 → 0 が一致し、破棄後の再送による通知と予約は 0 件でした。生成物と依存関係を検査し、Native では JS と WebView を使用していません。未対応操作などの負例8件で元位置の診断と生成停止を確認しました。
- 各構成で別窓を15回開閉し、終了後の所有者、窓、予約、購読はすべて 0 でした。AutoFill からの参照を確認した消去・切断済みの入力欄は AppKit 単体と同じく毎回1個で、増加しませんでした。
- macOS 27.3.1 の Apple 標準日本語ローマ字入力で、物理キーボードから「京」を直接確定し、2件の表示を確認しました。未確定文字の取消、選択範囲の「大阪」への置換、変換中の ⌘W と ⌘Q も通過しました。3回とも正常終了し、各回の初回入力付近に IMKCFRunLoopWakeUpReliable のエラーログが1件ありました。原因は未特定です。
- 変更前後の Web 配信物は操作試験の board と A04 で HTML・JavaScript がバイト単位で一致しました。Chrome・Firefox・Safari の交互測定で各13操作のうち計22件が NO_SIGNAL、5件が RESOLUTION、12件が RECHECK、0件が REVIEW でした。Safari の一括測定で REVIEW となった1,000行の中央更新は交互測定では再現しませんでした。今回の変更に起因する配信物の差がないことを実証の判断に用いました。処理時間の同等性は未判定です。

### M31.2 の描画方式

2026-12-26 に [M31.2 の独立した 2D 描画試験](https://github.com/naxus-lang/naxus-benchmarks/tree/c179a1dae1da553db6f5a57401e16be74072b959/benchmarks/desktop-graphics)を合格とし、macOS の独自 2D 描画の基本方式に **E 方式**を採用しました。描画結果を GPU 上に領域単位で保持し、変更された領域を描き直してから可視範囲を合成します。macOS 側では Metal で IOSurface に描画し、CALayer に寸法と内容をまとめて反映します。比較用の D 方式と同じ表示経路を使い、領域の再利用を標準にします。D と E の自動切り替えは行いません。

HTML・CSS、共通 UI IR、UI ランタイムに依存しない独立例で、同じ日英混在テキストと図形を Core Graphics と Metal で比較しました。試作では行を保持単位とし、縮小時に表示末尾が変わらない行を再利用しました。D と比べて行画像の書き込み量と縮小時の提出時間の p95 が減りました。新しい行の生成や表示末尾が変わる区間では D の方が速い場合があります。変更の多い場面での追加処理を許容し、描画結果を再利用できる構成を優先しました。

画面外の 1 倍・2 倍の画素比較と通常ビルドの解放試験を通過しました。物理画面への提示、倍率の異なる画面間の移動、部品の再配置を伴うリサイズは未判定です。画面観測用ビルドで窓の弱参照が残る事象は通常ビルドと分けて扱います。都市検索は引き続き AppKit 標準部品を使います。

### M31.3 の標準入力の比較基準

2026-12-26 に [M31.3 の標準入力の検証](https://github.com/naxus-lang/naxus-benchmarks/tree/c8e308bd681b0f8e2c39ef40ddeb735195d92989/benchmarks/desktop-text)を合格としました。開発 SDK でビルドした独立例で、macOS 27.3.1、2 倍表示、システムフォント 16 pt の NSTextView を使い、Phase 2・4 向けの比較基準を記録しました。

- **自動検査**　「東京 Tokyo から大阪 Osaka へ移動します。」の折り返し位置は本文幅 160 pt で 14、256 pt で 24 でした。位置は UTF-16 単位です。境界の前行末と次行頭、挿入位置から文字位置への逆変換、同じ選択範囲の 2 行・1 行での表示と置換、スクロール前後の入力矩形、合成した変換と取消を照合しました。
- **実機**　物理キーボードと Apple 標準日本語ローマ字入力で、スクロール後の折り返し行の文中と文末を試しました。「京都」の確定、「あ」の Esc 取消、選択した「京都」の「大阪」への置換で、取消中は確定済みの本文が保たれ、確定値の反映は各回 2 件でした。利用者が両方の変換で候補一覧の位置と重複のない表示を確認しました。
- **座標と範囲**　変換語 2 文字の要求に対し、文中の応答範囲は変換語、文末では最終行全体でした。返却矩形の左端から求めた文字位置はどちらも変換開始位置と一致しました。候補窓の目視と入力欄が返した矩形を分けて記録します。

実機の各回で初回入力付近に IMKCFRunLoopWakeUpReliable のエラーが 1 件ありました。原因は未特定です。ほかの入力方式や表示倍率、独自編集との同等性は未判定です。都市検索は引き続き標準入力を使います。

### Phase 4 の都市検索での独自入力比較

2026-12-26 に macOS 27.3.1 の開発 SDK で、M31.5 の検索欄だけを独自編集にした比較例（benchmarks/desktop-edit）を検査しました。通常のビルドは引き続き標準入力です。比較用に生成した Native コードに変更を加えず、macOS アダプターの入力生成だけをコンパイル時に切り替えます。親からの反映と解除は各入力実体が処理し、検索と通知には既存のハンドラー、Action、Selector と購読を使います。

- **編集と描画**　独自版は NSControl に NSTextInputClient を実装します。単一行の本文、選択の起点とカーソル、変換範囲、履歴と横位置を管理します。Core Text の同じ行から描画と逆変換、選択、候補矩形を求めます。E 方式で可視部分を横に分けて Metal に保持し、IOSurface に合成します。カーソル点滅は別のレイヤーで行います。
- **通知**　Debug と Release で Chrome、標準版、独自版の確定後の 11 時点を比較し、本文、検索語、表示件数、Action 数が一致しました。両 Native 版は変換中の追加検索が 0 回です。「京」への追加入力を取り消すと 2 件を維持し、選択置換で「おおさか」を取り消して空欄になると 1 回通知して 3 件、「大阪」の確定で 1 件です。親からの反映による再送、解除後と変換中の終了による追加検索はありませんでした。
- **差異**　Chrome では確定後に相当する input 列とは別に、isComposing が真の input を「おお」「おおさか」の順に合成すると 2 回検索しました。独自版では親から別の値を受け取るとその文字列を選択し、履歴を消します。履歴は入力操作または一連の変換ごとに記録し、標準版の履歴のまとめ方には依存しません。
- **位置と操作**　独自版は 2 倍表示で「東京 Tokyo から大阪 Osaka へ移動します。」の Tokyo を選択し、描画面上の選択色の左右端と計測値を 1 画素以内で照合しました。窓幅 360・560 pt で横スクロール後の候補矩形の左端から変換開始位置を復元しました。編集メニューの 6 操作には合成キーと専用ペーストボードを使いました。

#### Desktop の共通ツールによる自動打鍵

2026-12-26 に naxus-benchmarks の tools/desktop-test で、生成したアプリに試験専用ホストをリンクし、JSON Lines のシナリオを実行しました。アプリの標準ビルドと公開 SDK の命令は変更しません。初版は macOS の単一窓で、現在の部品を毎回検索し、操作できる状態になるまで待ってから一度だけ操作します。Debug・Release の両方で次を確認しました。

- **通常モード**　標準版と独自版で同じ 43 手順を実行し、各検査時点の Action 数が一致しました。M31.6 の標準 2 欄でも同じツールで 14 手順を実行し、フォーカスの往復と本文の独立性を確認しました。
- **Apple 日本語 IME**　両版で同じ 39 手順を実行しました。親から「京」を反映し、専用プロセスのイベントキューへ仮想キーを送ります。追加した「あ」の Esc 取消で「京」と 2 件を維持しました。Shift＋左で「京」を選び oosaka を打つと「おおさか」が未確定になり、Esc で空欄・3 件に戻りました。再度の置換で Space を押すと「大阪」が未確定になり、入力矩形の左端が欄内にありました。Enter で 1 件になり、次の変換中の終了で Action が増えませんでした。各回 IMKCFRunLoopWakeUpReliable のメッセージが 1 件あり、原因は未特定です。

OS の IME を通す自動打鍵と、編集メソッドを呼ぶ合成試験を区別します。物理キーボード、OS の候補パネルの目視、一般のクリップボードは独自版で未確認です。独自編集の複数行や複数欄への展開、標準入力の置き換え、性能の判定は含みません。

### M31.4 の配置と可視行の再利用

2026-12-26 に macOS 27.3.1 の開発 SDK で[旅のメモと時刻表](https://github.com/naxus-lang/naxus-benchmarks/tree/d7743f2cd45c394ac3e8134163b1f49fe936fdfa/benchmarks/desktop-layout)を合格としました。都市検索と M31.3 の標準入力例を残し、独立した窓に駅のツリー、出発・到着のタブ、分割ペイン、標準の NSTextView と一覧を配置しました。Naxus が寸法の制約と初期データを渡し、AppKit 側で計測と配置を行います。共通 ViewPlan と Web の生成経路は変更していません。

- **配置と操作**　自動検査で内容幅を 800 → 492 → 1120 → 800 pt と変え、日英それぞれで仕切りを左右に動かして戻しました。説明文の折り返し、部品の重なりと操作位置、本文・選択・フォーカスの保持を確認しました。最小幅では仕切りを操作しても元の希望幅を失わないようにしました。実機でツリーの開閉、駅とタブの選択、幅と表示言語の変更、スクロール後の行選択を記録し、利用者が操作上の問題がないことを確認しました。
- **描画量**　E 方式で行高 28 pt の可視行を Metal テクスチャに保持します。表示高 354 pt の試験位置では 1 万件と 100 万件のどちらも 13 行を合成しました。上下に 1 行動かすと 12 行を再利用して 1 行を生成し、重なりのない位置へ移ると 13 行を生成しました。速度や異なる倍率の画面間での挙動は未判定です。
- **終了**　実機試験では窓を閉じたとの報告後もプロセスがイベント待ちに残りました。原因は未特定です。終了通知後にメインキューでイベントループを停止するようにし、自動検査でもループ内から終了を要求しました。6 回の開閉で通知、ループからの復帰、配置を所有するビューと描画面の解放を確認しました。変更後の物理操作は未確認です。

M31.4.1 の候補は、寸法と最小寸法、内側の余白と間隔、文字色・背景色、システム書体と文字サイズ、行・列方向の Flexbox と伸縮、スクロール時のクリップです。標準部品の計測と入力実体を保ち、同じ矩形を表示と操作判定に使います。例の数値は macOS の論理 pt です。CSS の実装範囲と単位の扱いは [Phase 3](#phase-3-css-とレイアウトを-naxus-側へ移す) で段階的に検証します。

### M31.4.1 の CSS と横一列の配置

macOS 開発版で都市検索の子コンポーネントを差し替えた独立例を使います。1 CSS px を論理 1 pt とし、表示倍率は AppKit に委ねます。外部ライブラリは追加しません。Desktop の styleUrl はコンポーネントのディレクトリ配下の相対 .css に限定します。Web には Desktop の検査や配置を適用しません。

- Naxus で CSS を解析し、コンポーネントごとにタグと固定 class を照合します。単一の div、input、button、label、h1、p または単一の .クラス名を使えます。クラスがタグに優先し、同順位は後の宣言が優先します。初回は ASCII 識別子の一部に限定し、複合セレクター、疑似クラス、コメント、継承を含む一般の CSS 解釈は対象外です。
- 最上位の div は display: flex が必須です。flex-direction は row（既定）と column、padding と gap は各 1 値です。div の height と min-height は内側の余白を含まない内容高です。直下の input と button に flex: 1 を指定すると flex-grow と flex-shrink は 1、flex-basis は 0 になります。部品の幅・高さは width、height、min-width、min-height を使います。寸法は 4096px までの非負整数と単位なしの 0 に限定し、width、height、font-size は正の値に限ります。
- 標準部品の color と background-color は 6 桁の 16 進色、white、black に対応します。font-family は system-ui、font-size は px 指定です。AppKit 側で部品を計測し、算出したフレームを表示と操作判定で共有します。幅変更時は入力欄と購読を作り直しません。独自描画の E 方式と旅のメモの可視行保持は変更しません。
- 読み込み元の欠落・範囲外は .nx の styleUrl、未対応のセレクター、プロパティ、値は .css の各開始位置で拒否します。HTML と別の診断用ソースとして保持し、コンポーネントや UI の役割は増やしません。既存の element を div に限定して使います。

2026-12-26 に横一列の都市検索を利用者が実機で確認し、初回範囲を合格としました。閉じた後の終了コードは 0 でした。標準エラーには IMKCFRunLoopWakeUpReliable の mach port メッセージが 1 件あり、原因は未特定です。

2 倍表示の自動試験で幅 600 → 340 → 800 → 600 に対して入力幅 460 → 200 → 660 → 460、確認ボタンの左端 484 → 224 → 684 → 484 を確認しました。選択、購読、操作位置、クリアと終了も検査しました。異なる倍率間の移動、言語切替に伴う再計測、スクロールの CSS 対応はこの結果に含めません。

#### 縦方向と伸縮の追加検証

直下の部品に flex-basis を px で指定できます。省略時は主軸の指定寸法、次に標準部品の計測値を使います。flex-grow（既定 0）と flex-shrink（既定 1）は 0 以上 16777215 以下の整数に限ります。余りを伸長比で分配し、不足時は縮小係数と基準寸法の積で配分します。最小寸法に達した部品を固定して残りを再配分します。最小寸法の合計を下回る場合は領域を超えます。折り返し、入れ子、最大寸法は今回の範囲外です。

- 自動検査で基準幅 300 と 200、伸長比 2 対 1、縮小係数 1 と 2 の入力とボタンを配置しました。窓幅 600、470、340、780、600 に対し、入力幅は 340、270、200、460、340 でした。幅 340 ではボタンの下限 100 を維持しました。
- 縦方向は内容高 96 で入力高 56、間隔 8、ボタン高 32 でした。窓幅を変更しても左右それぞれ 16 の余白を保ちました。初回例を含めた 3 例で最適化なし・ありの両方の選択、購読、クリック判定、クリアと終了を確認しました。

#### 選択置換の取消と検索状態

縦方向の実機試験で「京」を選択し「おおさか」を入力して Esc で取り消すと、空欄のまま「京」の検索結果 2 件が残りました。修正前の合成試験でも未確定文字列を空にする setMarkedText で再現し、空文字を渡す insertText では 3 件に戻りました。実機の IME が送った呼び出し列は未採取です。

M31.4.1 の単一入力欄では窓ごとの NSTextView をフィールドエディタに使いました。[M31.6](#m316-のフォーカス順) で入力欄ごとに分けました。AppKit に編集と選択を委ね、変換開始直前の本文を保存します。変換に伴う入れ子の呼び出しが終わり、未確定範囲がなくなったときに、本文が変わっていれば現在編集中の入力実体から 1 回だけ通知します。入力欄を外す際は保存した本文を破棄し、窓の終了時は通知を切断します。AppKit が編集終了時にも同じフィールドエディタを取得できるように、編集を終えてから delegate を解除します。CSS の指定に依存しません。

合成試験では「京」への追加入力の取消は 2 件、選択置換の取消で空欄になると 3 件、「大阪」への確定で 1 件です。未確定中の検索とフォーカス移動時の二重通知はありません。変換中の終了でも追加の検索がなく、入力欄とエディタが空になることを検査します。

2026-12-26 に利用者が修正版の縦方向の都市検索で同じ操作を再試行し、Esc で取り消した後に空欄と検索結果が食い違う不具合の解消を確認しました。CSS なしの反復開閉試験では、切断済みの入力欄の保持数が AppKit 単体を上回る回があり、編集ショートカット追加後の再試験では Debug と Release の各 15 回で上回りませんでした。保持数のばらつきの原因は未特定です。

#### macOS 標準入力の編集ショートカット

M31.6 に先行して、都市検索の編集メニューに全選択（⌘A）、コピー（⌘C）、切り取り（⌘X）、貼り付け（⌘V）、元に戻す（⌘Z）、やり直す（⌘Shift＋Z）を登録します。AppKit がフォーカスのある入力欄に配送し、編集履歴には標準の Undo Manager を使います。未確定文字がある間は 6 操作を無効にします。Ctrl キーの動作は変更しません。

自動試験は全選択と履歴操作に合成キーイベントを使います。コピー、切り取り、貼り付けはメニューの割り当てと配送先を確認し、専用ペーストボードで選択文字の受け渡しを調べます。検索結果と通知数、変換中の無効化、クリア後の履歴も検査します。2026-12-26 に利用者が実機で一般のクリップボードを使う操作を含めて 6 操作すべてを確認し、合格としました。試験窓のプロセスは終了コード 0 で終了しました。

#### 高さを指定した縦パネルの表示範囲

M31.4.1 で、最上位の div に display: flex、flex-direction: column、height を指定した場合に overflow-y を使えるようにします。タグと固定クラスの優先順位を解決してから条件を確認します。行方向、height の欠落、対象外の部品は CSS のプロパティ位置で、未対応の値は値の先頭で診断します。

- **auto と scroll**　input、p、button の主軸寸法を伸縮後に合計し、間隔を加えます。auto はこの合計が内容高を超えた場合、scroll は常に縦スクローラーを有効にします。バーの表示は OS の設定に従います。NSScrollView の内側に一つのビューを置き、その座標で各部品を配置します。
- **clip**　子を内容領域で切り抜きます。スクロール機構は持ちません。左右の余白はどちらの方式でも表示範囲の外に置きます。
- **再配置**　同じ表示範囲と部品を再利用し、再描画や幅変更時にスクロール位置、選択、変換中の編集実体、購読を維持します。窓を閉じたら接続を切ります。小さな標準部品のパネルに限り、長い一覧の仮想化や E 方式の行保持には変更を加えません。

高さ 112 の表示範囲で内容高 166 のパネルを使います。スクロール量が 0、38、54 のとき、高さ 32 の確認ボタンの表示高は 0、16、32 です。表示領域と部品の矩形の交差を求め、クリック判定と照合します。clip の例では高さ 32 のうち 24 だけを表示します。

変換を取り消した直後に同じイベント内で文字を削除すると、AppKit が両方を一つの履歴にまとめる場合があります。元に戻す操作とやり直す操作では、各操作を始める前の文字列と終了後の文字列を比較し、変更があった場合だけ最終値を 1 回通知します。

2026-12-26 に利用者が実機で縦スクロールと日本語入力を確認し、両方を合格としました。窓を閉じた後の終了コードは 0 でした。初回と同じ IMKCFRunLoopWakeUpReliable のメッセージが 1 件ありました。clip の境界とクリック範囲は自動試験で確認しました。

### M31.5 の兄弟コンポーネントと Store

初回は、親の直下に異なる型の子を各 1 個置き、親のスコープにある一つの Store を共有します。Desktop は各型のフィールドを画面内に 1 組保持します。同じ型の複数配置にはインスタンスごとの領域が必要なため、後のタグの位置で診断して生成を止めます。子の入れ子、条件による子の切り替え、複数 Store は今回の対象外です。共通 ViewPlan と Web 生成経路は変更しません。 この初回の制限のうち、同じ型の複数配置、入れ子、条件による切り替えは [M32.3.1](#m3231-の-desktop-の実体) で対応しました。

- **初期化**　親を初期化した後、テンプレートの順で子のフィールドと出力接続を用意します。子ごとに入力の変更をまとめて onChanges を呼び、続けて onInit を呼びます。別の子に同名の入出力があっても個別に解決します。
- **更新**　子の出力を受けた親の処理が終わると親にも更新を予約します。同じ語を再入力して Selector の値が変わらない場合も、親と入力欄に各 1 件の予約が残ります。このとき購読通知や onChanges は増えません。
- **解除**　指定した子の購読、出力接続、予約、部品を外し、onDestroy 後にフィールドを解放します。再接続前の部品からのイベントは世代と部品実体を照合して破棄します。画面を閉じると子を逆順に破棄し、最後に親を破棄します。個別の切断と再接続は内部の試験経路で検証します。

2026-12-26 に macOS の開発 SDK で benchmarks/desktop-state の自動試験を実施しました。都市検索の子を入力欄と件数表示に分け、宣言の import とテンプレートの順を逆にしました。共通の .nx と .html 計 10 ファイルと CSS 2 ファイルを照合し、Debug と Release の両方で Chrome と AppKit の各 19 時点の記録が一致しました。

- 東京から京都に変えると、件数は 1 のままです。検索語を受け取る子だけで onChanges が呼ばれ、件数表示の子は Store から新しい検索語を受け取ります。
- 購読数と出力接続数は両方の子があるときは 5 と 2、片方を外すと 4 と 1、再接続すると 5 と 2 です。残った子の操作が有効で、同じ解除や再接続を繰り返しても重複しません。予約中に窓を閉じた後は購読、接続、予約がすべて 0 で、保持した Store に再送しても通知はありません。
- CSS なしの都市検索と AppKit 単体の対照は、自動操作中の入力混入を避けるため前面化の要求を省きました。この条件で Debug と Release の各 15 回の切断後に残った入力欄は両方とも毎回 0 でした。従来の前面化時の保持数のばらつきは引き続き原因未特定です。

2026-12-26 に利用者が二つの子を使った都市検索を実機で確認し、初回範囲を合格としました。入力欄にフォーカスがある状態で、空欄から「京で検索」を押すと「京」が選択される挙動は、AppKit 単体でも再現しました。利用者の意向により標準の選択動作を維持します。常に全選択する指定は追加していません。窓を閉じた後の終了コードは 0 で、IMKCFRunLoopWakeUpReliable のメッセージが 1 件ありました。

### M31.6 のフォーカス順

macOS 開発版では、テンプレート上の入力欄とボタンを出現順に結びます。Tab と Shift＋Tab は AppKit の有効な巡回先に従います。ボタンの対象可否は OS のキーボードナビゲーション設定に委ねます。入力欄に値が反映されたときの選択方法は M31.5 と同じです。ラベルと検索結果の行を巡回対象に加えません。

2026-12-26 に benchmarks/desktop-focus で都市検索にメモ欄を追加し、試験窓にだけキーを送りました。最適化なし・ありの両方で、順方向と逆方向の巡回、変換中の幅変更と編集メニューの無効化、メモ欄内のマウスによる「京都」の選択と幅変更後の維持、検索欄の切断と再接続時のメモ欄のフォーカス保持、終了時の切断を確認しました。試験時はボタンを飛ばして入力欄間を移動する設定でした。ボタンを含める設定での実機操作は未確認です。

#### 編集履歴と別の入力欄へのドロップ

検索欄に「京」、メモに「大阪」を入力して検索欄に戻り、元に戻す操作を行うと、共用エディタでは 1 文字の本文に 2 文字分の取り消しが適用されて範囲外になりました。別々のイベントで操作した場合も自動試験で再現しました。

- **履歴の所有者**　入力欄ごとに初回の編集時に NSTextView と専用の NSUndoManager を用意します。編集中だけエディタが履歴を公開し、フォーカスを戻すときの AppKit の本文再読み込みから履歴を保護します。モデルから異なる値を反映するときは該当欄の履歴を破棄します。選択肢のボタンで検索語を変えてもメモの履歴は維持します。欄の切断時に本文、履歴、通知先、ドラッグの登録を解放します。
- **欄をまたぐコピー**　同じ窓で現在編集中の入力欄の選択文字を、別の編集可能な欄の可視範囲にコピーします。ドラッグ中は枠を表示し、フォーカスと本文を維持します。ドロップ時に選択内容を再確認し、AppKit が返す文字の挿入位置で通常の入力を行います。移動のみの要求、未確定文字、切断済みの欄、異なる窓からの要求はこの経路では扱いません。取消時は枠を消します。

2026-12-26 に最適化なし・ありで欄ごとの Undo と Redo、検索語の置換による履歴の破棄、メモから検索欄へのコピーと逆方向の文中挿入、取消時の本文と検索状態の維持、変換中の拒否を確認しました。コピーの自動試験は専用ペーストボードと合成したドロップ先通知を使います。物理操作によるドラッグの開始、確定、Esc 取消は別に確認します。

2026-12-26 に利用者が「都市検索とメモ」の実機試験で、欄をまたぐドラッグ＆ドロップと取消に問題がないことを確認しました。窓を閉じた後の終了コードは 0 でした。起動時に IMKCFRunLoopWakeUpReliable のメッセージが 1 件ありました。

### M31.7 のテキストメモ

macOS 開発版の benchmarks/desktop-files は 1 窓で UTF-8 の .txt 文書を 1 件扱います。Naxus 側で開く・保存・別名で保存・終了の順序と入出力結果を管理します。AppKit 側では標準パネル、複数行の NSTextView、編集履歴、クリップボードを担当します。ファイル操作は描画経路から分離します。共通テンプレートと既存の都市検索には変更を加えません。

- **文書の切替**　変換中はファイル操作を保留せず、その要求を取り消します。未保存の変更があれば保存・キャンセル・破棄を選べます。保存に失敗した場合は開く・終了に進みません。破棄を選んで別の文書を開く場合も、次の本文の検証に成功するまで編集中の文書と履歴を残します。取り消し・やり直しの完了後にも本文を保存時の内容と照合します。
- **ファイルとの境界**　読み込みには @naxus/io の UTF-8 読み取りを使い、閉じる前にエラーを保存します。Naxus から Unicode スカラーを順に渡し、AppKit 側で新しい本文を組み立てます。保存時は CStr から文字列を複製するため、途中に NUL を含む文書は拒否します。既存の UTF-8 BOM は保持します。
- **保存の失敗**　元のファイルの識別情報、サイズ、更新時刻の変化を検出したときは別名での保存を案内します。Files.replaceText と同じ処理で、同じディレクトリの一時ファイルへ書き込み、閉じてから置換します。検査後の同時更新、ファイル属性の継承、電源断への耐久性は保証しません。

2026-12-26 に Debug と Release の非表示の試験窓で、合成した変換中の操作、専用ペーストボードでのコピーと貼り付け、編集履歴、パネルの応答を指定した取消、読み込み失敗、保存と再表示、外部更新の検出、終了時の保存と破棄を確認しました。書き込みの途中で試験プロセスのファイルサイズ上限に達した場合にも、原本と未保存の本文、選択範囲、元の保存先を保ち、一時ファイルが残らず、別名で保存し直せました。

同日に利用者が通常の Release 版「テキストメモ」を実機で操作し、問題がないことを確認しました。終了コードは 0 でした。実行中に IMKCFRunLoopWakeUpReliable の mach port に関するメッセージが 1 件ありました。書き込み失敗時の保全は自動試験の結果です。

#### ファイル一覧のバックグラウンド更新

[Phase 4](#phase-4-文字編集とイベント配送を-naxus-側へ移す) の文書編集例を benchmarks/desktop-folder に広げました。M31.7 の Naxus のコマンド処理と標準エディタを使い、左側に M31.4 の E 方式で可視行を描く一覧を置きます。通常の「開く」と行のクリックで、同じ未保存確認と読み込み処理を通ります。

- **取得と反映**　試験フォルダ直下の通常の .txt ファイルを対象に、2 秒ごとの更新と明示的な更新、保存後の再取得を行います。専用の直列キューで開発 SDK の nx_io_list を呼び、ファイル名をコピーして同じキューで取得用のハンドルを解放します。読み取り中の追加要求を 1 回にまとめ、その場合は古い結果を渡しません。終了時はタイマーと通知先を解除してから読み取りの完了を待ちます。
- **編集と選択**　メインスレッドで一覧の変更を反映し、編集中の本文や IME の状態には触れません。編集中の行とスクロール途中の先頭行は名前で照合します。押下と解放で別のファイル名になった場合は開きません。一覧を取得できないときは前回の表示を保ちます。取得に成功して 0 件だったときは行を消します。

2026-12-26 に非表示の試験窓で Debug・Release を各 3 回実行しました。実際の定期更新と合成した変換を重ね、未確定範囲、選択、フォーカス、本文と一覧のスクロール位置を確認しました。更新要求の集約、行の入れ替わり、保存して切替、取消、ファイルの消失、一覧取得の失敗と復帰、別名保存、読み取り中の終了と終了後の通知遮断、描画面の解放も確認しました。

同日の実機試験中に行の合成高さの検査が失敗し、終了コード 2 で窓が閉じました。表示範囲の下端が最終行を 1/4 ピクセル越える条件で同じ失敗を再現しました。初回の自動検査は端のはみ出しを含んでいませんでした。

一覧付きの例では、描画面の確保・行の選択・転送に使う縦の画素範囲を最初に実在する行の範囲に収めます。重なりがなくなったときは古い表示を消します。合成高さの検査は維持します。修正後、1 倍と 2 倍で上下の端数、表示範囲外からの復帰、空の一覧を検証しました。末尾行の削除と復帰を伴うスクロールの往復を加え、Debug・Release ともに 3 回ずつ成功しました。

2026-12-26 に利用者が修正版を実機で再確認し、一覧を先頭から末尾までスクロールしても問題がないことを確認しました。窓を閉じた後の終了コードは 0 でした。

### M31.8 の編集ペインの分離と再結合

macOS 開発版の benchmarks/desktop-dock は、ファイル一覧付きテキストメモの同じ編集ペインを、ボタンで別窓と一覧の左右に移します。文書は 1 件です。入力中の変換があるときは移動を抑止します。分離した編集窓を閉じると分離前の側に戻ります。一覧の窓を閉じる場合とアプリを終了する場合は M31.7 の未保存確認を通します。複数文書の同時編集とドラッグによるドッキングは扱いません。

- **状態の維持**　標準の NSTextView とスクロール領域を一緒に移動します。移動先の窓で入力フォーカス、選択とスクロール位置を復元します。編集履歴は窓をまたいで同じ文書が所有し、別の文書を開いたときに消します。分離中もファイル一覧の更新を継続します。
- **窓のサイズ変更**　最小寸法に縮めて戻すと、本文の表示位置が変化しました。AppKit が位置を調整する前に記録し、サイズ変更の通知で復元します。サイズ変更後の取り消しで TextKit が警告を出したため、配置変更後の最初の取り消し・やり直しの直前に文書の文字配置を確定します。

2026-12-26 に Debug と Release で非表示窓の検査を各 3 回実行しました。分離と左右への再結合、分離窓を閉じての復帰、最小寸法と復元、未保存の内容・選択・入力先・履歴、合成した変換中の操作抑止、文書の切替、終了時の取消・保存と切断を確認しました。サイズ変更後の取り消しで同じ警告が出ないことも確認しました。2 台の画面に分離窓の座標を移し、AppKit が返す画面と倍率を照合しました。どちらも 2 倍で、倍率変更の通知は合成です。

同日に利用者が実機で編集ペインの分離・再結合と画面間の移動に問題がないことを確認しました。窓を閉じた後の終了コードは 0 でした。移動した両画面の表示倍率は 2 倍で、異なる倍率の画面間の移動は未確認です。

### M31.9 の macOS ローカル導入試験

初回は Apple Silicon Mac 上で M31.8 のメモを使います。benchmarks/desktop-package でアプリ本体とアイコン、48 件の新しい見本文書を .app にまとめ、ローカルのアドホック署名を付けて ZIP にします。第 1 版と第 2 版は一覧の見出しとバンドルの版を区別します。各版の最低 OS は実行ファイルから読み取り、同梱物と動的リンク先を記録します。

- **文書の保全**　初回だけ .app の隣に Naxus Memo Documents を作ります。見本を一時フォルダに複製し、同名の保存先が存在しないときだけ公開します。既存の文書フォルダに見本を追記せず、シンボリックリンクの場合は起動を止めます。アプリ本体の入れ替えと削除は専用の試験フォルダで検査スクリプトが行います。
- **導入と復帰**　2026-12-26 に macOS 27.3.1 で ZIP を展開し、署名、同梱ファイルと起動を照合しました。第 1 版から第 2 版への更新、旧版復帰、再更新、削除を通して文書の編集・追加・削除の状態が維持されました。更新時に要求した版が異なる場合は旧版を戻して起動できました。同梱した見本を書き換えた複製で署名検証が失敗することも確認しました。
- **開発環境への依存**　両版とも arm64、最低 OS は macOS 27.3 で、動的リンク先はシステム内に限られました。開発 SDK とコンパイラの読み取りを子プロセスで禁止し、対照の読み取りが失敗することを確認しました。同じ制限で両版とも非表示窓の初期化と一覧取得が完了しました。SDK 未導入の別の Mac での試験は残ります。

同日、利用者が専用フォルダの第 2 版を実機で確認しました。追記して保存した文書をアプリの再起動後に開き直し、追記が残っていることを確認しました。更新と旧版復帰、削除時の文書保全は上記の自動検査による確認です。

この段階ではローカル試験に限ります。外部配布、Developer ID 署名、公証、ダウンロード後の Gatekeeper、Windows と Linux での導入は未検証です。

### 交換時と将来の対応時に追加する試験

- **外部ライブラリの交換時**　同じ .nx・.html・対応 CSS と操作列で旧版と新版を別々にビルドします。アプリと共通 IR に変更がないこと、旧ライブラリへの依存が残らないことを確認します。都市検索の通知順・行の同一性・解除に加え、固定したフォントと表示条件で折り返し、部品の配置、入力位置、操作対象を照合します。未対応指定の診断や終了後の資源解放も確認します。
- **スマホ対応時**　クリアのタップで Action が 1 回だけ発生すること、編集中の回転・キーボード表示で入力欄と選択が維持されること、休止・復帰を繰り返しても購読数が増えないことを確認します。画面破棄後の遅延通知と、プロセス終了後の再起動は別に試します。

この追加試験のために M26.5.2 や M31.1.1 で二つ目の描画実装やスマホ版を用意する必要はありません。

## 未決事項

- 初期の `data-query` は段落に保持して試験から読み戻します。任意属性の外部公開や CSS での参照範囲、変換中の外部更新と OS ごとの取消通知、対応タグ・アクセシビリティの拡張範囲は未決定です。
- Desktop のターゲット名、入口の公開 API、Native Store の提供形態、ホストとの具体的な ABI、採用ライブラリ、共通 CSS の範囲は未決定です。スマホ対応の時期は未定です。M30 は停止を維持します。
