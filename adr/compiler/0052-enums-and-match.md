# enum と網羅性を検査する match 文

Status: Accepted

repos:

- naxus-compiler#f2d3b38
- naxus-lsp#7ede4e5

[M12 の使用例と検証手順](../../design/m12-enums-and-match.md)

## 目的

同じ型が取り得る状態を列挙し、状態ごとに必要な値を持たせる。例えば記事一覧の「全件」と「タイトルが空文字の記事」は異なる条件である。条件を追加したとき、処理の追加が必要な場所をコンパイラが示す。

## 言語規則

### 宣言と構築

- 1 ファイルに 1 個の名前付き enum を置く。ファイル名と import は struct と同じ規則に従う。DI の対象にはしない。
- `enum ArticleFilter { All; Title(string); }` は選択肢を 2 個持つ。各選択肢は値を 0 個または 1 個持てる。複数の項目が必要なら名前付き struct にまとめる。空の宣言と同名の選択肢はエラーとする。
- 構築は `ArticleFilter.All` と `ArticleFilter.Title("Naxus")`。型名を明示する。値を持たない選択肢の `()`、必要な値の省略、型違いは診断する。暗黙の整数変換や未指定の既定値は設けない。
- 初版で選択肢が直接持てるのは数値、boolean、string、decimal、所有可能な名前付き struct とする。struct は単態化済みの型を含む。循環する値レイアウト、借用した Slice、DI クラス、object、native、Error は許さない。
- 値を持たない選択肢だけで構成した enum はコピーでき、同じ enum 型どうしで `==` と `!=` を使える。値を持つ選択肢が一つでもある型は全体を所有値として扱い、比較は match で必要な値を取り出して行う。

### 分岐と借用

```nx
match (query.filter) {
  .All => { return this.all(); }
  .Title(title) => { return this.byTitle(title); }
}
```

- `match` は文とする。対象の式を 1 回だけ評価し、その型から `.All` などの所属を決める。各分岐は独立したブロックで、次の分岐へは流れない。別の match をブロックに書ける。
- 各選択肢をちょうど 1 回書く。網羅漏れは match の位置に不足した名前を宣言順で、重複や未知の名前はそのパターンの位置に表示する。`.Title(_)` は値を使わない場合に限って認める。全ての選択肢を一括で受ける分岐は設けない。選択肢を追加した時点で古い分岐を検出するためである。
- match は対象を消費しない。取り出した値はその分岐だけで使える。数値などはコピーでき、文字列は必要な場合に複製する。非コピー型は借用し、所有者への移動、所有フィールドへの保存、所有値としての返却を禁止する。一時値を対象にした場合は分岐の終了まで生存させる。
- 全分岐が return または throw で終われば後続の return は不要。処理が続く分岐だけで移動済みの変数を合流させる。[従来の所有権規則](0032-lexical-ownership-and-cleanup.md) に従う。

### 互換性と範囲

- `enum` は型宣言の開始位置、`match` は文頭で `(対象) {` が続く場合に認識する。既存のメソッド名や引数名を維持する。既存の [RoundingMode](0049-arbitrary-precision-decimal.md) の扱いも維持する。
- 引数、戻り値、struct フィールド、[M11 の型引数](0051-generic-methods-and-inference.md) に対応する。コレクションはまず `List<Token>` のように enum をフィールドに持つ struct の複製と解放を保証する。enum を直接要素にする List・Map は初版では診断する。
- 業務上の失敗は従来どおり struct を throw し、Interceptor の `error` で扱う。[Command の戻り値](0046-command-results.md) とトランザクションの境界は変えない。
- match 式、ガード、複数パターンの結合、入れ子の分解、ジェネリックな enum 宣言、nullable enum、再帰型、JSON・DB の自動変換、外部 ABI は後続検討とする。内部の番号を外部表現として公開しない。
