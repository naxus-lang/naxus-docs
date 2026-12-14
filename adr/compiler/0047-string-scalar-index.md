# UTF-8 文字列の位置と字句解析

Status: Accepted

repos:

- naxus-compiler#951f656

## 決定

`length(): int` は Unicode スカラー値の個数、`byteLength(): int` は UTF-8 のバイト数を返す。`charAt(index: int): string` は 0 始まりで一つのスカラー値を返す。負の位置と範囲外は空文字列を返す。結合文字列の書記素単位の分割は扱わない。文字列同士の + は新しい文字列を作る。

反復中の不変の文字列引数に対しては、呼び出しごとに長さと直近の文字位置、バイト位置を記録し、前方に進むときに先頭からの再走査を避ける。逆方向のアクセスでは先頭から走査する。

## 検証

`mise run aot-strings` で複数バイトの文字と範囲外を検証する。`examples/compiler-mini` は識別子と整数を含む `let x = 1 + 2;` 形式の入力を対象とする。Lexer は EOF を含む List<Token> を返し、Parser はそれを借用して Expression を返す。字句エラーと構文エラーの位置をスカラー値単位で確認する。
