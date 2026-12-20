# M12 — enum とパターンマッチ

言語規則は [ADR 0052](../adr/compiler/0052-enums-and-match.md) にまとめた。最小の実行例は `naxus-compiler/examples/enums` にある。

## 1. 利用側で何が変わるか

### 記事検索で「指定なし」と空文字を区別する

M11 の [ArticleQueryRepository](https://github.com/naxus-lang/naxus-compiler/blob/d546ad3/examples/cqrs-strict/article-query-repository.nx) は `query.title != ""` で絞り込みを判断していた。[スキーマ](https://github.com/naxus-lang/naxus-compiler/blob/d546ad3/examples/cqrs-strict/schema.sql) は空文字のタイトルを許すため、全件検索と空文字の完全一致を別々に指定できるようにした。

```nx
// article-filter.nx
enum ArticleFilter {
  All;
  Title(string);
}
```

```nx
// list-articles.nx
import { ArticleFilter } from './article-filter.nx';

struct ListArticles { filter: ArticleFilter; }
```

```nx
// ArticleQueryRepository 内
list(query: ListArticles): List<Article> {
  match (query.filter) {
    .All => { return this.all(); }
    .Title(title) => { return this.byTitle(title); }
  }
}
```

| QueryBus に渡す値 | 実行する処理 |
|---|---|
| `new ListArticles { filter: ArticleFilter.All }` | 既存の全件取得。HTTP の一覧はこれを使う |
| `new ListArticles { filter: ArticleFilter.Title("") }` | 空文字のタイトルだけを取得 |
| `new ListArticles { filter: ArticleFilter.Title("Naxus") }` | 指定したタイトルに完全一致する記事だけを取得 |

`all()` には既存の型付き投影を、`byTitle()` には既存の `whereEqual` と `decodeRows<Article>` を移した。SQL の値のバインドを維持する。将来 `Author(string);` を加えると、既存の match に `.Author` がないことをコンパイル時に診断できる。新しい HTTP パラメータや DB 列の追加は不要である。

### トークン種別の誤記を検出する

M11 の [compiler-mini](https://github.com/naxus-lang/naxus-compiler/tree/d546ad3/examples/compiler-mini) の字句解析器と構文解析器は、`"identifier"` や `"integer"` を文字列で受け渡していた。

```nx
// token-kind.nx
enum TokenKind {
  Let;
  Identifier;
  Equal;
  Integer;
  Plus;
  Semicolon;
  Eof;
}
```

`Token.kind` と `Parser.expect` の引数を `TokenKind` に変更した。`this.expect(tokens, 1, TokenKind.Identifier)` と書ける。誤記した `TokenKind.Identifer` は実行前に拒否する。字句の原文と `u64` の位置はそのまま保持し、余分な Token 全体のコピーを避ける。

## 2. 実装上の境界

- 型名は直接 import したファイル内で解決する。既存の `match(enum: int): int { return enum; }` や、型名と同じ名前のローカル変数を引き続き使える。
- 値を持たない enum は整数タグだけで表す。同じ enum の値同士では `==` と `!=` を使える。整数との比較や順序比較はできない。
- 値を持つ enum はタグと最大の選択肢が入る領域を持つ。初期化が終わるまでタグは 0 とし、途中で throw された場合に未初期化の値を解放しない。コピーと破棄では使用中の選択肢だけを処理する。
- `match` の対象を一度だけ評価し、LLVM の `switch` で分岐する。対象は消費しない。分岐で借用した struct を所有値として持ち出せない。全ての分岐が return または throw で終了する場合は、後続の return を省略できる。
- `Box<TokenKind>` や enum を引数に取るジェネリックメソッドを使える。コレクションには `List<Token>` のように enum を含む struct を格納する。enum を直接格納する List・Map、enum 自体の JSON 変換は初版の対象外。

## 3. 検証結果

`naxus-compiler` で以下のタスクを実行する。共通診断の検証は [LSP の診断方針](../adr/lsp/0001-diagnostics-from-naxus-syntax.md) に従う。

| 検証 | 確認内容 |
|---|---|
| `mise run aot-enums` | アリーナ・スタックの両方で `-O0` と `-O2` を実行。入れ子の match、固定長配列や List を含む struct、分岐内だけで呼ぶジェネリックな JSON 復号、初期化中と分岐中の throw を確認。AddressSanitizer の検出なし、追跡対象の未解放数ゼロ |
| `mise run aot-compiler-mini` と `mise run aot-generic-methods` | 通常出力は `x = 1 + 2`。構文エラー位置 12、字句エラー位置 10 と具体型ごとの生成数を維持 |
| `mise run aot-pg-isolated` | 一時 PostgreSQL に空文字と Naxus の 2 件を投入。QueryBus で全件、空文字、Naxus、該当なしの ID 集合がそれぞれ `{1, 2}`、`{1}`、`{2}`、`{}` と一致。HTTP・CLI の rollback も成功 |
| `mise run check-determinism` | 網羅漏れのある同じ入力に対し、計測の有無を問わず check と compile が同じ位置と不足名を返し、IR は生成されない |
| コンパイラと LSP の Rust テスト | コンストラクタの型、網羅漏れ、重複、未知の選択肢、分岐後の所有権、戻り型を検査。日本語を含む行で UTF-16 の診断位置も検証 |
