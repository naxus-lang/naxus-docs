# M22 引き継ぎ — async / await・Future・Task

Naxus の開発を継続します。naxus-ecosystem スキルを使用してください。**最初の回答ではコード・文書・DB を変更せず、現状調査、設計の選択肢、推奨案と理由、段階別の実装計画、検証方法を提示してください。** 設計を議論し、合意してから実装します。回答は丁寧な日本語でお願いします。

## 開始時点

M21〜M21.6 は実装・検証・コミット・プッシュ済みです。M22 は未実装です。3 リポジトリは /Users/motora/Projects/naxus-lang 配下に並んでいます。

| リポジトリ | M21 完了時の main |
|---|---|
| naxus-compiler | 144049f |
| naxus-lsp | 91472de |
| naxus-docs | 387ff2f（この引き継ぎを作成する前の版） |

各リポジトリの AGENTS.md、README.md、git status -sb、git log -1 --oneline を確認し、既存の変更を保持してください。docs の [用語集](GLOSSARY.md)、[M21 の検証](compiler-next.md#m21-の検証)、[ロードマップ](compiler-next.md#今後の計画m21m24)、[構文の方針](../adr/common/0006-language-design-principles.md)、[性能測定](../adr/common/0007-performance-measurement.md)、[非同期処理の提案](../adr/compiler/0070-concurrency-async-and-observables.md)、[M21 の決定](../adr/compiler/0072-structured-concurrency.md) を読んでください。関連する compiler ADR は 0028、0032、0042、0056、0064〜0067、0069 です。

## ロードマップ上の方針

- M22 は async / await、単一の非同期結果 Future<T>、実行管理を担う Task を扱います。同じ用途の Promise<T> は追加しません。単一スレッドでも動作し、CPU 並列化には M21 を活用します。
- M22.5 で非同期 I/O、AsyncStream、タイマー、キャンセルを扱います。中断した処理の破棄やリソースの寿命は M22 から設計してください。
- M23〜M23.5 で Observable、Subscription、Subject、演算子、DI・Lifecycle 連携、M24 で HTTP、WebSocket、SSE、DB 接続プールを扱います。
- TypeScript に近い読み書きやすさを優先します。Rust の所有権や安全性など有益な点を取り入れ、利用者に必要な注釈や低レベル操作を減らしてください。既存の暗黙借用とコンパイル時 DI を維持してください。

## 調査の起点

compiler の crates/naxus-syntax/src/ の ast、parse/parser.rs、sem の check、ownership、references、liveness、di、effects、parallel を確認してください。生成側は src/codegen.rs、src/codegen/ の entry、cleanup、scopes、parallel、output、units、runtime/naxus_threads.c、scripts/split_build.py、scripts/standalone.py が起点です。LSP は naxus-syntax を共有します。

M21 の Thread.scope は子を必ず回収します。spawn は読み取り、spawnMut は排他借用、spawnOwned は移動を表します。Atomic は単独利用可能です。Mutex.withLock、ThreadPool、parallelMap 等、Parallel.invoke、容量付き Channel<int> は同期 API です。Channel の待機はブロッキングです。アロー関数は対象 API に限定され、子への this、DI Provider、任意のメソッド、FFI の共有には制限があります。既存の HTTP、KV、PG 接続やホスト入口の同時利用を安全と仮定しないでください。

## 最初に議論すること

1. TypeScript / JavaScript、C#、Rust、Go を一次資料で比較し、同じ処理の短いコード例を示してください。Naxus では逐次 await、独立した処理の同時進行、失敗、借用違反の例を示してください。利用者が普段書く量を重視します。
2. async メソッドの戻り型と推論、呼び出し時に開始する方式と最初に駆動したときに開始する方式、Future の所有権、一度だけの結果取得、未 await・二重 await、Task の起動と回収、同期入口からの呼び出しを比較してください。これらの詳細は未決定です。
3. 単一スレッドで複数の処理を進める方法を提案してください。中断・再開の状態機械、保留中の処理を起こす仕組み、即時完了時の確保省略、M21 の ThreadPool との境界を示してください。M22.5 の実 I/O 導入前にも、実際に中断・再開するテストを用意してください。
4. await 前後で生存する値、移動、暗黙借用、Ref・MutRef、Slice・view、Arena・Frame・Pool、NativeHandle、FFI、Mutex 保持中の待機を整理してください。中断中の移動で参照が無効になる場合や、別スレッドに再開先を移す場合の安全性も検討してください。
5. this、DI Provider、Interceptor、Lifecycle.close、トランザクションと中断中の処理の寿命を整理してください。正常終了、throw、早期 return、未完了のまま破棄、複数の失敗で誰が何を解放するか示してください。NoHeap・NoOs・NoRuntime、runtime none、no-extern、ベアメタル対応も個別に判定してください。
6. 最後に合意が必要な項目を優先順に少数に絞り、それぞれ推奨案を付けてください。M22 と後続段階の境界を明示してください。

## 合意後の検証と作業ルール

- **非同期処理を使わないプログラムの性能を最優先**します。追加の常駐スケジューラ、スレッド、ロック、確保、ランタイム依存を避けてください。M21 では既存 40 例の IR が変更前と完全一致しました。M22 の比較元は compiler 144049f です。
- compiler 内の benchmarks/ は将来の別リポジトリ分離を想定しています。mise run perf-compare -- 144049f --sizes 100 --runs 11、mise run perf-threads、必要に応じて mise run perf-languages -- --languages naxus --sizes 50000 --runs 3 --warmups 0 を利用してください。初回・差分コンパイル、リンク、実行ファイル完成まで、起動時間、反復実行、RSS、スタック、確保量、バイナリサイズを分けます。Article と compiler-mini も比較対象です。
- 非同期固有の測定は即時完了、中断・再開、多数の待機、失敗・破棄を分け、完了数や結果も検算してください。compiler・LSP、既存 44 例、差分・分割・ThinLTO、所有権、アロケータ、FFI、check-m20、check-m21 を回帰検証してください。Linux・実機・QEMU の確認範囲を区別してください。
- DB の実行検証は mise run aot-pg-isolated のみです。既存 DB を変更せず、不要な cargo clean は行わないでください。実装と同じセットで ADR、用語集、ロードマップ、README、LSP を同期してください。M22 のコミット・プッシュは別途指示を受けてください。
