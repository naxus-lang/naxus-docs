# ファイル I/O と操作ごとのハンドル所有権

Status: Accepted

repos:

- naxus-compiler#f74e311
- naxus-lsp#d002a81

[M14 の使用例と検証結果](../../packages/io.md)

## 背景

[共通の open / close 方針](../common/0004-io-stream-open-close.md) では、アプリで共有する接続を DI のライフサイクルで開閉する。ファイルは同じメソッド内で複数開き、それぞれ異なる位置から読み、個別に閉じる必要がある。読み取り位置や変換途中のバイト列を共有サービスに置くと、別の操作が状態を上書きする。

## 決定

### 所有者と寿命

- `stdlib/io` の `Files` は状態を持たない DI 用 class とする。開いたストリームは操作ごとの非ジェネリックな `object` とし、[所有者を一つにする規則](0033-runtime-object.md) に従う。アプリ全体で開くリソースには従来の `@Lifecycle()` を使える。
- 外部資源の取得・借用・破棄を検査する汎用の仕組みを追加する。型付きの `NativeHandle<T>` を採用し、ファイルの型名、関数名、`close` というメソッド名にコンパイラを依存させない。既存の class の `native` 規則は変更しない。
- 取得したハンドルは [所有権の計画](0042-ownership-plan.md) に登録する。通常終了、早期 return、throw、初期化途中の失敗で、取得済みの資源だけを逆順に一度ずつ解放する。移動元は破棄しない。自動破棄用の関数は戻り値を持たず、失敗処理中の例外を上書きしない。
- 明示的な `close()` は残った書き込みと OS のクローズ結果を確認する。成功・失敗のどちらでも以後は閉じた状態とし、二度目の close は何もしない。閉じた後の読み書きは `IoError` とする。自動破棄では、まだ開いている場合だけ OS のハンドルを閉じ、管理領域を解放する。書き込み結果を確定するには明示的な close が必要で、`Files` の一括操作は必ず内部で行う。

### ハンドルの型と所有権

`native` のままではファイルと別の資源のポインタを引数で取り違えても検出できない。型の違いを通常の引数照合に使えるよう、`NativeHandle<T>` を組み込み型とする。`@NativeResource` の定義は `.nx` に置き、`describe()` で `resource: "native"` を宣言した独自デコレータにも同じ仕組みを適用する。

`*-ffi.nx` の中で資源の種類と破棄方法を宣言する。`File` は型名だけを持ち、値や DI インスタンスを生成しない。

```nx
// file-ffi.nx
import { NativeResource } from 'stdlib/io/native-resource';

@NativeResource("nx_file_release")
extern type File;

extern function nx_file_open(path: string): NativeHandle<File>;
extern function nx_file_size(file: NativeHandle<File>): int;
extern function nx_file_close(file: NativeHandle<File>): int;
extern function nx_file_release(file: NativeHandle<File>): void;
```

```nx
// file-reader.nx
import { File, nx_file_size } from './file-ffi.nx';

object FileReader {
  private handle: NativeHandle<File>;

  size(): int { return nx_file_size(this.handle); }
}
```

- `NativeHandle<T>` はコンパイラが所有権を検査する不透明な型とする。T は解決済みの資源宣言を指す。文字列としての型名だけでは一致させない。追加のラッパー用ヒープ領域、実行時の型タグ、参照カウントは不要。OS ハンドルと開閉状態を保持する C 側の管理領域は別途必要になる。
- `NativeHandle<T>` を返す extern は呼び出すたびに新しい所有権を渡す。初版は `new FileReader { handle: nx_file_open(path) }` のように、対応する private フィールドの初期化で直接受け取る。object を移動すると所有権も移る。ハンドル単体の複製、再代入、外部への返却、コンテナへの格納、`native` や別の T との相互変換を拒否する。
- 同じ T を受け取る通常の extern には同期呼び出しの間だけ貸す。指定された破棄関数だけが所有権を消費する。破棄関数は同じ FFI ファイルで `(NativeHandle<T>): void` として一意に解決し、利用者からの直接呼び出しは拒否する。取得関数の別名返却や、借りた値の保存・解放を C が行わないことは FFI 実装側の契約とする。
- `nx_file_close` は OS ハンドルを閉じて結果を返す。管理領域は引き続き有効であり、`nx_file_release` が未クローズ時の後始末と管理領域の解放を担う。型だけでは同じ T の別インスタンス、開閉状態、読み書き権限までは区別できない。異なる権限を静的に区別する必要があれば、資源型を分ける。
- Reader と Writer で同じファイル位置を使う場合、所有者を一つに保ち、その object に読み書きの両方を定義するか、メソッドの引数として借りる。二つの object が同じハンドルを長期保持する共有所有は M14 に含めない。

### データ、EOF、失敗

- 同期 I/O から開始する。テキストは [UTF-8 の string](0054-utf8-string-operations.md)、バイナリは [Array と Slice](0050-arrays-and-slices.md) を用いる。読み取り結果は有効長付きの所有ブロック、書き込み引数は呼び出し中だけ借りる `Slice<u8>` とする。汎用の可変スライスやポインタ構文は追加しない。
- EOF は通常の制御フローとして [enum と match](0052-enums-and-match.md) で扱う。短い読み取り、空行、空ファイル、失敗を区別する。書き込みは全バイトが処理されるまで続け、進捗がない場合は失敗にする。
- 失敗は `throw new IoError { ... }` とし、操作、パス、分類、OS コードを持つ。既存の `error(e: IoError)` で処理できる。エラー状態は操作ごとに保存し、グローバルな直前エラーに依存しない。ファイル操作と DB トランザクションの原子性は保証しない。
- 既定のテキスト入出力は UTF-8。UTF-16LE・UTF-16BE・CP932 は明示指定する。ファイルとメモリ上の変換は同じ文字コード処理を使う。バイナリ I/O、UTF-8、追加の文字コードごとの実装を独立して選び、外部依存の指定は SDK の各実装が持つ。現在の macOS では追加の変換に iconv を使う。不正または表現できないデータはエラーとする。[M13 の文字列走査](0054-utf8-string-operations.md) で採用した置換処理を、ファイルの復号時には暗黙に行わない。

### C 関数との受け渡し

- `NativeHandle<T>` は 1 個の `ptr` に消去する。取得関数は操作の成否を調べられる有効な管理領域を返す。null は初期化途中の未取得状態を表す。
- ハンドルを借りる extern が返す `string` は長さ付きの借用ビューとし、次の引数評価や close の前に所有文字列へ複製する。
- `Slice<u8>` 引数は読み取り専用の先頭ポインタと `i64` の長さに分ける。`Array<u8, N>` の戻り値は呼び出し側でゼロ初期化し、C 関数の先頭に出力先ポインタと `i64` の容量を渡す。C 関数は `void` を返す。入出力領域の保持は禁止する。
- `Files.writeText` と `Files.openWrite` は排他的に作成する。`FileWriter.writeLine` は UTF-8 に LF を付けて順次出力する。`Files.replaceText` は変換後、同じディレクトリの一時ファイルへの書き込みと close が成功してから rename する。ファイル属性の継承と電源断時の永続性は保証しない。

### 互換性と適用範囲

`naxus check`、`compile`、LSP はファイル API の型と所有権だけを検査する。利用者のプログラムが指定したファイルを開くのは生成プログラムの実行時に限る。標準ライブラリを使わないプログラムに I/O ランタイムや文字コード変換ライブラリのリンクを要求しない。

M14 の extern 拡張は資源の所有規約とバイト列の同期受け渡しに限定する。一般の構造体 ABI は M19、差分ビルドは M14.5 で扱う。
