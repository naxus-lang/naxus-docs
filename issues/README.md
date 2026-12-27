# 技術課題

作業開始時と再開時にこの表を確認し、対象領域・関連工程・共通部分に関係する課題だけを開きます。通常の調査では `issues/archive/` を検索から除きます。再発や意思決定の調査時だけ該当 ID を指定して履歴を参照します。

<!-- active:start -->
| ID | 重要度 | 状態 | 課題 | 関連工程 |
|---|---|---|---|---|
| [COMMON-0001](active/common/0001-sdk-baseline.md) | Medium | Confirmed | 開発 SDK の健全性確認だけでは JS 試験の前提を判別できない | M25・M26・M31 |
| [COMMON-0002](active/common/0002-runtime-suite.md) | Medium | Confirmed | ランタイムのリンク照合が JS 専用例で中断する | M25・M26・M27 |
| [COMMON-0003](active/common/0003-distribution-inventory.md) | High | Open | 依存照合と配布物の対応を継続的に確認する | M25・M26・M29 |
| [COMPILER-0002](active/compiler/0002-ui-roles.md) | Low | Open | UI の役割を追加したときの処理漏れ | M26.5・M31.4 |
| [COMPILER-0004](active/compiler/0004-integer-bounds.md) | High | Confirmed | u64 上限超過の十進リテラルが 0 になる | M25・M26 |
| [COMPILER-0005](active/compiler/0005-package-exports.md) | High | Confirmed | 公式パッケージの公開名とファイルの対応がコンパイラにハードコードされている | M25.3・M25.11・M26.1.1 |
| [COMPILER-0006](active/compiler/0006-stream-link.md) | High | Confirmed | SSE 単独でも WebSocket 実装と libcrypto がリンク対象になる | M24・M25.6・M27 |
| [COMPILER-0007](active/compiler/0007-array-value-codegen.md) | High | Confirmed | 4,096 バイトの固定長配列を含む戻り値で機械語が急増する | M14・M25.8・M27.2 |
| [COMPILER-0008](active/compiler/0008-iconv-link.md) | Medium | Confirmed | 文字コード変換を使わないファイル操作にも libiconv がリンクされる | M14・M25.6 |
| [COMPILER-0009](active/compiler/0009-layout-list.md) | Medium | Confirmed | `List<string>` を持つ構造体の layout が理由を表示せず失敗する | M25・M27.2 |
| [COMPILER-0010](active/compiler/0010-js-output-deps.md) | Medium | Confirmed | JS のファイル出力から Native のコード生成に依存が及ぶ | M25.6・M26・M27 |
| [COMPILER-0011](active/compiler/0011-editor-ssr.md) | Medium | Open | エディタの診断経路が SSR やデスクトップのコード生成まで実行する | M25.8・M26.2.9・M30・M31.1.1 |
| [CONCURRENCY-0001](active/concurrency/0001-channel-close.md) | High | Confirmed | 自己ホスト版が Channel.close を拒否する | M21・M25 |
| [CONCURRENCY-0002](active/concurrency/0002-nested-cancellation.md) | Medium | Open | 外側のキャンセルが内側のチャネル待機に届かない可能性 | M21 |
| [CONCURRENCY-0003](active/concurrency/0003-reactive-boundary.md) | Medium | Open | Reactive の購読管理とストリームのあふれ処理の担当範囲を見直す | M23・M23.5・M24 |
| [DBMS-0001](active/dbms/0001-article-latency.md) | High | Open | 記事取引の PostgreSQL 比較に未達条件が残る | M29.5・M29.7 |
| [DBMS-0002](active/dbms/0002-restore-scope.md) | Medium | Open | 復元時間の測定範囲が限定されている | M29.7 |
| [DBMS-0003](active/dbms/0003-idle-worker-reaping.md) | Medium | Open | 記事サーバーのアイドル時に終了した子の回収が遅れる可能性 | M29.6・M29.7 |
| [DBMS-0004](active/dbms/0004-sql-token-contract.md) | High | Confirmed | SQL 文の振り分けが C 側の列挙順と Naxus 側の数値に依存する | M29.9 |
| [IDE-0001](active/ide/0001-execution-identity.md) | Medium | Open | 作業コピーと実行結果の取り違えを防ぐ操作が未検証 | M30.1・M30.2 |
| [LANGUAGE-0001](active/language/0001-string-api.md) | Medium | Confirmed | 仕様にある byteLength と charAt を自己ホスト版が拒否する | M13・M25・M26 |
| [PACKAGES-0002](active/packages/0002-http-segment.md) | Medium | Confirmed | HttpClient.segment のドット要素で URL の階層が変わる | M27 |
| [PACKAGES-0003](active/packages/0003-http-json-int.md) | Medium | Confirmed | HTTP の整数判定前に小数が丸められる | M27 |
| [PACKAGES-0004](active/packages/0004-public-api.md) | High | Confirmed | ライブラリの作者がパッケージ外に公開する API を制御できない | M25.10・M25.11・M26.1.1 |
| [PACKAGES-0005](active/packages/0005-postgres-boundary.md) | High | Confirmed | PostgreSQL の SQL 生成と接続ポリシーがパッケージ・コンパイラ・ランタイムに分散している | M19・M24・M27 |
| [PACKAGES-0006](active/packages/0006-http-boundary.md) | High | Confirmed | HTTP のルーティング・応答規則とストリーム処理が複数の層に分散している | M24・M27 |
| [PACKAGES-0007](active/packages/0007-browser-http-runtime.md) | Medium | Confirmed | ブラウザの HTTP クライアントの通信・応答規則が共通 JS ランタイムにある | M26.1.4・M27 |
| [RUNTIME-0001](active/runtime/0001-clock-zero.md) | Medium | Confirmed | 外部時計の起点で 0 ms の期限判定が変わる | M22.5 |
| [RUNTIME-0002](active/runtime/0002-json-boundary.md) | High | Open | JSON の型変換規則がコンパイラとアプリケーション用ランタイムに分散している | M24・M25.8・M27 |
| [RUNTIME-0003](active/runtime/0003-library-candidates.md) | Low | Open | 文字列・List・Map・Decimal の標準ライブラリへの移管可否を機能別に検証する | M9.5・M13・M25.6 |
| [TOOLING-0001](active/tooling/0001-lsp-workspace.md) | Medium | Open | LSP の代替探索が別ワークスペースの入口を選び得る | M25・M30 |
| [TOOLING-0002](active/tooling/0002-lsp-diagnostic-version.md) | Medium | Open | 編集中に配信する診断に文書版が付かない | M25・M30 |
| [TOOLING-0003](active/tooling/0003-host-runtime.md) | Medium | Confirmed | 開発ツール固有のホスト処理がアプリ用ランタイムと同じ場所で管理されている | M25.8・M26.1.5・M26.1.6・M30 |
| [WEB-0001](active/web/0001-ime-reset.md) | Medium | Open | 変換中のリセット後に通常入力を無視し続ける経路 | M26.2.7・M27 |
| [WEB-0002](active/web/0002-group-disable.md) | Medium | Confirmed | 無効なフォームで子だけを再び編集可能にできる | M26.2.7 |
| [WEB-0003](active/web/0003-article-keys.md) | Medium | Open | 記事一覧の重複 slug が表示更新まで検出されない | M27 |
| [WEB-0004](active/web/0004-ssr-route-stamp.md) | Medium | Confirmed | HTML と JS の生成順が共有ルートの書き換えに依存する | M26.2.9・M26.5・M27 |
| [WEB-0005](active/web/0005-realworld-ssr.md) | Medium | Confirmed | RealWorld の文書ごとの SSR 処理で一覧の初期描画が遅れる | M27.9・M27.12・M27.13 |
| [WEB-0006](active/web/0006-realworld-api.md) | Medium | Confirmed | RealWorld の一覧取得とお気に入り変更で API の応答時間が長い | M27.6・M27.12 |
| [WEB-0007](active/web/0007-realworld-favorite.md) | Medium | Confirmed | RealWorld のお気に入り登録で本人照会と記事再取得が画面反映までに直列に入る | M27.8・M27.11・M27.12 |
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
