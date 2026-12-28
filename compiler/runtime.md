# ランタイムの依存境界

## コンパイラとランタイムの境界

生成コードが必要とする機能と、その機能を提供する実装を区別します。例えば `startsWith` は文字列の先頭を比較する操作です。LLVM 側は `naxus_string_starts_with` を呼び、ランタイムが処理します。単一の C ファイルに複数の機能が含まれるため、ファイル単位で差し替えると無関係な処理も変わります。

| 責務 | 担当 |
|---|---|
| 文字列の意味、引数と戻り値、所有権、利用できる機能の制約 | `naxus-syntax` |
| 実行時の呼び出し、内部シンボル、引数の渡し方、戻り値の表現 | LLVM バックエンドと `runtime/` の間の内部 ABI |
| 必要な機能に対する実装の選択、依存先の解決、リンク | `rust-compiler/src/native/runtime/` |
| 実行時の処理と資源の管理 | `runtime/` の機能別実装 |

依存を調べるときは、OS とヒープを必要としない基本処理（`core`）、動的確保を使う処理（`alloc`）、ファイルや通信など OS に依存する処理に分けます。ヒープと OS の要否は個別に確認します。これは内部の分類で、[手書きの依存制約の廃止](../adr/compiler/0087-browser-rendering.md#依存制約の宣言)後も、既存の `@naxus/` の import と[ビルド全体の制約](../adr/compiler/0069-runtime-and-entry.md#出力と検査)を維持します。

一括ビルドは `rust-compiler/src/native/runtime/plan.rs` で LLVM IR の宣言と非同期命令を調べ、必要な実装とフラグを決めます。`runtime/mod.rs` が SDK 内のパスや外部ライブラリを解決します。分割ビルドの `scripts/split_build.py` は SDK だけでも動作するため、`scripts/architecture/test-runtime.py` が実際の一括・分割 IR で両経路を照合します。未知の非同期命令ではドライバーを残し、`PQ*` を直接呼ぶ場合は libpq を加えます。テスト用の curl は HTTP のテスト関数を実際に呼ぶ場合に加えます。

[ADR 0069](../adr/compiler/0069-runtime-and-entry.md) · [ADR 0083](../adr/compiler/0083-runtime-migration.md)
