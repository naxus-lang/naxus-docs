# Naxus IDE の操作比較と画面案（M30.1.1）

2026-12-25。[工程](../ROADMAP.md#m30-naxus-ide)・[Focus と Air の先行調査](m30-focus-air.md)の続きです。提案の中心は、**人間が失敗した実行を開いても、進行中の AI の停止位置や作業対象を変えない**ことです。調査、制御の引き継ぎ、変更の適用を別の操作にします。

## 証拠の範囲

- **公開構想**。先行調査の [Focus 発表](https://blog.jetbrains.com/blog/2026/12/15/redefining-the-ide-intelligence-delivered-everywhere/)にある作業場所の分離や IDE CLI の試験計画は設計の参考です。Rider で同じ CLI が使える根拠にはしません。
- **操作資料**。以下は公式ヘルプ本文と画面説明から追った手順です。Visual Studio は Windows 版 Microsoft Learn の現行ビュー、Rider と DataGrip は 2026.3、pgAdmin 4 は 9.19、Supabase Studio と Figma Design は版番号のない Web 資料です。別々に説明される機能間の選択保持や自動遷移は推定しません。
- **実機**。今回、各製品の起動、画像・動画自体の検証、Naxus の再試験は行っていません。Naxus については既存の Chrome 試験記録と試験コードを照合しました。以下の画面案は未実装です。

## 1. 失敗したテストから呼び出し元へ

| 製品 | 失敗を選ぶ | 停止位置と詳細 | 人間が戻る・介入する・再試験する |
|---|---|---|---|
| Visual Studio | [Test Explorer](https://learn.microsoft.com/en-us/visualstudio/test/unit-test-basics?view=visualstudio) の Failed Tests から対象を選び、停止点を置いて[右クリックで Debug](https://learn.microsoft.com/en-us/visualstudio/test/debug-unit-tests-with-test-explorer?view=visualstudio) | [Call Stack](https://learn.microsoft.com/en-us/visualstudio/debugger/how-to-use-the-call-stack-window?view=visualstudio) で呼び出し元をダブルクリック。ソースと Locals などの表示対象が移り、実行位置は維持される | 実行位置のフレームを再選択。[F10 で一行進み、F5 で続行、Restart で再起動](https://learn.microsoft.com/en-us/visualstudio/debugger/debugger-feature-tour?view=visualstudio)。対象テストの合否は Test Explorer で確認 |
| Rider | [Unit Tests](https://www.jetbrains.com/help/rider/Unit_Testing_in_Solution.html) でセッションの結果と出力を確認。対象を選び Debug Unit Tests | [Debug](https://www.jetbrains.com/help/rider/Debug_Tool_Window.html) 左のスレッドとフレームを選択。呼び出し元のローカル変数と Watch を Variables で確認 | 停止したスレッドの先頭フレームに戻り、F8 で一行進むか F9 で再開。Tests → Rerun Failed Tests で失敗分を再試験 |

どちらも失敗結果からのデバッグは再現のための新しい実行として扱います。前の失敗時点の変数が復元されるとは限りません。HTTP 404 だけでデバッガーが停止する前提も置きません。

| 経路 | 資料で確認した範囲 | Naxus での判断 |
|---|---|---|
| Visual Studio の AI | [Copilot Chat の Debugger](https://learn.microsoft.com/en-us/visualstudio/debugger/debug-with-copilot-prompts?view=visualstudio) が再現、停止点・トレースポイントによる調査、修正の検証を支援 | 原因の説明から該当する観測へ戻れるようにする |
| Rider の AI | [debugging-code](https://www.jetbrains.com/help/rider/AI_skills_hooks.html) が開いているソリューションで停止点、ステップ、変数、スタックを調査。[外部クライアント](https://www.jetbrains.com/help/rider/mcp-server.html) も IDE の機能を利用 | 変更前に根拠を残す。AI の調査中も人間が同じ停止情報を読めるようにする |
| GUI なし | [.NET CLI の絞り込み実行](https://learn.microsoft.com/en-us/dotnet/core/testing/selective-unit-tests?pivots=mstest) は可能。両 IDE を起動せずに上記の AI デバッグ全体を完結し、途中で人間に制御を渡す手順は未確認 | CLI・API が実行を所有し、GUI は途中接続できる設計を試す。既存の [Air のレビュー](https://www.jetbrains.com/help/air/air-in-ides-review-changes.html) からは差分への注記を取り入れる |

## 2. PostgreSQL の制約から関連表と実行計画へ

独立した比較課題として、記事表の著者 ID から著者表をたどり、両表を結合する SELECT を調べます。制約の定義、関連する行、クエリの実行計画を区別します。

| 製品 | 入口・選択・関連表 | SQL と計画・戻り方 | 採用候補と保留理由 |
|---|---|---|---|
| DataGrip | Database Explorer の[外部キー](https://www.jetbrains.com/help/datagrip/foreign-keys.html)と [Show Diagram](https://www.jetbrains.com/help/datagrip/creating-diagrams.html) で構造を確認。[セルのメニュー](https://www.jetbrains.com/help/datagrip/explore-data-in-data-editor.html)から関連データへ移動 | SQL エディターから [Explain Plan / Explain Analyse](https://www.jetbrains.com/help/datagrip/query-execution-plan.html)。Database Output の Query Plan でグラフから Operation Tree に戻れる | 表の関係と行の移動を分ける。VSA の依存線だけから実在する外部キーを推定しない |
| pgAdmin | [表起点の ERD](https://www.pgadmin.org/docs/pgadmin4/9.19/erd_tool.html) は探索の深さを設定可能。スキーマ単位では別スキーマへの外部キーが図から落ちる | Generate SQL は DDL を Query Tool に開く。調べたい SELECT は別に用意し、[上の SQL と下の Explain パネル](https://www.pgadmin.org/docs/pgadmin4/9.19/query_tool.html)を往復 | 一段ずつ展開し範囲外を明示。図にない関係を「依存なし」と判定しない。DDL 自動実行は保留 |
| Supabase Studio | [Table Editor の表単位のサイドパネル](https://supabase.com/changelog/21219-dashboard-weekly-updates-05-02-24-12-02-24)で複合外部キーを管理。[Visual Schema Designer](https://supabase.com/features/visual-schema-designer) で表間の関係を確認 | [SQL Editor](https://supabase.com/kb/troubleshooting/understanding-postgresql-explain-output-Un9dqX) で EXPLAIN を付けて実行。図から SQL への選択引き継ぎ、元の表への自動復帰は未確認 | 表全体の制約を右に集約。複合キーを列ごとに独立編集する案は対応関係を見失うため保留 |

Naxus では接続先・DB・スキーマ・ロール・起点表を固定し、関連表から「起点へ戻る」で選択と表示範囲を復元します。SQL と計画は取得時の版で対にします。まず推定計画を開き、文を実行する ANALYZE は権限と対象を確認する別操作にします。404 の試験には DB 操作を挿入しません。

## 3. Figma の選択と編集

| 操作 | 資料で確認した挙動 | Naxus への提案 |
|---|---|---|
| 選択と復帰 | [キャンバスと Layers](https://help.figma.com/hc/en-us/articles/360040449873-Select-layers-and-objects) の双方から同じ要素を選択。左の名前にポインターを置くと設定に応じて図を強調。入れ子は親から入り Shift+Enter で親を再選択 | 左の機能ツリーと中央の図は同じ要素 ID を参照。ホバーでは右の詳細を切り替えない。親への移動と閲覧履歴の「戻る」を分ける |
| 編集 | 選択した要素の[右側の Fill](https://help.figma.com/hc/en-us/articles/360041003694-Guide-to-fills) で塗りを変更 | 右で変更対象と影響先を示す。選択時にツリーが常に自動展開・スクロールするかは未確認 |
| 取り消し | [位置や寸法の変更](https://help.figma.com/hc/en-us/articles/360039956914-Adjust-alignment-rotation-position-and-dimensions)は ⌘Z / Ctrl+Z、[エージェントの直近の変更](https://help.figma.com/hc/en-us/articles/37998629035799-Work-with-the-Figma-agent-in-design-files)はチャットの Undo から戻せる | 「配置を戻す」「ソース変更を戻す」と対象を表示。実行記録は固定し、取り消し対象に含めない |

## 4. M30.1.2 の画面案

[既存試験の記録](../adr/compiler/0087-browser-rendering.md#m2634-の実装範囲)と[試験コード](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-browser-debug.py#L249-L278)が題材です。既存試験は試験用 HTML の経路だけを変更し、同じセッションで再読み込みします。受信経路、HTTP ステータス、通信結果（http-error / success）、表示文字列を検査します。画面案では転送完了を独立した欄にしています。以下の機能名、作業コピー名、版 A/B は試作用の表示例です。

```text
機能  読み込み試験  │ 作業コピー W1 │ 編集版 B │ 閲覧中 A │ 制御 AI  [引き継ぐ]
──────────────────────────────────────────────────────────────────────
機能・タスク       │ 設計図 / コード / 差分              │ 選択した通信
▾ 読み込み試験     │ [Load] → [Fetch 404] → [failed]    │ A・世代1・通信1
  仕様・公開型     │            ↑ 選択中                 │ 受信記録 /wrong
  依存先・テスト   │ 実行時の観測を重ねる [表示中]       │ [当時のコード] [注記]
  共有型の参照元   │ [選択元に戻る]                      │ [AIに依頼] [手動編集]
──────────────────────────────────────────────────────────────────────
実行履歴  [Aを固定] [Bと比較]   HTTP    転送      #status     サーバー受信
 A  世代1  Load  通信1          404     完了      failed      /wrong
 B  世代2  Load  通信1          200     完了      loaded      /ok
```

1. **機能一覧 → 失敗時の図**。AI は GUI なしで試験を開始し、Load を押して応答と表示を取得します。人間は後から A を固定し、404 を選びます。最新の B が届いても A の選択は動かしません。過去に停止していなければ変数は「未取得」とし、必要なら停止点付きで別実行を作ります。
2. **図 → コード → 介入**。サーバー受信記録と当時の fetch 呼び出しを照合します。試験サーバーは /wrong に 404 を返します。AI への注記は版と対象を付けて送ります。手動の場合は AI の次の変更操作を止め、進行中の操作結果と停止状態を確認して制御を移します。デバッグ対象の一時停止と AI の操作停止は別です。制御を返す際に版を再照合し、古い修正案は再作成します。
3. **差分 → 再実行 → 比較**。経路を /wrong から /ok に変え、全再読み込み後に新しい世代で同じ Load を実行します。旧世代への操作は拒否します。両方とも通信番号は 1 です。サーバー受信、HTTP 200、転送完了、#status の loaded がそろって復旧とします。200 でも failed なら表示試験は失敗です。比較を閉じると A の選択位置へ戻ります。

### 設計図とコードの整合

- **配置**は座標だけを保存し、ソース差分を作りません。**意味の編集**は解決済みの UI 属性や依存先を対象に、変更予定のコードと影響するスライス、診断を表示します。適用直前に元の版を検査し、競合時は差分を更新します。
- コードから変更した場合も再解析し、同じ要素の図と右欄を更新します。対応が一意に決まらない場合は候補を示して反映を保留します。構文エラー時は最後に解析できた版を明示します。取り消しも現在の版に対する逆差分として確認します。
- **観測**の矢印は読み取り専用です。404 の線から当時のコードへ移動できても、線の書き換えで過去の結果は変えられません。試験 HTML に対する図からの自動修正は未確認です。双方向編集は別途、静的に対応付けられる要素で試します。

### 軽量 AI に渡す情報と記録

| 判断 | 採用候補 | 保留する案と理由 |
|---|---|---|
| VSA | 選択機能の仕様抜粋、公開型、直接依存、関連テスト、失敗した観測と参照先を先に返す。共有型を変える場合は逆参照から他機能のテストまで広げる | 全ログの常時投入は費用が不明。機能内への固定は共有変更を見落とす。仕様・解析結果・観測・AI の推定を分ける |
| キャッシュ | 作業コピー、未保存内容を含む入力、依存、設定、ツール版を照合。仕様だけ変われば説明を更新し、ビルド入力が同一なら再利用。前回との差分と再利用理由を表示 | コミットだけでの照合は未保存変更を区別できない。過去の成功を新しい実行の証拠に流用しない |
| ログ | タスク、作業コピー、ソース版、ビルド、実行、ページ世代、操作、通信を区別。操作主体と制御移転も記録。詳細は必要時に取得 | 時刻だけの因果推定、結果不明の操作の自動再送は保留。対応不明・未取得・履歴失効を区別 |

[既存のブラウザ履歴](../tooling/cli.md#ブラウザ操作と通信)は操作がプロセスごとに 1,024 件、通信がページごとに 2,048 件が上限で、URL・本文・ヘッダーを保存しません。図中の経路は試験用サーバーの受信記録に由来します。試作では許可した試験経路だけを示し、クエリ値は伏せます。記録が欠けた場合は「不明」とし、推定で埋めません。

次の試作では、別作業コピーの同名機能、閲覧中の新着実行、履歴失効、200 でも表示不一致の状態も用意します。人間が版を取り違えず原因と表示を特定できるかを先に評価します。軽量 AI の正答率、費用、時間の改善は未測定です。[先行調査の評価方法](m30-focus-air.md#評価方法)に沿って後続工程で比較します。

## 5. M30.1.2 の試作結果

Figma MCP で編集可能な 10 画面を作成しました。W1 の「読み込み試験」を対象に、修正前 A と修正後 B でそれぞれ機能一覧、設計図、コード、差分、実行履歴を用意しました。上部に機能、作業コピー、編集版、閲覧中の実行版とページ世代を表示します。固定データを使った試作です。

1. A の設計図で Fetch を選び、当時のコードで /wrong を確認します。
2. 差分で /wrong から /ok への変更を確認します。削除行は A、追加行は B のコードに移ります。
3. 下部の B 行から修正後の結果に移り、設計図と履歴で 200 と loaded を照合します。タブ移動では閲覧中の版を維持します。

Figma のクリック遷移 156 件を API で読み戻し、設定した移動先と照合しました。A の設計図と B の差分の描画を確認しました。プレゼンテーションモードでの通し操作は未確認です。別途ローカル HTML 版は Chrome で幅 1,360 px と 1,024 px の画面遷移を検査しました。別作業コピー W2 は HTML 版だけの仮想例です。新着実行、履歴失効、表示不一致は未試作です。AI への修正指示と手動編集は M30.1.3 の対象です。
