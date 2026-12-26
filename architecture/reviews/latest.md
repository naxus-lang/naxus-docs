# 初回アーキテクチャレビュー　2026-12-26

**三つの実装は継続できます。** 先に揃える価値が高いのは、変更のたびに複数の実装を同時に直す必要がある契約です。特に公式パッケージの公開名と SQL の文種別は、機能を増やすほど移行対象も増えます。次にその契約を変更する時に扱うことを勧めます。全面的な再配置を前提にしません。

## 評価範囲

naxus `694b895`（M27.2 と M31.1.1 統合）、naxus-dbms `e442e96`（M29.9.4）、naxus-benchmarks `c8e308b`（M31.3 まで）、naxus-docs `225e3b2`。最初の観測には統合前の naxus `9d86742` も使いました。M27.3、M29.9.5 の未コミット実装は対象外です。各行は代表経路を追った結果で、全ファイルの精読・全機能の動作保証は含みません。

[測定条件と再現方法](../metrics.md)に従います。表の「規模」は抽出範囲のファイル数 / 物理行数です。各領域名から比較対象の一次資料と次回の検証方法を参照できます。比較は同じ責務の置き方を対象にしました。他製品の規模や速度は測定していません。

| 領域 | 規模 | 実装を追って確認した点 | 他製品との比較と次の判断 |
|---|---:|---|---|
| [共通](../domains/common.md) | 8 / 1,212 | `compiler/src/project` の Manifest と PackageGraph を CLI の `features/workspace/package-plan.nx` からも使い、欠落と循環を判定します。 | Cargo metadata のように解決結果を利用側から照合できると、個別の再解釈を減らせます。まず SDK の機能差と依存一覧を分けて確認します（COMMON-0001、0003）。 |
| [言語](../domains/language.md) | 2 / 112 | `semantic/types/integer-literal.nx` は二進・十六進の正規化で加算前に上限を調べます。十進 u64 の上限超過には既存の再現例があります。 | Go の定数処理と変換判定を手掛かりに、表記と対象型の検査を分けて同じ境界値を試します。型規則全体の測定ではありません（COMPILER-0004、LANGUAGE-0001）。 |
| [コンパイラ](../domains/compiler.md) | 285 / 30,404 | `semantic/checker` と JS エミッタは LLVM を参照しません。CLI の型別測定、JS の出力準備、診断と生成の境界では変更が波及します。 | Go の段階別の担当、Rust の共有型と問い合わせを比較しました。型の解釈は共有し、出力処理を個別に試せる形が有効です（COMPILER-0009〜0011）。 |
| [ランタイム](../domains/runtime.md) | 86 / 12,254 | 最大は `naxus_web.c` の 1,142 行です。`naxus_application.c` が JSON の項目規則を判断し、`native/linker/clang-linker.nx` が SSE と WebSocket のリンクをまとめています。 | Go の runtime と net/http の分担に照らすと、HTTP 方針と変換規則は移管候補です。未使用時の依存と機械語量を先に測ります（COMPILER-0006、RUNTIME-0002、TOOLING-0003）。 |
| [並行処理](../domains/concurrency.md) | 14 / 973 | `task-call.nx` が待機・結果取得・閉鎖を順に発行し、`naxus_tasks.c` が実行を管理します。入れ子の待機解除はこの分割だけでは確認できません。 | Go の終了通知が届く範囲と比較し、外側の失敗から内側の解除までを同期点付きで試します（CONCURRENCY-0001、0002）。 |
| [パッケージ](../domains/packages.md) | 121 / 2,465 | `source/loader.nx` に公式名と実装パスの対応があります。SQL の方針は `cqrs/pg/query-db.nx`、`semantic/application/queries.nx` と `naxus_service_pg.c` に分散しています。 | Rust の公開・再公開のように作者が外部名を決められるかが焦点です。作者側の公開宣言と公式の解決規則を合わせて検証します（PACKAGES-0004、0005、COMPILER-0005）。 |
| [Web](../domains/web.md) | 33 / 4,348 | `compiler/examples/article-app/features/article` ではルート、画面、状態、スコープ、HTML が同じ機能内にあります。SSR の識別値は HTML 側が SourceGraph に書き、JS が読みます。 | 機能ごとの配置は維持できます。Angular の破棄単位と比べて、画面の寿命と遅延応答を照合します。生成時の受け渡しは別に検証します（WEB-0003、0004）。 |
| [デスクトップ](../domains/desktop.md) | 34 / 3,778 | 都市検索は ViewPlan と Store を共有します。`desktop-graphics` は描画面・描画・GPU、`desktop-text` は配置と入力を分けて試せます。規模は比較用プログラム 4 組の値です。 | Flutter のホスト境界と比較し、再入と OS 部品の解放をホスト側で検証できる点は維持します。共通の役割追加とワーカー終了経路は別途確認が必要です（COMPILER-0002、0003）。 |
| [DBMS](../domains/dbms.md) | 36 / 4,065 | `src/sql` は文別に select、alter-table、transaction 等を分けています。`scanner.h` の列挙順が `main.nx` の分岐と失敗時の取引復帰に関係します。 | SQLite のコンパイルと実行の分離を参考に、まず境界の文種別を一元化します。VM 導入の効果は未測定です（DBMS-0004）。 |
| [ツール](../domains/tooling.md) | 57 / 6,509 | `tools/lsp/src/server/shared.rs` の SnapshotId で解析単位を識別します。`diagnostics.rs` は配信・消去時に文書版を渡しません。 | Clang の解析再利用と比較して、結果を再利用できる版の範囲が要点です。配信途中の再編集を含む試験が必要です（TOOLING-0001、0002）。 |
| [IDE](../domains/ide.md) | 設計 2 件 | `design/m30-operations.md` と `design/m30-focus-air.md` で作業コピー、実行、確認操作を照合しました。実装の評価は保留です。 | VS Code の複数ルートと文書版を基準に、同名ファイルと未保存の内容で古い実行結果を見分けられるかを検証します（IDE-0001）。 |

## コンパイラの依存と変更の集中

抽出した相対 import は 1,577 辺、未解決は 0、循環に含まれるファイルは 0 でした。静的な到達数はリンク後の大きさを表しません。

| 入口 | 到達ファイル | うち LLVM | 読み取り |
|---|---:|---:|---|
| `semantic/checker.nx` | 141 | 0 | 意味解析と生成を別々にたどれます。 |
| `driver/front-end.nx` | 214 | 2 | CLI の数値表示と Desktop のリテラル処理を経由します。 |
| `codegen/js/js-build.nx` | 48 | 35 | 出力先の決定と検査のために Native 側の ProjectBuild を参照します。 |
| `codegen/js/js-emitter.nx` | 35 | 0 | JS の生成規則自体から LLVM へは到達しません。 |

直近 20 コミットの出現回数は js-emitter が 15、js-views が 11、front-end が 10、source-graph が 8 でした。Web 開発が集中した期間です。例えばフィールド型の追加で所有権と両出力先が共に変わるのは自然です。一方、同じ型を受理した後に CLI だけが失敗する差は、型の扱いを共有する具体的な根拠になります。

## 課題と検証

- 基準 `226e22f` の active 38 件に、High の DBMS-0004 と Medium の COMPILER-0009、0010、0011、WEB-0004 を追加しました。文種別の値は固定版で一致し、識別値の不一致や診断遅延の実害は確認していません。
- COMPILER-0001、PACKAGES-0001、DESKTOP-0001〜0003 は解決条件を照合し archive へ移しました。差し引き active は 38 件です。M31.1 のワーカー終了用試験は専用の IR 変更を使うため、COMPILER-0003 はその範囲で継続します。
- 今回実行した検証は二つの SDK での layout 比較、Web と Native の保存履歴の再照合（Debug・Release）、イベント列の負例、描画集計の 15 試験、入力検査器の自動記録に対する 13 負例です。GUI・実機 IME の再操作はしていません。統合時の診断と表示試験は担当の記録を参照しました。
- 独立確認では JS 出力時の所有権検査、SQL の取引失敗中の分岐、終了後の通知と値の切断を照合しました。防御面の継続確認は既存のセキュリティ手順に従います。依存の再照合、全回帰、性能再測定、配布の再判定は今回の範囲外です。
