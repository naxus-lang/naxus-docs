# 字句解析

共有解析器の `lex/lexer.rs` が字句を生成します。文字位置と UTF-8 バイト位置を区別します。部分パーサーとの照合では EOF までの字句列と[構文木](parser.md)を別々に比較します。

[ADR 0004](../adr/compiler/0004-semantics-in-naxus-syntax.md) · [ADR 0054](../adr/compiler/0054-utf8-string-operations.md)
