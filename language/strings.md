# UTF-8 文字列

言語規則は [ADR 0054](../adr/compiler/0054-utf8-string-operations.md) にまとめた。実行例は `naxus-compiler/examples/strings/main.nx` にある。

## 目的

1. 文字位置と UTF-8 バイト位置を明示的に変換し、日本語や 4 バイト文字の途中で分割する誤りを検出する。
2. Naxus 製の字句解析器で、長い識別子を読み取るときのコピー量を入力長に比例させる。
3. RealWorld の記事で、DB から取得した UTF-8 文字列の検索と切り出しを、既存の HTTP レスポンスと保存内容を維持したまま検証する。

## 利用例

### 文字位置とバイト位置

`"A日𐐀"` は 3 文字、8 バイトになる。位置 3 は文字列の末尾を表す。

| 文字位置 | byteOffset | codePointAt | charAt |
|---:|---:|---:|---|
| 0 | 0 | 65 | `"A"` |
| 1 | 1 | 26085 | `"日"` |
| 2 | 4 | 66560 | `"𐐀"` |
| 3 | 8 | -1 | `""` |

`scalarIndex(4)` は 2、`scalarIndex(2)` は「日」の途中なので -1。`substring(1, 3)` は `"日𐐀"` となる。`indexOf("𐐀")` は 2 を返す。

### 字句解析

```nx
// Lexer 内の識別子の走査例
let start = i;
for (; this.isIdentifierPart(source.codePointAt(i + 1)); i = i + 1) {}
let text = source.substring(start, i + 1);
```

`isIdentifierPart` は ASCII の英数字とアンダースコアを受け付け、終端の -1 を拒否する。識別子の先頭には数字を許さない。記号、キーワード、数字列も確定後に切り出す。`Token.kind` は `TokenKind`、`Token.offset` は従来どおりスカラー値単位の `u64` とした。
