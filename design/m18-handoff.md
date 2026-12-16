# M18 引き継ぎ用プロンプト

次のセッションには「Naxus の開発を継続します」以降を渡すか、このファイルを指定してください。

---

Naxus の開発を継続します。今回は **M18（カスタムアロケータ）** の設計から始めます。最初の回答ではコードや文書を変更せず、現状調査と推奨案、実装計画を提示してください。設計に合意してから実装してください。

## 1. 最初に確認するもの

- `naxus-ecosystem` スキルを使用し、各リポジトリの AGENTS.md と README.md を読んでください。作業場所は `/Users/motora/Projects/naxus-lang/` 配下の naxus-docs、naxus-compiler、naxus-lsp です。
- 3 リポジトリで `git status -sb` と `git log -1 --oneline` を確認してください。M17.6 の公開済み基点は [naxus-compiler 4435c83](https://github.com/naxus-lang/naxus-compiler/commit/4435c83) と [naxus-lsp 0cec59e](https://github.com/naxus-lang/naxus-lsp/commit/0cec59e) です。各 main にプッシュ済みです。以後の変更や未追跡ファイルを保持してください。
- compiler の `crates/naxus-syntax/src/sem/{references,liveness}.rs`、`src/codegen/references.rs`、[view の実行例](https://github.com/naxus-lang/naxus-compiler/tree/4435c83/examples/views) と LSP の view 補完を確認してください。実装が見当たらない場合は、ブランチとコミットを確認してください。
- [ロードマップと測定値](compiler-next.md)、[用語集](GLOSSARY.md)、[性能方針](../adr/common/0005-performance-and-backends.md)、[DI スコープ](../adr/compiler/0028-di-scope-dependencies.md)、[自動解放](../adr/compiler/0032-lexical-ownership-and-cleanup.md)、[所有権計画](../adr/compiler/0042-ownership-plan.md)、[値コピー](../adr/compiler/0043-collection-value-copy.md)、[List の連続格納](../adr/compiler/0060-contiguous-list-values.md)、[配置](../adr/compiler/0063-value-layout.md)、[参照とポインタ](../adr/compiler/0064-lexical-references.md)、[NLL・参照返却・view](../adr/compiler/0065-nll-reference-returns-and-views.md) を参照してください。

## 2. 引き継ぐ設計

従来の暗黙借用を維持し、低水準の処理で `Ref<T>`、`MutRef<T>`、`&`、`&mut` を選べます。生ポインタ操作は unsafe に限定します。NLL で借用が終了しても所有者の解放時点は変わりません。返却された参照は候補となる明示的な参照引数をすべて保護します。読み取り用の view はローカル構築と同期引数に限定します。

明示的なライフタイム記法を M18 の前提にしないでください。まず所有境界、ID・範囲、世代付きハンドル、同期スコープ、借用元の推論で解決できるか検証してください。例えば compiler-mini/self は Token の開始・終了位置と AST のノード ID を使っています。別の設計で同等の安全性や性能を確保できない具体例があれば、根拠と一緒に提示してください。

## 3. M18 で調査・比較すること

以下は設計候補です。公開構文、既定方式、失敗時の挙動は未決定です。

1. compiler の `src/codegen.rs`、`src/codegen/`、`runtime/naxus_*.c`、`scripts/track-alloc.*` から確保・再確保・解放経路を調べてください。既存の DI は親と子に別のアリーナを持ち、`--di-stack` は親の配置を変更します。List、Map、文字列、object、外部資源の所有者と解放方法も整理してください。Rust 製コンパイラ自身と Naxus が生成するプログラムのメモリを区別してください。
2. 標準の確保方式、アリーナ、固定サイズプールを比較してください。アプリ層の既存コードを維持し、必要な層で選択できる設計を推奨してください。スコープ単位・値単位の選択や、コンパイル時の決定・実行時の切り替えが速度と ABI に与える影響も示してください。Rust、Zig、Go などの実例は一次資料で確認してください。
3. 生きた Ref、MutRef、Slice、view を残した reset・再利用、二重解放、解放元の取り違え、古い ID の再利用をどう防ぐか示してください。領域の一括解放時にも文字列やファイルなどの後始末を検討してください。通常終了、早期 return、throw、Interceptor、部分初期化の失敗を含めてください。
4. 確保失敗、サイズ計算のオーバーフロー、再確保失敗時の元データ、ゼロサイズ、16 バイト超の整列を扱ってください。M19 の C ABI、M19.5 の libpq 直接利用、M20 のランタイム依存削減、M21 の並行処理を妨げない境界を示してください。
5. M18 を必要に応じて分割し、各段階の完了条件と検証方法を提案してください。最初に何ができるか、既存コードへの影響、実行速度・コンパイル時間・メモリ・防げるバグを簡潔に説明し、コードの前後比較と配置図を添えてください。各案に推奨を明記し、重要な設計判断を中心に相談してください。

## 4. 実装合意後の検証と運用

- M17.6 の macOS arm64 実績は compiler 214 件成功・5 件既定除外、LSP 31 件成功、正常例 38 本、拒否例 115 件です。基準値を実装前に再確認し、同じ入力とビルド条件で比較してください。Linux・32 ビットの検証範囲は区別してください。
- compiler と LSP の Cargo テストに加え、compiler の mise.toml で `check-examples`、`check-determinism`、`check-incremental`、`check-split`、`check-thinlto`、`check-parallel`、`check-self-hosting-generated`、`check-layout-generated`、`aot-references`、`aot-ownership`、`aot-arrays`、`aot-compiler-mini`、`aot-io` を確認してください。DB 検証は `mise run aot-pg-isolated` のみとし、既存 DB は変更しないでください。
- RealWorld の記事処理、compiler-mini/self、List の大量更新と反復確保を対象に、実行時間、確保回数・バイト数、最大 RSS、解放漏れを比較してください。コンパイル時間は別に測定してください。失敗注入、ASan・UBSan、異常系のコンパイル拒否も計画してください。測定前に高速化を断定しないでください。
- 不要な cargo clean は行わないでください。設計決定後に ADR、用語集、compiler-next.md、README、共有診断と LSP を同期してください。コミット・プッシュは別途指示を受けてから行ってください。
