# UTF-8 文字列

文字位置の規則は [ADR 0047](../adr/compiler/0047-string-scalar-index.md)、位置の変換と検索は [ADR 0054](../adr/compiler/0054-utf8-string-operations.md) で定めています。[文字列操作の実行例](https://github.com/naxus-lang/naxus/blob/main/compiler/examples/strings/main.nx)も参照してください。

## 目的

1. 文字位置と UTF-8 バイト位置を明示的に変換し、日本語や 4 バイト文字の途中で分割する誤りを検出する。
2. Naxus 製の字句解析器で、長い識別子を読み取るときのコピー量を入力長に比例させる。
3. RealWorld の記事で、DB から取得した UTF-8 文字列の検索と切り出しを、既存の HTTP レスポンスと保存内容を維持したまま検証する。

## 利用例

### 文字位置とバイト位置

`length(): int` は Unicode スカラー値の個数、`byteLength(): int` は UTF-8 のバイト数を返します。`charAt(i: int): string` は 0 から数えて位置 `i` のスカラー値を一つ返します。負の位置、末尾、末尾より後では空文字列を返します。空文字列に対する `charAt` の結果は常に空文字列です。

`"A日𐐀"` の `length()` は 3、`byteLength()` は 8 です。位置 3 は文字列の末尾を表します。

| 文字位置 | byteOffset | codePointAt | charAt |
|---:|---:|---:|---|
| 0 | 0 | 65 | `"A"` |
| 1 | 1 | 26085 | `"日"` |
| 2 | 4 | 66560 | `"𐐀"` |
| 3 | 8 | -1 | `""` |

`scalarIndex(4)` は 2、`scalarIndex(2)` は「日」の途中なので -1。`substring(1, 3)` は `"日𐐀"` となる。`indexOf("𐐀")` は 2 を返す。

`"é"` は `e` と結合文字 U+0301 の 2 文字で、3 バイトです。`charAt(1)` は結合文字だけを返します。正規化や書記素単位の分割は行いません。

### 自己ホスト版への移行

[開発 SDK の試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-strings.py)では、通常の Naxus コードを Native と JS に出力し、両方で同じ結果を確認します。JS でも位置はスカラー値で数えます。HTTP サービス専用の検査経路では `byteLength()` を扱えますが、`charAt(i)` の直接呼び出しには未対応です。[HTTP から呼ぶ通常メソッド](../compiler/self-hosting.md#http-から通常メソッドを呼ぶ)は Native の検査と生成を共用します。

[#32](https://github.com/naxus-lang/naxus-docs/issues/32) の修正を含まない自己ホスト版では、`byteLength()` に `missing string argument`、`charAt(i)` に `unsupported string call charAt` が出ることがあります。開発 SDK の変更は配布済み SDK には反映されません。旧版で有効な UTF-8 を扱う場合、バイト数は `s.byteOffset(s.length())` で求められます。1 文字を取り出すには、`i` が 0 以上かつ `s.length()` 未満のときだけ `s.substring(i, i + 1)` を使い、それ以外は空文字列にします。

### 字句解析

```nx
// Lexer 内の識別子の走査例
let start = i;
for (; this.isIdentifierPart(source.codePointAt(i + 1)); i = i + 1) {}
let text = source.substring(start, i + 1);
```

`isIdentifierPart` は ASCII の英数字とアンダースコアを受け付け、終端の -1 を拒否する。識別子の先頭には数字を許さない。記号、キーワード、数字列も確定後に切り出す。`Token.kind` は `TokenKind`、`Token.offset` は従来どおりスカラー値単位の `u64` とした。
