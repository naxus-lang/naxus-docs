# 技術課題

作業開始時と再開時にこの表を確認し、対象領域・関連工程・共通部分に関係する課題だけを開きます。通常の調査では `issues/archive/` を検索から除きます。再発や意思決定の調査時だけ該当 ID を指定して履歴を参照します。

[Web・Desktop と RealWorld の後続工程](../ROADMAP.md#m32-web-とデスクトップのアプリ開発基盤)は M32 に集約しました。対象課題の「関連工程」は M32 の担当工程を先頭に置き、以前の検証や他領域の参照先も残しています。

<!-- active:start -->
| ID | 重要度 | 状態 | 課題 | 関連工程 |
|---|---|---|---|---|
| [COMMON-0003](active/common/0003-distribution-inventory.md) | High | Open | 依存照合と配布物の対応を継続的に確認する | M32.8.2・M25・M26・M27.13・M29 |
| [COMPILER-0002](active/compiler/0002-ui-roles.md) | Low | Open | UI の役割を追加したときの処理漏れ | M32.2.2・M26.5・M31.4 |
| [COMPILER-0004](active/compiler/0004-integer-bounds.md) | High | Confirmed | u64 上限超過の十進リテラルが 0 になる | M32.7.1・M25・M26 |
| [COMPILER-0005](active/compiler/0005-package-exports.md) | High | Confirmed | 公式パッケージの公開名とファイルの対応がコンパイラにハードコードされている | M32.1.2・M32.8.1・M25.3・M25.11・M26.1.1 |
| [COMPILER-0006](active/compiler/0006-stream-link.md) | High | Confirmed | SSE 単独でも WebSocket 実装と libcrypto がリンク対象になる | M32.7.4・M24・M25.6・M27 |
| [COMPILER-0007](active/compiler/0007-array-value-codegen.md) | High | Confirmed | 4,096 バイトの固定長配列を含む戻り値で機械語が急増する | M32.7.4・M14・M25.8・M27.2 |
| [COMPILER-0008](active/compiler/0008-iconv-link.md) | Medium | Confirmed | 文字コード変換を使わないファイル操作にも libiconv がリンクされる | M32.7.4・M14・M25.6 |
| [COMPILER-0009](active/compiler/0009-layout-list.md) | Medium | Confirmed | `List<string>` を持つ構造体の layout が理由を表示せず失敗する | M32.7.1・M25・M27.2 |
| [COMPILER-0011](active/compiler/0011-editor-ssr.md) | Medium | Open | エディタの診断経路が SSR やデスクトップのコード生成まで実行する | M32.2.2・M25.8・M26.2.9・M30・M31.1.1 |
| [CONCURRENCY-0001](active/concurrency/0001-channel-close.md) | High | Confirmed | 自己ホスト版が Channel.close を拒否する | M32.7.2・M21・M25 |
| [CONCURRENCY-0002](active/concurrency/0002-nested-cancellation.md) | Medium | Open | 外側のキャンセルが内側のチャネル待機に届かない可能性 | M32.7.2・M21 |
| [CONCURRENCY-0003](active/concurrency/0003-reactive-boundary.md) | Medium | Open | Reactive の購読管理とストリームのあふれ処理の担当範囲を見直す | M32.7.2・M23・M23.5・M24 |
| [DBMS-0001](active/dbms/0001-article-latency.md) | High | Open | 記事取引の PostgreSQL 比較に未達条件が残る | M29.5・M29.7 |
| [DBMS-0002](active/dbms/0002-restore-scope.md) | Medium | Open | 復元時間の測定範囲が限定されている | M29.7 |
| [DBMS-0003](active/dbms/0003-idle-worker-reaping.md) | Medium | Open | 記事サーバーのアイドル時に終了した子の回収が遅れる可能性 | M29.6・M29.7 |
| [DBMS-0004](active/dbms/0004-sql-token-contract.md) | High | Confirmed | SQL 文の振り分けが C 側の列挙順と Naxus 側の数値に依存する | M29.9 |
| [DESKTOP-0004](active/desktop/0004-component-instances.md) | High | Confirmed | 同じ子コンポーネントを複数配置できず、子の入れ子も制限される | M32.2.1・M32.3.1・M31.5・M31.13・M30 |
| [DESKTOP-0005](active/desktop/0005-document-composition.md) | High | Confirmed | 文書ウィンドウがイベントループを所有し、共通 UI に編集部品を組み込めない | M32.3.4・M32.3.5・M31.19・M31.20・M30 |
| [DESKTOP-0006](active/desktop/0006-partial-updates.md) | Medium | Confirmed | 局所的な状態変更でも画面のルートから表示と配置を処理する | M32.3.6・M31.13・M31.14・M31.15・M30 |
| [DESKTOP-0007](active/desktop/0007-list-virtualization.md) | Medium | Confirmed | 画面外の一覧行も保持し、要素の生成・計測・配置が総行数に依存する | M32.3.7・M31.15・M30 |
| [DESKTOP-0008](active/desktop/0008-document-layout.md) | Medium | Confirmed | 複数行エディターが本文や幅の変更時に全文を組み直す | M32.3.8・M31.18・M31.20・M30 |
| [DESKTOP-0009](active/desktop/0009-frame-latency.md) | Medium | Open | メインスレッドでの描画と GPU 完了待ちが入力に与える影響が未測定 | M32.3.9・M31.12・M31.15・M31.20・M30 |
| [DESKTOP-0010](active/desktop/0010-platform-boundary.md) | Medium | Open | UI の状態管理と編集処理に macOS 側の型が残り、移植範囲が未確定 | M32.3.2・M31.11・M31.13・M31.18・M31.20 |
| [DESKTOP-0011](active/desktop/0011-html-css-scope.md) | Medium | Open | IDE の画面構成に必要な HTML・CSS の追加範囲と検証条件が未確定 | M32.3.3・M31.14・M31.20・M30 |
| [DESKTOP-0012](active/desktop/0012-native-methods.md) | High | Confirmed | 共通 UI のイベント処理から通常の Native ファイル読込処理を呼ぶと生成に失敗する | M32.3.0・M32.3.4・M31.20 |
| [IDE-0001](active/ide/0001-execution-identity.md) | Medium | Open | 作業コピーと実行結果の取り違えを防ぐ操作が未検証 | M30.1・M30.2 |
| [LANGUAGE-0001](active/language/0001-string-api.md) | Medium | Confirmed | 仕様にある byteLength と charAt を自己ホスト版が拒否する | M32.7.1・M13・M25・M26 |
| [PACKAGES-0002](active/packages/0002-http-segment.md) | Medium | Confirmed | HttpClient.segment のドット要素で URL の階層が変わる | M32.7.3・M27 |
| [PACKAGES-0003](active/packages/0003-http-json-int.md) | Medium | Confirmed | HTTP の整数判定前に小数が丸められる | M32.7.3・M27 |
| [PACKAGES-0004](active/packages/0004-public-api.md) | High | Confirmed | ライブラリの作者がパッケージ外に公開する API を制御できない | M32.1.2・M32.8.1・M25.10・M25.11・M26.1.1 |
| [PACKAGES-0005](active/packages/0005-postgres-boundary.md) | High | Confirmed | PostgreSQL の SQL 生成と接続ポリシーがパッケージ・コンパイラ・ランタイムに分散している | M32.5.2・M19・M24・M27 |
| [PACKAGES-0006](active/packages/0006-http-boundary.md) | High | Confirmed | HTTP のルーティング・応答規則とストリーム処理が複数の層に分散している | M32.4.1・M24・M27 |
| [PACKAGES-0007](active/packages/0007-browser-http-runtime.md) | Medium | Confirmed | ブラウザの HTTP クライアントの通信・応答規則が共通 JS ランタイムにある | M32.6.4・M32.6.6・M32.7.3・M26.1.4・M27 |
| [PACKAGES-0008](active/packages/0008-native-https-client.md) | High | Confirmed | Native から認証先への HTTPS と SSR 用の公開 GET を制御する | M32.4.4・M27.5・M27.9 |
| [PACKAGES-0009](active/packages/0009-identity-crypto.md) | High | Confirmed | 認証用乱数・署名・公開鍵検証の Native 接続が揃っていない | M32.4.4・M27.5 |
| [RUNTIME-0001](active/runtime/0001-clock-zero.md) | Medium | Confirmed | 外部時計の起点で 0 ms の期限判定が変わる | M32.7.2・M22.5 |
| [RUNTIME-0002](active/runtime/0002-json-boundary.md) | High | Open | JSON の型変換規則がコンパイラとアプリケーション用ランタイムに分散している | M32.7.3・M24・M25.8・M27 |
| [RUNTIME-0003](active/runtime/0003-library-candidates.md) | Low | Open | 文字列・List・Map・Decimal の標準ライブラリへの移管可否を機能別に検証する | M32.7.5・M9.5・M13・M25.6 |
| [TOOLING-0001](active/tooling/0001-lsp-workspace.md) | Medium | Open | LSP の代替探索が別ワークスペースの入口を選び得る | M32.2.3・M25・M30 |
| [TOOLING-0002](active/tooling/0002-lsp-diagnostic-version.md) | Medium | Open | 編集中に配信する診断に文書版が付かない | M32.2.3・M25・M30 |
| [TOOLING-0003](active/tooling/0003-host-runtime.md) | Medium | Confirmed | 開発ツール固有のホスト処理がアプリ用ランタイムと同じ場所で管理されている | M32.7.5・M25.8・M26.1.5・M26.1.6・M30 |
| [TOOLING-0004](active/tooling/0004-realworld-artifacts.md) | High | Confirmed | Web 成果物の構築に生成 JS の解析・切断・追記が必要 | M32.4.2・M32.8.1・M27.2・M27.9 |
| [TOOLING-0005](active/tooling/0005-linux-native-sdk.md) | High | Open | 配備先の Linux 向け SDK と実行形式の成立が未検証 | M32.8.2・M25・M27.13 |
| [TOOLING-0006](active/tooling/0006-application-targets.md) | High | Open | アプリの target から js を外し、Web のビルドで必要な JS を生成する | M32.1.1・M32.1.3・M32.4.2・M27.2 |
| [TOOLING-0007](active/tooling/0007-lsp-package-definition.md) | Medium | Confirmed | LSP の定義ジャンプが別パッケージの同名の型を指す | M32.1.2・M32.2.3 |
| [TOOLING-0008](active/tooling/0008-legacy-available.md) | Medium | Confirmed | 旧 Rust 解析器が SDK の @Available を引数過多として拒否する | M32.2.3・M32.1.2 |
| [WEB-0001](active/web/0001-ime-reset.md) | Medium | Open | 変換中のリセット後に通常入力を無視し続ける経路 | M32.6.4・M26.2.7・M27 |
| [WEB-0002](active/web/0002-group-disable.md) | Medium | Confirmed | 無効なフォームで子だけを再び編集可能にできる | M32.6.4・M26.2.7 |
| [WEB-0005](active/web/0005-realworld-ssr.md) | Medium | Confirmed | RealWorld の文書ごとの SSR 処理で一覧の初期描画が遅れる | M32.8.4・M27.9・M27.12・M27.13 |
| [WEB-0006](active/web/0006-realworld-api.md) | Medium | Confirmed | RealWorld の一覧取得とお気に入り変更で API の応答時間が長い | M32.8.4・M27.6・M27.12 |
| [WEB-0007](active/web/0007-realworld-favorite.md) | Medium | Confirmed | RealWorld のお気に入り登録で本人照会と記事再取得が画面反映までに直列に入る | M32.8.4・M27.8・M27.11・M27.12 |
| [WEB-0008](active/web/0008-native-origin.md) | High | Confirmed | Web と API の独立起動と同一オリジン配信が Python に依存する | M32.4.1・M32.4.2・M32.4.3・M27.3 |
| [WEB-0009](active/web/0009-native-oidc.md) | High | Confirmed | Google ログイン開始と本人確認を Python が処理している | M32.5.1・M27.5 |
| [WEB-0010](active/web/0010-native-session.md) | High | Confirmed | JWT・Cookie・CSRF の判断と発行が認証中継に残っている | M32.5.1・M27.5 |
| [WEB-0011](active/web/0011-realworld-native-ssr.md) | High | Confirmed | RealWorld の動的な初期 HTML を Native で生成できない | M32.2.1・M32.6.1・M27.9 |
| [WEB-0012](active/web/0012-realworld-hydration.md) | High | Confirmed | 動的 DOM と初期データの再利用が手書きスクリプトに依存する | M32.2.1・M32.6.4・M27.9 |
| [WEB-0013](active/web/0013-browser-lifecycle.md) | High | Confirmed | URL・ブラウザ復帰・入力イベントの処理が Web アプリ外にある | M32.6.4・M27.7・M27.8 |
| [WEB-0014](active/web/0014-realworld-tag-input.md) | Medium | Confirmed | 記事のタグ欄でカンマ区切りとキー操作が移植されていない | M32.6.4・M27.8・M27.11 |
| [WEB-0015](active/web/0015-realworld-localization.md) | High | Confirmed | 英日別のビルドと URL 選択が Python の書き換えに依存する | M32.6.5・M27.10 |
| [WEB-0016](active/web/0016-realworld-markdown.md) | Medium | Confirmed | 記事本文の Markdown 変換が手書き JS と外部字句解析に依存する | M32.6.6・M27.10 |
| [WEB-0017](active/web/0017-realworld-discovery.md) | Medium | Confirmed | メタ情報・robots・XML サイトマップが Native の公開データと分離している | M32.6.6・M27.10 |
| [WEB-0018](active/web/0018-realworld-og-image.md) | Medium | Confirmed | OG 画像の生成が Swift と AppKit に限られている | M32.6.6・M32.8.2・M27.10 |
| [WEB-0019](active/web/0019-realworld-consent.md) | High | Confirmed | 同意の保存・撤回と解析の送信条件が手書き JS に依存する | M32.6.6・M27.10 |
| [WEB-0020](active/web/0020-realworld-api-contract.md) | High | Open | 27 操作と OpenAPI・公開ドキュメントの対応が未確定 | M32.5.2・M27.6 |
| [WEB-0021](active/web/0021-realworld-request-policy.md) | High | Confirmed | 要求・例外の記録と本番の応答制御に移植漏れがある | M32.5.2・M27.6・M27.11 |
| [WEB-0022](active/web/0022-realworld-identifiers.md) | Medium | Open | 既存データと公開 ID の互換条件が未検証 | M32.5.2・M27.4・M27.6 |
| [WEB-0023](active/web/0023-realworld-maintenance.md) | High | Confirmed | 冪等性記録と期限切れセッションの定期処理が Python 起動に依存する | M32.5.2・M27.4・M27.13 |
| [WEB-0024](active/web/0024-realworld-parity.md) | High | Confirmed | 統合試験の対象に認証・配信の代替処理が含まれている | M32.8.3・M27.11・M27.12 |
| [WEB-0025](active/web/0025-realworld-operations.md) | High | Deferred | 配備・起動監視・切り戻しを Naxus の成果物で再現できていない | M32.8.5・M27.13 |
| [WEB-0026](active/web/0026-nested-outlets.md) | High | Confirmed | 親画面を維持したまま子ルートを切り替えられない | M32.2.2・M32.4.2・M32.6.1・M32.6.4 |
| [WEB-0027](active/web/0027-router-link-updates.md) | Medium | Confirmed | 引数付きリンクが変わらない更新でも全ルートを再照合する | M32.1.3・M32.8.1・M32.8.4 |
<!-- active:end -->

## 登録

[テンプレート](TEMPLATE.md)を `active/<領域>/0001-short-name.md` に複製します。領域は common、language、compiler、runtime、concurrency、packages、web、desktop、dbms、tooling、ide です。領域名を大文字にした接頭辞と領域内の連番で ID を作ります。両ディレクトリのファイル名から最大番号を確認し、次の番号を使います。ID は移動後も維持し、再利用しません。

- 実装上の制約、観測した不具合、設計上の懸念、未検証の条件を区別します。再現方法や根拠を添え、推測は仮説と明記します。作業計画や生ログは .work に置きます。
- 重要度は Critical（データの正しさや開発継続に重大な影響）、High（後続の手戻りが大きい）、Medium（品質・性能に影響）、Low（局所的な改善）です。
- Open、Investigating、Confirmed、In Progress、Deferred は未解決です。保留時は再開条件を本文に残します。

## 更新と終了

1. [並行作業の手順](../development/parallel.md)に従い、関連課題と索引の変更を調整します。登録・更新後は docs 直下で下記のコマンドを実行します。表は自動生成します。
2. 解決条件を満たしたら同じ変更で状態を Resolved にし、終了日（YYYY-MM-DD）、終了根拠、本文に原因・修正箇所・回帰試験結果を記録します。修正コミットがあれば併記します。未検証のまま閉じません。Rejected は判断理由、Duplicate は統合先 ID を記録します。
3. `sync` は全領域の終了済み課題を `archive/<終了年>/<領域>/` に移し、未解決一覧から外します。Git のステージは変更しません。旧パスへの参照と移動先からの相対リンクを直し、移動元・移動先・索引を一緒にレビューします。恒久的な資料では課題 ID で参照すると移動の影響を抑えられます。
4. 検査が通るまで作業を完了にしません。再発時は同じ ID を active に戻し、従来の終了記録を本文に移し、終了欄を空にして再同期します。

~~~sh
python3 scripts/issues.py sync
python3 scripts/issues.py check
python3 scripts/check-links.py
git diff --check
~~~
