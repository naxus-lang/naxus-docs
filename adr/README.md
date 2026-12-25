# Architecture Decision Records

各 ADR は **`NNNN-kebab-slug.md`**（4 桁連番 + スラッグ）。**番号はディレクトリごと**に振る（`compiler/0002` と `lsp/0002` は別物）。

## どこに書くか

| ディレクトリ | 書くこと |
|--------------|----------|
| **common** | マルチリポジトリ方針、`naxus-syntax` の公開契約、横断運用、DBMS 連携の是非 |
| **compiler** | `.nx` 規約、compile-time DI、IR・runtime、LLVM ツールとの境界 |
| **lsp** | 診断の出どころ、index、LSP プロトコル範囲 |
| **dbms** | 独立 DBMS と naxus の連携（着手時） |

言語仕様の改定は **compiler**（または **common** に影響が大きいとき）。LSP 固有は **lsp** に書き、compiler へはリンクだけ。

## テンプレート

```markdown
# 短いタイトル

Status: Accepted | Proposed | Superseded

<!-- 任意
repos:
  - naxus-compiler#abcdef1
-->

{1〜3 文: 文脈、決定、理由。}
```

任意セクション: **Considered Options**、**Consequences**（本当に価値があるときだけ）。

## 索引

### common

- [0001 — 設計の正本は naxus-docs](common/0001-docs-as-source-of-architecture.md)
- [0002 — ADR と実装の同期](common/0002-adr-and-implementation-sync.md)
- [0003 — naxus-syntax のリリース方針](common/0003-naxus-syntax-release-policy.md)
- [0004 — I/O ストリーム（open / close と DI）](common/0004-io-stream-open-close.md)
- [0005 — コンパイル速度・実行速度とバックエンドの選択](common/0005-performance-and-backends.md)
- [0006 — TypeScript に近い構文とコンパイル時の安全性](common/0006-language-design-principles.md)
- [0007 — 統合性能測定と回帰の判定](common/0007-performance-measurement.md)
- [0008 — Alpha の配布順と公式サイト](common/0008-alpha-site-and-installation.md)
- [0009 — ドキュメントの簡素化と作業別の共有スキル](common/0009-docs-and-skills.md)

### compiler

- [0001 — コンパイル時 DI](compiler/0001-compile-time-di.md)
- [0002 — main.nx エントリとファイル布局](compiler/0002-main-nx-entry-and-layout.md)
- [0003 — コンパイラは LLVM にリンクしない](compiler/0003-compiler-no-llvm-link.md)
- [0004 — 意味解析は naxus-syntax](compiler/0004-semantics-in-naxus-syntax.md)
- [0005 — console.log の複数引数](compiler/0005-console-log-variadic.md)
- [0006 — naxus.toml（提案）](compiler/0006-naxus-toml-proposed.md)
- [0007 — 文字列型 MVP](compiler/0007-string-type-mvp.md)
- [0008 — Http.serve MVP](compiler/0008-http-serve-mvp.md)
- [0009 — インメモリ KV MVP](compiler/0009-in-memory-kv-mvp.md)
- [0010 — struct MVP（データ専用）](compiler/0010-struct-mvp.md)
- [0011 — struct メソッド仮引数（参照渡し）](compiler/0011-struct-method-params-by-ref.md)
- [0012 — std Map 検証（所有権と struct 参照）](compiler/0012-std-map-ownership-and-struct-refs.md)
- [0013 — 所有権の静的チェック MVP](compiler/0013-ownership-static-check-mvp.md)
- [0014 — Http Request/Response ハンドラ](compiler/0014-http-request-response-handler.md)
- [0015 — HTTP 表層 .nx + 床 C／Map は組み込み](compiler/0015-http-surface-map-builtin.md)
- [0016 — コンパイル時デコレータ基盤](compiler/0016-compile-time-decorators.md)
- [0017 — HTTP ルートデコレータ（Get / Controller）](compiler/0017-http-route-decorators.md)
- [0018 — int / boolean プリミティブ](compiler/0018-int-boolean-primitives.md)
- [0021 — nullable フィールド（`field?: T`）](compiler/0021-nullable-struct-fields.md)
- [0023 — JSON List/Map と DB 部分更新](compiler/0023-json-collections-and-db-updates.md)
- [0024 — PgDataSource lifecycle（compile-time DI）](compiler/0024-pg-datasource-lifecycle.md)
- [0025 — ジェネリクス単態化と路線 A ORM](compiler/0025-generics-monomorph-route-a-orm.md)
- [0026 — タプル・匿名投影・ジェネリック select（路線 A、コンパイラ一般機能）](compiler/0026-tuples-orm-projection.md)
- [0027 — 公式スタック Third-party 化（ORM + HTTP + txn、路線 A）](compiler/0027-official-stack-third-party-route-a.md)
- [0028 — DI のスコープ宣言と依存方向の静的検査](compiler/0028-di-scope-dependencies.md)
- [0029 — 同期の子 DI スコープの開閉](compiler/0029-lexical-child-di-boundaries.md)
- [0030 — 所有者と振る舞いで class・struct・object・namespace を分ける](compiler/0030-class-struct-object-namespace.md)
- [0031 — ジェネリック struct のフィールド展開と型の逆推論](compiler/0031-struct-field-expansion.md)
- [0032 — 所有値の移動とスコープ終了時の自動解放](compiler/0032-lexical-ownership-and-cleanup.md)
- [0033 — 実行時 object はヒープに置き、所有者を一つにする](compiler/0033-runtime-object.md)
- [0034 — Map と List はコピーで読み書きする](compiler/0034-map-list-copy-api.md)
- [0035 — ジェネリック object は同じ式の中だけで使う](compiler/0035-expression-generic-object.md)
- [0036 — Interceptor を App・Controller・メソッドの 3 階層で適用する](compiler/0036-interceptor-scopes.md)
- [0037 — コンパイル時定数は namespace に宣言する](compiler/0037-namespace-constants.md)
- [0038 — コンパイル時の参照とメソッド呼び出しの合成](compiler/0038-compile-time-call-composition.md)
- [0039 — メソッドのオーバーロードと型付きエラーの選択](compiler/0039-method-overloads.md)
- [0040 — ClassRef による依存の選択と転送メソッドの生成](compiler/0040-class-composition.md)
- [0041 — .nx で選択する DI 依存制約と CQRS](compiler/0041-optional-dependency-policies.md)
- [0042 — 所有権の判定と初期化途中の解放](compiler/0042-ownership-plan.md)
- [0043 — コレクションを含む値の複製と借用](compiler/0043-collection-value-copy.md)
- [0044 — 所有する戻り値と呼び出し元の返却領域](compiler/0044-owned-results.md)
- [0045 — リクエストごとの HTTP 応答の所有者](compiler/0045-http-response-lifetime.md)
- [0046 — Command の戻り値と記事更新の整合性](compiler/0046-command-results.md)
- [0047 — UTF-8 文字列の位置と字句解析](compiler/0047-string-scalar-index.md)
- [0048 — 固定幅の数値型とビット演算](compiler/0048-fixed-width-numbers.md)
- [0049 — 任意精度の decimal と明示的な丸め](compiler/0049-arbitrary-precision-decimal.md)
- [0050 — 固定長配列と読み取り専用スライス](compiler/0050-arrays-and-slices.md)
- [0051 — 通常のジェネリックメソッドと型引数の推論](compiler/0051-generic-methods-and-inference.md)
- [0052 — enum と網羅性を検査する match 文](compiler/0052-enums-and-match.md)
- [0053 — コンパイル工程の計測と LLVM IR の再現性](compiler/0053-deterministic-ir-and-timings.md)
- [0054 — UTF-8 の文字位置、部分文字列と検索](compiler/0054-utf8-string-operations.md)
- [0055 — ファイル I/O と操作ごとのハンドル所有権](compiler/0055-file-io-and-native-ownership.md)
- [0056 — 通常の DI メソッドで Interceptor が失敗から復帰する](compiler/0056-method-interceptors.md)
- [0057 — import の依存追跡と差分ビルド](compiler/0057-incremental-build.md)
- [0058 — LLVM の分割コンパイルとオブジェクト再利用](compiler/0058-split-aot.md)
- [0059 — 部分的セルフホスティング](compiler/0059-partial-self-hosting.md)
- [0060 — struct の連続格納](compiler/0060-contiguous-list-values.md)
- [0061 — ファイル解析と分割 AOT の並列実行](compiler/0061-parallel-compilation.md)
- [0062 — DI と静的呼び出しによる配置](compiler/0062-compilation-unit-partitioning.md)
- [0063 — 値型のメモリ配置とコンパイル時の問い合わせ](compiler/0063-value-layout.md)
- [0064 — 明示的な参照と生ポインタの境界](compiler/0064-lexical-references.md)
- [0065 — 最後の使用までの借用、参照返却、view](compiler/0065-nll-reference-returns-and-views.md)
- [0066 — 値ごとの確保先、同期アリーナ、固定長プール](compiler/0066-scoped-allocators.md)
- [0067 — C 関数の呼び出しと外部資源の借用](compiler/0067-c-abi.md)
- [0068 — 構造体のフィールド展開と型付き投影](compiler/0068-record-fields.md)
- [0069 — 出力の入口、到達可能性、依存制約](compiler/0069-runtime-and-entry.md)
- [0070 — 並列実行、非同期処理、イベント配信の役割分担（提案）](compiler/0070-concurrency-async-and-observables.md)
- [0071 — DI 経由の定数呼び出しと初期化の削減](compiler/0071-di-constant-folding.md)
- [0072 — スコープ付きスレッドと並列コレクション操作](compiler/0072-structured-concurrency.md)
- [0073 — 分割代入、関数型と単一スレッドの非同期処理](compiler/0073-lexical-functions-and-async.md)
- [0074 — 非同期 I/O、タイマー、キャンセルと非同期列挙](compiler/0074-async-io-and-cancellation.md)
- [0075 — イベント配信と購読の寿命](compiler/0075-reactive-subscriptions.md)
- [0076 — HTTP アプリケーションと配信](compiler/0076-web-application.md)
- [0077 — プロジェクト CLI と mise 配布](compiler/0077-mise-project-cli.md)
- [0078 — 公式パッケージの統合](compiler/0078-official-packages.md)
- [0079 — SDK の LLVM バックエンド](compiler/0079-sdk-llvm.md)
- [0080 — naxus.toml の構成と import の解決](compiler/0080-hierarchical-manifest.md)
- [0081 — アプリケーションの単体テストと外部仕様テスト](compiler/0081-application-tests.md)
- [0082 — コンパイラの責務と検査結果の共有](compiler/0082-compiler-boundaries.md)
- [0083 — C ランタイムの段階的な Naxus 化（提案）](compiler/0083-runtime-migration.md)
- [0084 — Naxus 製コンパイラの自己ビルドと標準版への移行（提案）](compiler/0084-compiler-bootstrap.md)
- [0085 — 宣言的なビルド設定とパッケージ管理](compiler/0085-build-and-packages.md)
- [0086 — モノレポ、実行ファイルの分離とリリース識別子（識別子は提案）](compiler/0086-toolchain-and-releases.md)
- [0087 — JavaScript 出力とブラウザの描画基盤（M26.1 の実装範囲、M26.2.1 の設計と後続の提案）](compiler/0087-browser-rendering.md)
- [0088 — Web とデスクトップの共通 UI IR（M26.5.2 Web 実装、Desktop は提案）](compiler/0088-common-ui-ir.md)

### lsp

- [0001 — 診断は naxus-syntax のみ](lsp/0001-diagnostics-from-naxus-syntax.md)
- [0002 — 構文ハイライト（組み込み・List/Map）](lsp/0002-syntax-highlighting-builtins.md)
- [0003 — SDK 同梱の言語サーバーと VSIX](lsp/0003-sdk-and-vsix.md)

### dbms

- [0001 — PostgreSQL 接続（libpq MVP）](dbms/0001-postgresql-libpq-connect.md)
- [0002 — リクエスト txn と `@Transactional`](dbms/0002-pg-request-transaction.md)
- [0003 — Drizzle 型クエリ（パッケージパターン）](dbms/0003-schema-catalog-query-builder.md)
- [0004 — M19.5 での libpq 直接呼び出し](dbms/0004-direct-libpq.md)
- [0005 — 非同期 PostgreSQL プール](dbms/0005-async-pool.md)
- [0006 — 主キー順の行配置と世代別の部分更新（M29.2、提案）](dbms/0006-page-snapshots.md)
- [0007 — 単一書き手による世代の一括公開と復旧（M29.3、提案）](dbms/0007-transaction-recovery.md)
- [0008 — 読み取り世代の固定と更新競合の判定（M29.4、提案）](dbms/0008-concurrent-snapshots.md)
- [0009 — 大量取込用の多段主キー索引と末尾追加（提案）](dbms/0009-bulk-index.md)
- [0010 — 末尾への追記と確定位置の公開（提案）](dbms/0010-append-publication.md)
- [0011 — 多段主キー索引での任意位置の挿入・更新・削除（提案）](dbms/0011-index-edits.md)
- [0012 — 分散した変更に向けた本文分離と索引の部分コピー（提案）](dbms/0012-split-values.md)
- [0013 — 読み取り世代を保護した旧版の自動回収と同期公開（提案）](dbms/0013-reuse.md)
