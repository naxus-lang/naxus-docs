# M20 引き継ぎ — ランタイム依存を最小化した出力

Naxus の開発を継続します。`naxus-ecosystem` スキルを使用してください。**最初の回答ではコード・文書・DB を変更せず、現状調査、設計の選択肢、推奨案と理由、段階別の実装計画、検証方法を提示してください。** 設計について議論し、合意してから実装します。

## 開始時点

2026-12-17 に M19・M19.5 を各 main へプッシュ済み。以下は実装と検証記録のコミットです。この引き継ぎを追加した docs のコミットはその後にあります。

- naxus-compiler `cfb2a0b`
- naxus-lsp `ea69926`
- naxus-docs `384753f`

3 リポジトリの AGENTS.md、README.md、`git status -sb`、`git log -1 --oneline` を確認し、既存の編集を保持してください。[ロードマップ](compiler-next.md)、[用語集](GLOSSARY.md)、[性能とバックエンド](../adr/common/0005-performance-and-backends.md)、[入口](../adr/compiler/0002-main-nx-entry-and-layout.md)、[LLVM との境界](../adr/compiler/0003-compiler-no-llvm-link.md)、[所有と解放](../adr/compiler/0032-lexical-ownership-and-cleanup.md)、[差分](../adr/compiler/0057-incremental-build.md)、[分割](../adr/compiler/0058-split-aot.md)、[C ABI](../adr/compiler/0067-c-abi.md)、[フィールド展開](../adr/compiler/0068-record-fields.md)、[libpq](../adr/dbms/0004-direct-libpq.md)を参照してください。

## 現状と測定の出発点

Rust 製コンパイラはテキスト LLVM IR を出力し、機械語生成とリンクは外部ツールが担当します。M20 の対象は生成プログラムの入口と依存です。コンパイラ自身の依存と区別してください。

compiler の src/codegen.rs で emit_units、emit_class_methods、emit_bootstrap_main_arena、emit_bootstrap_main_stack、emit_inits_and_run、emit_lli_exit_wrapper を追ってください。現在は App.run を呼ぶ double 戻りの __naxus_user_main と、終了コードを i32 に変換する main があります。src/codegen/entry.rs のエラー処理、cleanup.rs の解放、units.rs の分割、scripts/split_build.py、mise.toml、runtime/ の C ソースとヘッダも確認してください。

macOS arm64 で `class App { run() { return 0.0; } }` を main.nx として実測しました。どちらの IR にも declare が 149 本ありました。外部関数の宣言数と実際のリンク依存には差があります。

| DI | clang -O0 のオブジェクトの未定義シンボル | -O2 |
|---|---|---|
| 既定の Arena | _malloc、_free | なし |
| --di-stack | なし | なし |

4 条件とも Naxus の C ランタイムを渡さずに通常の clang リンクで終了コード 0。実行ファイルの otool -L には libSystem が残りました。OS の起動処理や標準ライブラリまで不要になったとは言えません。最適化でたまたま消える依存も区別してください。

M19.5 では PostgreSQL 専用 C ラッパーを撤去済みです。libpq は DB アプリで引き続き使用します。型付き取得は PGresult から直接変換しますが、JSON 互換メソッドや未使用メソッドの出力がリンクに与える影響も調べてください。[同一データでの測定](compiler-next.md#m195-の検証)では行変換が 17.019 → 2.583 ms、CLI 起動から IR 出力までが 6.988 → 12.555 ms でした。コンパイル時間の増加も追跡してください。

## 設計で決めること

1. 通常の実行ファイル、ホスト側から呼べる独立した入口、OS の起動処理や libc に依存しない出力の違いを説明してください。各案で main の有無、引数、戻り値、終了コード、メモリ確保、エラー通知、初期化・終了処理の責任を示し、M20 の範囲を提案してください。ベアメタル対応や新しい CLI 構文は未決定です。
2. 使用する機能だけランタイムをリンクする案、許可した依存だけで動く出力モードを設ける案、両者を段階的に併用する案を比較してください。Rust と Go の類似機能も一次資料で確認し、小さなコード例とビルド手順で違いを示してください。
3. IR の未使用宣言、未使用メソッド、実際の呼び出し、C オブジェクト間の参照、LLVM が生成する memcpy 等、最終実行ファイルの動的依存を分けてください。DI、Interceptor、Lifecycle、HTTP コールバック、自動解放、暗黙のエラー経路を到達可能性の判定から漏らさないでください。
4. 最小構成で未対応の機能を使った場合の診断、外部シンボルの衝突、ABI、スタック使用量の上限、差分キャッシュのキー、分割単位間の参照を検討してください。既存の通常出力を維持し、PostgreSQL 固有の知識をコンパイラに追加しない方針を優先してください。

## 合意後の検証

- 定数返却、整数演算、DI、文字列、console、List、decimal、JSON、I/O、FFI、HTTP、PG を段階的に追加し、各例の必要な依存と不要な依存を表にしてください。最小例は最適化なしでも試してください。
- llvm-as、nm -u、otool -L、実リンクと実行で検査してください。ホストから呼ぶ案なら C 側の main との重複がなく、複数回の呼び出し、途中失敗、解放が正しいことも確認してください。Linux は実行できた範囲を明記してください。
- 同じ入力・最適化条件で IR サイズ、オブジェクトと実行ファイルのサイズ、初回と差分のコンパイル時間、リンク時間、実行速度、メモリを比較してください。compiler・LSP、40 例、差分・分割、FFI、所有権と失敗注入の回帰検証も行ってください。
- DB の実行検証は `mise run aot-pg-isolated` のみです。既存 DB を変更しないでください。不要な cargo clean は行わず、ADR、用語集、ロードマップ、README、必要な LSP の変更を同期してください。M20 のコミット・プッシュは別途指示を受けてください。
