# M21 引き継ぎ — マルチスレッド・アトミック操作

> 開始時の記録です。合意後の仕様は [ADR 0072](../adr/compiler/0072-structured-concurrency.md)、検証は [M21 の検証](compiler-next.md#m21-の検証) を参照してください。

Naxus の開発を継続します。`naxus-ecosystem` スキルを使用してください。**最初の回答ではコード・文書・DB を変更せず、現状調査、設計の選択肢、推奨案と理由、段階別の実装計画、検証方法を提示してください。** 設計について議論し、合意してから実装します。

## 開始時点

M20 後に測定基盤と DI の最適化を追加しました。M21 は設計段階です。以下を基準に、各リポジトリの最新状態も確認してください。

- naxus-compiler `bbcc113`（DI 最適化）、`27d2e22`（測定基盤）、`96431cc`（M20）
- naxus-lsp `23cc001`
- naxus-docs はこの引き継ぎを含む版（M20 時点は `27859ed`）

3 リポジトリの AGENTS.md、README.md、`git status -sb`、`git log -1 --oneline` を確認し、既存の編集を保持してください。[ロードマップ](compiler-next.md#今後の計画m21) と [用語集](GLOSSARY.md) を読み、次の ADR を参照してください。

- [構文の方針](../adr/common/0006-language-design-principles.md)、[性能測定](../adr/common/0007-performance-measurement.md)、[並行実行の提案](../adr/compiler/0070-concurrency-async-and-observables.md)、[DI 最適化](../adr/compiler/0071-di-constant-folding.md)
- [性能とバックエンド](../adr/common/0005-performance-and-backends.md)、[外部 LLVM](../adr/compiler/0003-compiler-no-llvm-link.md)、[並列コンパイル](../adr/compiler/0061-parallel-compilation.md)、[M20 の入口と依存制約](../adr/compiler/0069-runtime-and-entry.md)
- [DI スコープ](../adr/compiler/0028-di-scope-dependencies.md)、[所有と解放](../adr/compiler/0032-lexical-ownership-and-cleanup.md)、[所有権計画](../adr/compiler/0042-ownership-plan.md)、[Interceptor](../adr/compiler/0056-method-interceptors.md)
- [値の配置](../adr/compiler/0063-value-layout.md)、[明示的参照](../adr/compiler/0064-lexical-references.md)、[NLL と view](../adr/compiler/0065-nll-reference-returns-and-views.md)、[アロケータ](../adr/compiler/0066-scoped-allocators.md)、[C ABI](../adr/compiler/0067-c-abi.md)、[libpq](../adr/dbms/0004-direct-libpq.md)

## 現状調査の出発点

M21 の対象は **生成した Naxus プログラムの並行実行** です。M15 の並列パース・分割 AOT はコンパイラの処理です。ロードマップで決まっているのは共有状態、同期、終了時の解放を扱うことです。以下の構文・API・対象範囲は議論用の候補です。

- compiler の `crates/naxus-syntax/src/sem/` で check、ownership、references、liveness、di、effects、ffi、layout を確認してください。通常の暗黙借用、明示的な Ref・MutRef、最後の使用までの借用、所有値の移動と破棄がスレッド境界でどう変わるかを整理してください。
- `src/codegen.rs` と `src/codegen/` の entry、scopes、cleanup、output、units を追い、DI、Lifecycle、Interceptor、暗黙のエラー経路、関数ポインタの到達可能性、分割間の参照を確認してください。ビルド側は `scripts/split_build.py`、`scripts/standalone.py`、`mise.toml` です。
- `runtime/naxus_memory.c` の Pool は発行番号だけを relaxed のアトミック操作で更新します。空きスロットや要素の共有操作は未対応です。`runtime/naxus_kv.c` の共有リストと返却用 view、`runtime/naxus_http.c` の静的バッファと accept ループも確認してください。クラスを別々に生成しても C 側に共有状態が残り得ます。
- 通常の DI は Arena、ホスト用 `naxus_run` は逐次の反復呼び出しまで検証済みです。ベアメタルは単一 CPU の AArch64 QEMU virt です。M20 の検証は macOS arm64 で行い、Linux と実機は未検証です。[測定条件と結果](compiler-next.md#m20-の検証) を確認してください。

## 最初に議論すること

1. **実行モデル**。Rust の scoped thread と所有権移動を伴う spawn、Go の goroutine・channel・同期機構を一次資料で比較してください。短い成功例・拒否例、ビルド手順、Naxus の構文案を示してください。OS スレッド、スレッドプール、軽量タスクの初期化費用、スタック、スケジューラ、ブロッキング I/O を比較し、M21 に含める範囲を提案してください。
2. **移動・借用・共有**。子がスコープ終了前に必ず完了する方式と、所有値だけを渡す方式を比較してください。親による再使用、複数の読み取り、排他的な変更、再配置、参照の持ち出しをどう検査するか示してください。string、List、Map、struct の入れ子、view、Arena・Frame・Pool、NativeHandle、Ptr と外部関数の扱いを表にしてください。Rust の Send・Sync に相当する性質を構造から判定する案も検討してください。
3. **同期とメモリモデル**。データ競合の定義、開始・join・ロック・アトミック操作による可視性を説明してください。Mutex とガード、Atomic の対象型、load・store・fetch-add・比較交換、既定の順序と明示指定、失敗時の順序、アライメント、コピー・移動の制約を検討してください。単純なカウンタと別のデータを公開する例を分け、LLVM IR、C ABI、ターゲット別の補助ライブラリや非対応時の診断まで比較してください。
4. **DI と終了処理**。共有 Provider、ワーカー別の生成、明示的に渡した値だけを許す案を比較してください。子の開始途中の失敗、親の早期 return・throw、子の失敗、複数の失敗で、誰がいつ join、解錠、エラー伝播、逆順の破棄、Lifecycle.close を行うか示してください。親の DI 領域や借用元を先に解放しないことが重要です。
5. **既存機能との境界**。HTTP の並列化、ホストからの同時呼び出し、PG の接続管理、ベアメタルの複数 CPU 対応はそれぞれ別に範囲を判断してください。既存の接続・トランザクションや KV を無条件に共有しないでください。コンパイラに PostgreSQL 固有の規則を追加しない方針を維持します。
6. **M20 との両立**。スレッド未使用時にランタイム、ロック、確保、起動処理が増えない設計を優先してください。スレッド生成と単体のアトミック操作を分け、NoHeap・NoOs・NoRuntime、runtime none、no-extern の判定を整理してください。生成後にしか分からない依存と、check・LSP で共有できる診断を区別してください。

最初の回答の最後に、合意が必要な設計判断を優先順に少数に絞り、各項目に推奨案を付けてください。

## 合意後の検証

- 正常終了、結果の移動、競合する借用の拒否、スコープ外への参照流出、二重 join、途中失敗、解放回数を検査してください。繰り返し実行、タイムアウト、失敗注入、利用可能な環境での TSan と別ビルドの ASan・UBSan を組み合わせてください。実行試験だけでメモリ順序の正しさを結論付けないでください。
- M20 と同一入力・最適化条件で、初回と差分のコンパイル時間、リンク時間、IR・オブジェクト・実行ファイルサイズ、実行速度、RSS、スタックと確保量を測ってください。単一スレッドの回帰を先に確認し、並列時は同じ総仕事量で起動・join、競合の有無、スレッド数による変化を分けてください。RealWorld の記事機能と compiler-mini も比較対象にします。
- compiler・LSP のテスト、40 例、差分・分割・ThinLTO、所有権、アロケータ、FFI、`mise run check-m20` を回帰検証してください。最小例は -O0 と -O2 で llvm-as、nm -u、動的依存、実リンクと実行まで確認してください。Linux・実機・QEMU の検証範囲を明記してください。
- **DB の実行検証は `mise run aot-pg-isolated` のみ**です。既存 DB を変更せず、不要な cargo clean は行わないでください。合意した設計は ADR、用語集、ロードマップ、README、必要な LSP 変更と同期してください。M21 のコミット・プッシュは別途指示を受けてください。
