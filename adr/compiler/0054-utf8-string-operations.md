# UTF-8 の文字位置、部分文字列と検索

Status: Accepted

repos:

- naxus-compiler#3f4b557
- naxus-lsp#3d5d2e4

[M13 の使用例と計測結果](../../design/m13-utf8-strings.md)

## 背景

[ADR 0047](0047-string-scalar-index.md) で文字位置を Unicode スカラー値単位に決めた。一方、ファイルや通信で扱う位置はバイト単位になる。文字の途中で分割せずに両者を変換し、字句解析で文字列の確保を繰り返さずに済む操作を追加した。

## string の API

以下で「文字」は Unicode スカラー値を指す。位置は 0 始まりの `int` とし、既存の `length()`、`byteLength()`、`charAt(i)` は維持する。

| string のメソッド | 戻り型 | 挙動 |
|---|---|---|
| `codePointAt(i: int)` | `int` | i 番目のスカラー値を整数で返す。負の位置、末尾、範囲外は `-1` |
| `byteOffset(i: int)` | `int` | 文字位置を UTF-8 バイト位置に変換。末尾は `byteLength()`。範囲外は `-1` |
| `scalarIndex(offset: int)` | `int` | UTF-8 バイト位置を文字位置に変換。末尾は `length()`。範囲外や文字の途中は `-1` |
| `substring(start: int, end: int)` | `string` | 文字位置の半開区間 `[start, end)` を取り出した所有文字列 |
| `indexOf(needle: string)` | `int` | 最初に一致した文字位置。該当なしは `-1`、空の検索語は `0` |
| `contains(needle: string)` | `boolean` | 検索語を含むか |
| `startsWith(prefix: string)` | `boolean` | 指定の文字列から始まるか |
| `endsWith(suffix: string)` | `boolean` | 指定の文字列で終わるか |

### 境界と失敗

- 位置の問い合わせは、先読み時に終端や無効な位置を判定できるように `-1` を返す。スカラー値 U+0000 と位置 0 は有効な値として扱う。
- `substring` は `0 <= start <= end <= length()` を要求する。空区間は有効。逆順の入れ替え、末尾への丸め、負数を末尾からの位置とする解釈は行わない。
- 検査時に確定する区間違反はコンパイル時に診断する。実行時に判明した違反は [配列の区間検査](0050-arrays-and-slices.md) と同じ `BoundsError` を `code = 2` で送出し、既存の Interceptor と rollback の経路を使う。
- `substring` の結果は元の文字列から独立して返却・保存できる。`Array` と `Slice` の `slice` は引き続き借用する。文字列の借用ビューや任意のバイト範囲の切り出しは導入しない。

### 一致と符号化

- 有効な UTF-8 では大文字小文字と符号位置の列をそのまま比較する。空の検索語は全ての文字列に含まれ、先頭にも末尾にも一致する。結合文字と合成済み文字は別の列として扱う。
- 不正な UTF-8 がランタイム境界から渡った場合は、既存の `charAt` に合わせ、不正な 1 バイトにつき U+FFFD を一つ読み出す。変換するバイト位置は入力上の位置とする。検索と切り出しも同じ走査規則を使う。既存の `==` と `!=` のバイト比較は維持する。
- 書記素クラスタ、Unicode 正規化、ロケール依存の変換、正規表現は別途検討する。文字列メソッドの追加によってユーザー定義の同名メソッドを予約しない。

## 実装と検証

- 内部表現は UTF-8 のまま維持する。ファイルや外部 API で必要になる UTF-16 や CP932 の変換は M14 の検討事項とする。LSP の診断位置は引き続き UTF-16 単位に換算する。
- 先読みと切り出しで位置情報を分け、不変の文字列引数に限って同一呼び出し内で再利用する。検索や位置の問い合わせで一時文字列を確保しない。部分一致の候補はハッシュが一致した後、スカラー値を直接比較して確認する。
- `mise run aot-strings` で入力境界と例外時の解放、`mise run bench-lexer` で走査とコピー量、`mise run aot-pg-isolated` で記事の往復と rollback を検証する。
