# M29.6.1　製品コードと試験・研究の配置

[基本設計](architecture.md)・[操作別の変更](slices.md)・[取引と復旧](integration.md)・[サーバーとクライアント](server.md)

大量取込から始まった bulk ディレクトリを廃止しました。naxus-dbms 直下が Native プロジェクトのルートです。コマンド名、保存形式、同期・公開条件は維持しています。過去の Git リビジョンを指定して比較する場合は、そのリビジョンでのパスを使います。

## 変更する場所

| 目的 | パスと責務 |
|---|---|
| コマンドの追加 | src/main.nx が src/cli/commands.nx を呼び、通常実行と復旧で同じ操作を選びます。 |
| 行の変更 | src/engine の insert・update・delete・compare に制約検査、木の変更、索引差分を操作別に置きます。一括取込は bulk-load、検索は select です。 |
| 永続化 | 同じ階層の storage・index・snapshot・transaction・wal・recovery がバッファ、索引、世代、取引の確定、記録、再生を担当します。 |
| サーバー | src/server の connection・authentication・authorization・cancellation・response に受付、鍵照合、許可判定、中断、応答を分けます。 |
| クライアント | src/client の connection・request・response と article-client.nx に送受信と結果判定を置きます。共有フレーム、記事用変換、FFI 宣言は src/protocol です。 |
| OS 対応 | src/platform/common に C の入出力とソケット、darwin と linux に旧形式のファイル複製処理を置きます。 |
| 記事の例 | examples/articles にキー・値の検査、公開条件・点数・ID 範囲、出力処理を置きます。 |
| 正しさ | tests 内の unit・integration・concurrency・recovery・regression・server に検査を置きます。接続両端の試験は tests/server/check_server.py にまとめています。 |
| 性能比較と研究 | benchmarks/workloads に継続比較、research に旧プロジェクト、試験専用の常駐化・キャッシュ、WAL や GPU の実験を置きます。 |
| 開発作業 | tools/build・profiling・reporting でビルド、診断、集計を行います。統合版の出力先は out です。 |

src 配下に Python を置きません。通常版から試験・計測用の実装を読み込まないことを配置試験で検査します。試験専用の変更は一時コピーへ適用します。

記事の型と検索条件はビルド時に参照します。既存の NXA 索引、公開状態と点数の符号化、通信の操作番号には記事固有の知識が残ります。現行の CLI、サーバー、クライアントは一つの kv-bulk にリンクします。汎用スキーマの差し替えやクライアントの単独配布は未実装です。

## 再現

macOS arm64 で固定 SDK、Python 環境、PostgreSQL を用意します。naxus-dbms 直下から次を実行します。mise.toml の build と test も同じ入口を使います。

```sh
py=.work/layout312/bin/python
"$py" -B -m tools.build.build .work/sdk
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.integration.check_articles
"$py" -B -m tests.concurrency.check_transactions
"$py" -B -m tests.regression.check_article_index
"$py" -B -m tests.server.check_server
"$py" -B -m tests.recovery.check_article_background
"$py" -B -m tests.regression.check_article_demand
```

追加の回帰確認には次を使います。既存の他製品比較基盤は benchmarks から実行します。

```sh
"$py" -B -m tests.integration.check_bulk
"$py" -B -m tests.integration.check_edits
"$py" -B -m tests.concurrency.check_publication .work/sdk
"$py" -B -m tests.recovery.check_tree_wal .work/sdk
"$py" -B -m tests.recovery.check_compact
"$py" -B -m tests.regression.check_article_commit
"$py" -B -m tests.recovery.check_article_wal
(cd benchmarks && ../.work/layout312/bin/python -B -m unittest discover -s tests)
```

移行用の隔離コピーと作業ツリーで上記の各検査が通過しました。比較基盤は 26 件です。公開前後の停止、世代固定、応答喪失時の結果不明と再接続時の二重確定防止を再確認しました。索引を再構築する対照版も一時ビルドしました。Linux はシェル構文だけを検査しました。過去の全研究の再実行、M29.5 の追加性能測定は行っていません。正式採用には引き続き PostgreSQL と同等以上の性能を求めます。

保存形式の確認では、移行前の naxus-dbms 9b46292 と移行後の release を使用しました。両方の版でそれぞれ新規に表を作成し、もう一方の版で検索・登録、作成側で検索・更新、再びもう一方で検索しました。両方向で本文と並び順が一致し、同じ token のまま seq が 0、1、2 と進みました。
