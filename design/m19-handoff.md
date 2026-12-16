# M19 引き継ぎ — C ABI の拡張

Naxus の開発を継続します。今回は **M19（C ABI の拡張）** の設計から始めます。`naxus-ecosystem` スキルを使用してください。最初の回答ではコード・文書を変更せず、現状調査、設計の選択肢と推奨理由、段階別の実装計画と完了条件を提示してください。設計に合意してから実装します。

## 最初に確認するもの

- 作業場所は `/Users/motora/Projects/naxus-lang/`。naxus-docs、naxus-compiler、naxus-lsp の AGENTS.md、README.md、`git status -sb`、`git log -1 --oneline` を確認し、既存の編集を保持してください。M18 公開時の main は compiler `9f139fb`、LSP `c57c8ef`、docs `cf76942` です。
- [ロードマップ](compiler-next.md)、[用語集](GLOSSARY.md)、[性能方針](../adr/common/0005-performance-and-backends.md)、[外部資源](../adr/compiler/0055-file-io-and-native-ownership.md)、[値の配置](../adr/compiler/0063-value-layout.md)、[参照](../adr/compiler/0064-lexical-references.md)、[借用と view](../adr/compiler/0065-nll-reference-returns-and-views.md)、[アロケータ](../adr/compiler/0066-scoped-allocators.md) を確認してください。
- compiler の `crates/naxus-syntax/src/sem/types.rs` の extern 型検査、`sem/di.rs`、`sem/layout/value.rs`、`src/codegen.rs` の宣言・呼び出し生成、`src/codegen/cleanup.rs`、`stdlib/io/io-ffi.nx` を突き合わせてください。宣言、呼び出し、戻り値、解放の各段階で現在何が通るか、小さな例で示してください。

## 設計の論点と推奨する順序

以下は議論の出発点です。構文や対応ターゲットはまだ未決定です。

1. **M19.0 — 現状と利用側の要求を照合する。** [M19.5 の計画](m19-5-handoff.md) と `runtime/naxus_pg.c` から libpq の呼び出し一覧を作り、実際のヘッダで C 型、幅、符号、NULL、所有者、借用期限、解放関数を確認してください。既存の C ラッパーが行う変換と一般の extern 呼び出しの差を示してください。特に Naxus の int は 64 ビットで、C の int と同一視できません。構造体の値渡しとは独立に必要な機能を明確にしてください。
2. **M19.1 — ポインタ経由の入出力と外部資源。** 不透明ハンドル、読み取り専用・書き込み可能な借用、出力引数、NULL、NUL 終端文字列、長さ付きバイト列、文字列ポインタの配列を比較してください。既存の NativeHandle、Ref、MutRef、Ptr、Slice、view の使える範囲を示し、同期呼び出し後に C が保持する場合を区別してください。Naxus の string、List、Arena の内部表現を公開せず、外部資源の解放元を保持する案を優先してください。
3. **M19.2 — 構造体の値渡し・返却。** ADR 0063 の `@Repr("C")` は配置の約束です。関数呼び出しは別に、ポインタ渡し、値渡し、出力引数を比較してください。小型・大型、整数と浮動小数の混在、同種浮動小数の集約、入れ子、配列、過剰整列を含め、対象別に Clang の IR と実行結果を照合してください。macOS arm64 を実測の基点にし、Linux x86_64 等で実行確認できない項目を区別してください。対応外の型やターゲットの診断を決めてください。
4. **M19.3 — 相互運用の確認。** C の小さなテスト用ライブラリで引数・返却・解放・エラーを往復検証し、libpq に必要な型を DB 接続なしで確認してください。C から Naxus への公開、コールバック、可変長引数の要否は個別に判断してください。M19.5 の DB 移行は別途設計します。

初回回答では、Naxus と C のコード例、値と所有者の図、Rust・Zig・Go の比較を一次資料とともに示してください。通常のアプリ側の書きやすさ、低水準操作の範囲、静的に拒否できる誤用を説明してください。明示的なライフタイム記法や ABI 全面公開を先に前提としないでください。

## 合意後の検証と引き継ぎ

- M18 では compiler 214 件、LSP 32 件のテストが成功しました。開始時に再確認し、両方の Cargo テスト、compiler の `check-examples`、差分・分割ビルド、`check-layout-generated`、`aot-io`、`aot-references`、`aot-ownership`、`aot-allocators` と新しい ABI の正常・拒否例を確認してください。ASan・UBSan、部分初期化、早期 return、throw、解放回数も含めてください。
- 既存アプリの再現性のある速度低下は解消してください。コンパイラのビルド、Naxus のコンパイル、生成物の実行を分けます。Article、List、compiler-mini/self と外部関数の反復呼び出しで、同一入力・最適化・リンク条件、予熱、順序を入れ替えたペア測定、確保回数・RSS を記録してください。共通の最適化は旧版にも適用して比較します。M18 の Article 約47%短縮は所有権移動が主因です。
- 不要な cargo clean は避け、DB 検証は `mise run aot-pg-isolated` に限ります。既存 DB は変更しません。ADR、用語集、README、ロードマップ、共有診断と LSP を同期し、M19.5 に渡す確定 API・未対応事項・実測ターゲットを記録してください。コミット・プッシュは別途指示を受けてください。
