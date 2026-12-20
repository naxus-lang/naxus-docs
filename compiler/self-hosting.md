# セルフホスティング

現行 SDK の解析・検査・LLVM 出力は Rust 製です。Naxus 製の部分パーサーは自身の構文を読み取れます。自己ビルドは未達です。

## 依存先を含めた構文の照合

M25.7.0 の事前検証には [naxus-compiler の `0d71c36`](https://github.com/naxus-lang/naxus-compiler/tree/0d71c36) を使いました。macOS arm64、SDK の LLVM 20.1.8 で `doctor` と Rust 版の `check` が成功しました。品質・性能の固定基準は引き続き `v0.1.0-alpha.1`（`1991c10`）です。

[パーサーの入口](https://github.com/naxus-lang/naxus-compiler/blob/0d71c36/examples/compiler-mini/self/src/main.nx)から相対 import と `@naxus/` を一時的な調査用スクリプトで再帰的にたどり、同じファイルは一度だけ数えました。テストと `input.nx` は含みません。各ファイルを加工せず `input.nx` として個別に渡しました。現在の `graph` は DI の依存を表示するため、import 先の列挙には使っていません。

| 入力 | ファイル数 | EOF までの字句一致 | 構文木の一致 |
|---|---:|---:|---:|
| `examples/compiler-mini/self/src/` | 10 | 10 | 10 |
| `packages/@naxus/di/` | 2 | 2 | 2 |
| `packages/@naxus/io/` | 15 | 15 | 12 |
| 合計 | 27 | 27 | 24 |

字句は Debug の字句出力専用ビルド、構文木は Debug・Release の両方を Rust の `syntax-dump` と照合しました。Naxus 版の両モードで出力と終了状態は全件一致しました。未対応の 3 件も同じ位置で停止しました。

| `@naxus/io` のファイル | 失敗位置（行・列は 1 始まり） | 最初の対応と確認 |
|---|---|---|
| `byte-chunk.nx` | 1 行 36 列の `4096` | `Array<u8, 4096>` の長さを保持し、長さが違う入力を区別します。現在の型引数の処理はここで型名を期待します。 |
| `file-operation.nx` | 26 行 7 列の `}` | `new DirectoryEntry { …, }` の末尾カンマを受理します。フィールドの欠落・順序の差や、途中の二重カンマを検出します。 |
| `io-ffi.nx` | 4 行 1 列の `extern` | Rust 側の比較出力を先に拡張します。属性、外部型、複数の関数宣言、引数・戻り型と宣言順を Naxus 版と照合します。 |

`io-ffi.nx` は Rust 版のプロジェクト検査を通ります。[比較ツール](https://github.com/naxus-lang/naxus-compiler/blob/0d71c36/crates/naxus-syntax/examples/syntax_dump/mod.rs) が `unsupported: extern` を返すため、構文木の一致をまだ判定できません。Naxus 製パーサーにも `extern` の対応が必要です。3 件とも既存の言語仕様の範囲です。

## 検証する境界

既存の比較は compiler の `mise run check-self-hosting` で確認します。依存先までの全件照合とは範囲が異なります。新しい公開仕様は別途合意し、処理系と SDK が対応してから利用します。

## 自己ビルドの計画

移行中は compiler リポジトリの `compiler/` に独立した Naxus プロジェクトを置く案です。パーサーの実装元を一つに保ち、比較用の入力は固定版から復元します。

入口から未開封の import まで解決し、参照元と解決先を記録します。パッケージ単位の依存と生成物の無効化は [ADR 0085](../adr/compiler/0085-build-and-packages.md) の提案です。診断・型・宣言の情報は CLI 経由で必要な範囲を取得できるようにします。

Rust 版から Stage 1 を生成し、同じソースを独立した出力先で Stage 2、3 へビルドします。世代間の生成物と共通試験を比較します。

## 標準コンパイラへの切り替え

自己ビルド後も CLI・LSP・SDK、Debug と Release、増分・並列・分割ビルドの互換性を確認します。Alpha と直前版に対して自己ビルド、アプリのビルド、生成アプリの実行を分けて測定し、復旧手順も検証します。SDK 公開は別途判断します。

[ADR 0059](../adr/compiler/0059-partial-self-hosting.md) · [ADR 0084](../adr/compiler/0084-compiler-bootstrap.md)
