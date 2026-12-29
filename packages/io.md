# ファイルとストリーム

[ADR 0055](../adr/compiler/0055-file-io-and-native-ownership.md) で外部資源の所有権を定め、[標準ライブラリ](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/io/README.md) に同期 I/O を実装した。検証環境は macOS arm64。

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

ソースを一括で読める場合は `readText` だけで完結します。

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

### ファイルを開かずに文字コードを変換する

`@naxus/io/text-conversion` の `TextConversion` を注入します。`decode(bytes, encoding)` は一まとまりの `Slice<u8>` を所有文字列に変換します。`encode(text, encoding)` は変換済みのバイト列を所有する `EncodedText` を返します。`read()` の結果はバイナリ入力と同じ `ChunkRead` です。入力を途中で分割して個別に復号すると、文字の途中で切れた場合にエラーになります。BOM の扱いはファイルと同じです。変換失敗時は `IoError` の操作名が `decode` または `encode`、パスが空になります。

### データが不定期に届く場合

POSIX の名前付きパイプでも `openRead` と `read` を使える。接続待ちや読み取り待ちの間は呼び出し元が停止する。バッファを満たすまで待つ必要はなく、短い読み取りが続いても `.Eof` が返るまで処理する。通常ファイルの末尾では追記を待たない。

[生 PCM の例](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/io/pcm/main.nx) はチャンクの境目で分かれた 16 ビットのサンプルを組み立てる。入力側の書き込み単位や読み取り回数に依存しない。端数が最後まで残った場合は `TruncatedSample` とする。音声デバイスに直接接続する場合のフォーマット交渉、待機の中断、複数の入力の同時監視は今後の検討対象とする。

## 2. ハンドルと入出力の境界

開発 SDK の Native ビルドでは、開閉とバイナリコピーはテキスト処理を使いません。既定と明示の UTF-8 は追加の変換を使いません。実行時に指定する場合は、到達可能な呼び出しから判明した候補を残します。特定できない場合は全種類を残します。現在の macOS SDK は UTF-16LE・UTF-16BE・CP932 の各実装が libiconv を要求します。他の機能からの要求もリンク計画に残ります。

[io-ffi.nx](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/io/io-ffi.nx) に `@NativeResource("nx_io_release") extern type IoFile;` を置きます。`FileReader`、`FileWriter`、`TextReader`、`FileOperation` はそれぞれ `private handle: NativeHandle<IoFile>` を持ちます。失敗時にエラー番号から `IoFailure` を作り、操作名・パス・OS コードを付けて `IoError` を送出します。4種類の object は DI サービスを保持しません。class の利用者向けに `IoStatus` の文字コード選択とエラー分類の API を維持します。

- ハンドルは LLVM の `ptr` 1 個で表す。型タグ用の確保は発生しない。所有する object と C が管理する領域はそれぞれ別に確保する。C の管理領域にはファイル記述子、パス、エラー、必要に応じて変換用バッファや列挙結果を持つ。
- `IoError` は `operation`、`path`、`kind`、`osCode` を持つ。存在しないパス、既存の名前、権限拒否、無効なパス、閉じた状態、変換失敗、その他を区別する。OS コードがない場合は 0 とする。`error(e: IoError)` で受け取れる。
- `readText` と `openText` の既定は UTF-8。最後の引数で `TextEncoding.Utf16Le`、`Utf16Be`、`Cp932` を指定できる。行読み取りでは 4 KiB ごとに入力し、行が揃ってから検査・変換する。UTF-16 では 2 バイトの境界に揃えて LF を探す。メモリ使用量は最長行に依存する。全体読み込みは入力サイズに依存する。
- ファイル先頭で指定と一致する BOM を 1 個取り除く。UTF-16 で指定と逆の BOM は拒否する。出力には BOM を付けない。不正な UTF-8 は置換せず拒否する。テキスト中の NUL は長さ付きで保存し、パス中の NUL は OS に渡さない。
- `writeText` と `openWrite` は排他的に新規作成する。`replaceText` は変換を済ませてから同じディレクトリの一時ファイルに書き、close に成功してから rename する。失敗時は一時ファイルを回収する。`writeLine` は UTF-8 の 1 行に LF を付ける。直接書き込んだファイルには失敗時に途中までの内容が残ることがある。
- `createDirectory` は 1 階層、`list` は直下の `List<DirectoryEntry>` を UTF-8 のバイト順に返す。`.` と `..` は除き、個々のリンク先はたどらない。
