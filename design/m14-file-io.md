# M14 — ファイル・ストリーム・ディレクトリ I/O

[ADR 0055](../adr/compiler/0055-file-io-and-native-ownership.md) で外部資源の所有権を定め、[標準ライブラリ](https://github.com/naxus-lang/naxus-compiler/blob/main/packages/@naxus/io/README.md) に同期 I/O を実装した。検証環境は macOS arm64。

## 1. 利用側での書き方

### コンパイラの入力をファイルから読む

```nx
import { Files } from '@naxus/io/files';
import { Lexer } from '../lexer.nx';
import { Parser } from '../parser.nx';

class App {
  constructor(private files: Files, private lexer: Lexer, private parser: Parser) {}

  run() {
    let source = this.files.readText("input.nx");
    let tokens = this.lexer.tokenize(source);
    let tree = this.parser.parse(tokens);
    console.log(tree.name);
    return 0.0;
  }
}
```

固定文字列を読み込んでいた `compiler-mini` にファイル入力版の例を追加した。ソースを一括で読める場合は `readText` だけで完結する。元の例も残し、M13 の字句解析ベンチマークにディスク I/O が混ざらないようにする。

### 大きなファイルを順番に処理する

```nx
let reader = this.files.openText("articles.jsonl");
let done = false;
for (; done == false; ) {
  match (reader.readLine()) {
    .Line(text) => { this.process(text); }
    .Eof => { done = true; }
  }
}
reader.close();
```

`Line("")` は空行、`Eof` は入力の終了。LF と CRLF を取り除き、終端に改行がない最後の行も 1 回返す。最後の改行だけで余分な空行を作らない。途中の `throw` でもハンドルは自動解放する。

### バイナリを有効な長さだけ渡す

```nx
let reader = this.files.openRead("packet.bin");
let writer = this.files.openWrite("copy.bin");
let done = false;
for (; done == false; ) {
  match (reader.read()) {
    .Data(chunk) => { writer.write(chunk.data.slice(0, chunk.size)); }
    .Eof => { done = true; }
  }
}
writer.close();
reader.close();
```

各ストリームに独立した位置を持たせる。既定の書き込みは新規作成とし、既存ファイルを置き換える操作を明示する。高水準の一括操作はクローズ時のエラーまで確認してから成功を返す。

### データが不定期に届く場合

POSIX の名前付きパイプでも `openRead` と `read` を使える。接続待ちや読み取り待ちの間は呼び出し元が停止する。バッファを満たすまで待つ必要はなく、短い読み取りが続いても `.Eof` が返るまで処理する。通常ファイルの末尾では追記を待たない。

[生 PCM の例](https://github.com/naxus-lang/naxus-compiler/blob/main/examples/io/pcm/main.nx) はチャンクの境目で分かれた 16 ビットのサンプルを組み立てる。入力側の書き込み単位や読み取り回数に依存しない。端数が最後まで残った場合は `TruncatedSample` とする。音声デバイスに直接接続する場合のフォーマット交渉、待機の中断、複数の入力の同時監視は今後の検討対象とする。

## 2. ハンドルと入出力の境界

[io-ffi.nx](https://github.com/naxus-lang/naxus-compiler/blob/main/packages/@naxus/io/io-ffi.nx) に `@NativeResource("nx_io_release") extern type IoFile;` を置く。`FileReader`、`FileWriter`、`TextReader` はそれぞれ `private handle: NativeHandle<IoFile>` を持つ。`IoStatus` は共通のエラー分類と文字コードの選択を行う状態のない DI サービスである。

- ハンドルは LLVM の `ptr` 1 個で表す。型タグ用の確保は発生しない。所有する object と C が管理する領域はそれぞれ別に確保する。C の管理領域にはファイル記述子、パス、エラー、必要に応じて変換用バッファや列挙結果を持つ。
- `IoError` は `operation`、`path`、`kind`、`osCode` を持つ。存在しないパス、既存の名前、権限拒否、無効なパス、閉じた状態、変換失敗、その他を区別する。OS コードがない場合は 0 とする。`error(e: IoError)` で受け取れる。
- `readText` と `openText` の既定は UTF-8。最後の引数で `TextEncoding.Utf16Le`、`Utf16Be`、`Cp932` を指定できる。行読み取りでは 4 KiB ごとに入力し、行が揃ってから検査・変換する。UTF-16 では 2 バイトの境界に揃えて LF を探す。メモリ使用量は最長行に依存する。全体読み込みは入力サイズに依存する。
- ファイル先頭で指定と一致する BOM を 1 個取り除く。UTF-16 で指定と逆の BOM は拒否する。出力には BOM を付けない。不正な UTF-8 は置換せず拒否する。テキスト中の NUL は長さ付きで保存し、パス中の NUL は OS に渡さない。
- `writeText` と `openWrite` は排他的に新規作成する。`replaceText` は変換を済ませてから同じディレクトリの一時ファイルに書き、close に成功してから rename する。失敗時は一時ファイルを回収する。`writeLine` は UTF-8 の 1 行に LF を付ける。直接書き込んだファイルには失敗時に途中までの内容が残ることがある。
- `createDirectory` は 1 階層、`list` は直下の `List<DirectoryEntry>` を UTF-8 のバイト順に返す。`.` と `..` は除き、個々のリンク先はたどらない。

## 3. 検証結果

`naxus-compiler` のルートから実行した。`mise run aot-io` はテストごとに一時ディレクトリを作り、DI の arena / stack と `-O0` / `-O2` を組み合わせて実行する。AddressSanitizer の検出はなく、実行後の追跡対象の記述子とヒープ確保の残数はいずれもゼロだった。

| 項目 | 確認内容 |
|---|---|
| 汎用性 | ファイル以外の `Probe` を 2 個持つ object を移動し、宣言と逆順に 1 回ずつ解放した。2 個目の取得前に throw すると 1 個目だけ解放した。独自のデコレータ名でも解放規約が機能した |
| CLI と LSP | 異種ハンドルの引数、解放関数の型の不一致、直接解放、移動元の再使用を拒否した |
| 名前付きパイプ | 書き手の接続中に 1、2、251、4 バイトを順に渡し、各回の内容が出力に反映されてから次を送った。書き手を閉じた後に終了した |
| 生 PCM | 1 バイトずつ分割したデータ、4 KiB を超えるデータ、末尾が 1 バイト欠けたデータを確認した |
| [通常メソッドの復帰](../adr/compiler/0056-method-interceptors.md) | 読み込みが成功する場合、既定ファイルで復帰する場合、両方がない場合、不正な UTF-8 で代替処理を行わない場合を確認した |
| バイナリ | 0、1、4,095、4,096、4,097、4,194,337 バイトを照合した。末尾の未使用領域のゼロ初期化、空スライス、短い読み書き、中断と再開、進捗ゼロの失敗を確認した |
| テキスト | 1 バイト単位の読み込みで `記事` と `A日𐐀`、改行、空行、終端、NUL を検証した。不正な列、途切れた文字、サロゲート、BOM の矛盾を検出した |
| 失敗 | CP932 への表現不能な変換、書き込み途中、close、rename の失敗で置き換え先が維持された。2 本の独立したストリーム、二重 close、close 後の読み書き、ディレクトリ列挙途中の失敗を検証した |
| `examples/compiler-mini/file` | 既存版と同じ入力でトークンの種類・文字列・位置を照合した。構文木からの出力を確認し、構文エラー位置 12 と字句エラー位置 10 を維持した。ファイル読取エラーは終了コード 2、構文エラーは 1 とした |
| `examples/cqrs-strict/export` | 一時 PostgreSQL から QueryBus で取得した記事を CLI で 1 行ずつ出力し、JSON Lines の内容と Naxus での再読込結果の両方を検査した。ID、タイトル、本文内の改行、バージョンが一致した。既存 HTTP と rollback のテストも成功した |
| 回帰 | `aot-ownership`、`aot-arrays`、`aot-strings`、`aot-enums`、`aot-compiler-mini`、`aot-pg-isolated` が成功した。34 サンプルの LLVM 検証とデバッグ版・リリース版それぞれでの別プロセス間の IR の一致を確認した |

### バイナリコピーの生成コード

`examples/io/main.nx` の生成 IR を `xcrun clang -O2 -S -emit-llvm` で最適化した。配列を含む構造体の初期化に `llvm.memset`、複製に `llvm.memcpy` を使うことで、`FileReader_read` の定義は 15,323 行から 52 行になった。データ部分のコピーは 4,096 バイト 1 回である。`-O2 -c -fstack-usage` の静的なフレームサイズは `FileReader_read` が 4,160 バイト、`App_run` が 4,176 バイトだった。これらは実行時間やプロセス全体の最大メモリ使用量を表す値ではない。

### コンパイラと字句解析の計測

`mise run bench-compile` で予備実行後 11 回の release 版 `compile` の中央値は compiler-mini が 1,508 µs、interceptors が 1,592 µs、cqrs-strict が 8,455 µs だった。`mise run bench-lexer` では 2,048 文字の識別子で連結によるコピーが 12,321 バイト、`charAt` が 0 回で、M13 と同じだった。

## 4. 今回の範囲外

再帰削除、ファイル監視、非同期 I/O、メモリマップ、汎用可変スライス、汎用 C ABI、DB とファイルの分散トランザクションは対象外とする。依存追跡と永続キャッシュは M14.5 で扱う。
