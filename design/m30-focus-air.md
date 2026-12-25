# JetBrains Focus と Air の調査（M30.1.1）

2026-12-25 に [Naxus IDE の画面設計](../ROADMAP.md#m30-naxus-ide)に向けて公開資料を調査しました。製品の実機評価、動画の視聴、性能比較は行っていません。画面構成は公式の操作説明と図の説明文から整理しました。Naxusの仕様決定ではありません。

## 何を参考にするか

人間が途中から参加したときに「どの作業の、どの版で、何が分かったか」を復元する導線を優先します。Focusは作業場所の分離、Airはセッションとレビュー、IntelliJ IDEAはAIが使うデバッガーの参考になります。

| 対象 | 公開情報から確認できる範囲 | 設計への示唆 |
|---|---|---|
| [Focus 発表](https://blog.jetbrains.com/blog/2026/12/15/redefining-the-ide-intelligence-delivered-everywhere/) | 2027年初めにEAP予定。軽量な編集、Air、バージョン管理を基本とし、必要な言語解析や実行ツールを追加 | レビュー画面は全プロジェクトの解析完了を待たず開く。未解析の領域を明示 |
| [Focus 初期画面と技術解説](https://blog.jetbrains.com/platform/2026/12/jetbrains-focus-what-changes-for-intellij-platform-plugin-developers/) | 同じウィンドウに通常のチェックアウトとレビュー用worktreeを別プロジェクトとして並べる。ルートと設定は独立 | 同名ファイルや同じコミットでも、作業中の差分を含めて区別 |
| [Air in IDEs](https://www.jetbrains.com/help/air/air-in-ides-quickstart.html) | 2026.3で統合。末尾に約8分の公式デモ。依頼、進捗確認、差分レビューまでの操作を掲載 | 人間の判断が必要なタスクを最短で開く |
| [IDE CLI 発表](https://blog.jetbrains.com/blog/2026/12/15/redefining-the-ide-intelligence-delivered-everywhere/) | Java・Kotlinから企業で試験中。GUIなしの解析、デバッグ、プロファイルを掲げる | Air CLIと区別。Netflixの効率改善20〜30%は独自CLIを使った特定課題での報告。製品版の保証値にもNaxusの目標値にも使わない |

## Air の操作を追う

1. [セッション一覧](https://www.jetbrains.com/help/air/air-in-ides-manage-sessions.html)で、IDE内、外部ツール、クラウドの作業をプロジェクトごとに把握します。[作業開始時](https://www.jetbrains.com/help/air/air-in-ides-start-a-session.html)に現在のファイルを直接編集するか、セッション専用worktreeで分離するかを選べます。分離は自動とは限りません。
2. [依頼とコンテキスト](https://www.jetbrains.com/help/air/air-in-ides-interact-with-the-agent.html)では、ファイル、シンボル、コミットなどを指定できます。進行中の処理を確認し、追加指示をキューに入れられます。[Air Context](https://www.jetbrains.com/air/)は意味索引による探索削減を掲げています。索引の無効化条件や仕様書との同期精度は今回の資料では確認できません。
3. 同ガイドの Agent UI はアルファ版です。セッションの上または隣に表、図、フォームなどを表示できます。AIが一時的に生成する図を、そのままコードと双方向同期する編集モデルとして扱える根拠はありません。
4. [レビュー](https://www.jetbrains.com/help/air/air-in-ides-review-changes.html)では変更一覧から差分を開き、コードに注記をまとめてエージェントへ返せます。Naxusでは図上の依存線、仕様の段落、実行時イベントにも注記を付け、対象の版とともに渡す案が考えられます。

## AI デバッグとコスト

- [IntelliJ IDEAのAgentic debugging](https://www.jetbrains.com/help/idea/agentic-debugging.html)は2026.1.3以降、IDE内蔵MCP経由で開始・停止、ブレークポイント、ステップ、スレッド・変数、式評価を提供します。2026.2以降のRouter modeでは必要な時点でツール説明を取得します。NaxusでもCLIのヘルプや結果の詳細を必要時だけ取得できる設計を比較対象にします。
- [Airの会話管理](https://www.jetbrains.com/help/air/air-in-ides-interact-with-the-agent.html)にはプロンプトキャッシュ失効後の再開コスト警告と圧縮があります。[Session explorer](https://www.jetbrains.com/help/air/session-explorer.html)はセッション別のモデル、時間、トークン、クレジットを集計します。これらの数値だけでは、どの実行結果を根拠に修正したかは分かりません。

## Naxus で試す画面と検証条件

業務アプリでは Vertical Slice Architecture（VSA）の各機能を、人間が開く画面と AI が問い合わせる情報の共通の単位にします。例えば記事検索であれば、まず検索条件の仕様、公開する型、依存先、関連テストを提示します。共有の型を変更するときには、他の機能の参照元まで対象を広げます。仕様書の記述、コンパイラが確認した事実、実行時の観測、AI の推定を区別し、元の資料や実行に戻れるようにします。

[既存のブラウザデバッグ記録](../adr/compiler/0087-browser-rendering.md)にある試験 API の 404 → 200を題材にします。既存の操作番号はプロセスをまたぐ一意性や、非同期処理の因果関係を保証しません。

- 左にタスクと対象の作業コピー、中央に操作・状態・通信の関連図、右に選択した要素の仕様とコード差分、下に修正前後の実行履歴を置きます。
- AIが調査した後、人間が404を選ぶと、その実行で使用したビルドとリクエスト、対応するソースを開きます。200の再試験と比較し、最終表示まで確認します。推定した対応は区別し、同時刻だけで因果を断定しません。
- 静的な依存線の編集は変更予定のソース差分と診断を確認して反映し、再解析した結果で図を更新します。過去の観測記録は固定し、図の配置変更はコードに影響させません。
- キャッシュは入力内容、未保存変更、解析設定、ツール版、依存先の変更に応じて再利用可否を判断します。仕様だけ変わった場合は関連する説明を更新し、無関係なビルド結果は再利用します。古い結果には版を表示します。
- ログは作業、ビルド、実行、操作を識別し、詳細は参照で取得します。秘密値や通信本文は既定で保存せず、履歴上限による欠落は明示します。AIには前回以降の差分と根拠への参照を優先して返します。

## 評価方法

比較時は同じ不具合、モデル、初期状態で全文ログと必要部分の取得を比べます。初回、再実行、別worktree、仕様変更後を分けます。原因の正答、修正後の表示、旧版混入の有無を先に確認し、入力トークン、キャッシュ済み入力、ツール往復、再現から検証までの時間を記録します。人間のレビューでは原因と検証結果を特定するまでの時間も測ります。
