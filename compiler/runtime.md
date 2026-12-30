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

## startsWith の試験移管

[親課題 #49](https://github.com/naxus-lang/naxus-docs/issues/49) で、操作ごとに標準ライブラリへ移す案 C を採用しました。[ADR 0083](../adr/compiler/0083-runtime-migration.md) は提案中です。[最初の比較 #131](https://github.com/naxus-lang/naxus-docs/issues/131) では内部バッファの配置や公開 API を変えません。

1. [UTF-8 の規則](../adr/compiler/0054-utf8-string-operations.md) を両実装で共通の期待値にします。空の接頭辞は一致し、正規化は行いません。内部の不正なバイトは 1 バイトごとに U+FFFD として扱います。ソースやコマンドライン引数の不正な UTF-8 は比較前に拒否します。
2. [標準側の試作](https://github.com/naxus-lang/naxus/blob/main/compiler/standard/text/string-prefix.nx) は範囲外で -1 を返す借用バイト読み出しを使います。ASCII が一致した位置から接頭辞を文字単位で検証します。通常の文字は同じバイト列とだけ一致します。U+FFFD の場合はもう一方も検証し、不正な 1 バイトと正しい 3 バイトの表現を区別して両方の位置を進めます。比較中に文字列を複製・移動・解放せず、呼び出し元が両方の所有権を保ちます。

| 自己ホスト版 Native の経路 | 比較方法 |
|---|---|
| 定数 | `LiteralQueries.query` がコンパイラ自身の `startsWith` を実行します。畳み込んだ後のアプリに比較関数は不要です。 |
| 通常の呼び出し、ループの外に移した読み出し | `text:starts_with` と `loopRead:text:starts_with` が同じ `naxus_string_starts_with(ptr, ptr) → i64` を要求します。どちらかが null なら 0、一致なら 1 です。 |
| SDK の選択 | `NativeReachability` で未使用メソッドを除き、`NativeSelection` が使用を記録します。アーカイブでは比較関数を別のメンバーにします。ソースだけの SDK では未使用時に `naxus_rt_native.c` を選びます。古い SDK と、個々の文字列操作の記録がない外部モジュールを含むソースリンクは従来の `naxus_rt.c` を使います。 |

最初の試験 #131 では C 実装を維持しました。[#132](text.md) の開発 SDK では、型検査を通した `StringPrefix.matches` を `naxus_string_starts_with.o` として組み込みます。検査用のエントリーを除き、借用の読み出しと ABI の引数変換をインライン展開した後、使わない関数を除きます。内部バイト読み出しと引数の受け渡しは公開 API に含めません。配布版とソースだけの構成は従来の実装を維持します。

本体のルートで [専用試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/prefix.py) を `python3 -B compiler/scripts/bootstrap/prefix.py "$SDK"` で実行できます。開発 SDK 内の実物、同じ SDK のコピーに組み込んだ従来の C 版、展開前の本体も残した試作を比較します。Debug と Release で、確保途中の失敗、未使用時のリンク、自己再帰とシンボルを検査します。

同じコマンドに `--self-build` を付けると、試作を使うコンパイラの第 2・第 3 世代の LLVM、オブジェクト、実行ファイルを照合します。コンパイラ自体の定数計算にも試作を使い、同じ 14 組を検査します。

最初の試作では、バイトの差を見つけた後に `codePointAt` で先頭から再走査し、不正入力と末尾だけ異なる多バイト文字で速度が低下しました。読み取り位置を分けて再走査を解消しました。文字列を複製せずに検証するため、内部のバイト読み出しを含む関数では、引数の借用を判定するときに調べる命令の上限を 192 から 512 に広げました。引数の書き換え、アドレスの持ち出し、通常の関数呼び出しがあれば、この借用を認めません。

#131 の試作では、特に Debug で空と先頭差に引数の受け渡しと初期化の負担が残りました。#132 では空の判定を先に行い、両方に 1 バイト以上ある場合だけ先頭を直接読みます。接頭辞の先頭が ASCII なら、先頭バイトの違いだけで不一致と判定できます。ASCII 以外では U+FFFD と不正なバイトが一致し得るため、先頭の差をマスクし、スカラー比較に進みます。

後続の文字列・List・Map・Decimal でも操作ごとに規則と所有者を固定し、同じ入力とリンク条件で差し替えて検査します。空入力や不正入力など個別の条件で繰り返し見られる低下を、ほかの入力での短縮と相殺しません。

[ADR 0069](../adr/compiler/0069-runtime-and-entry.md) · [ADR 0083](../adr/compiler/0083-runtime-migration.md)
