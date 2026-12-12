# GLOSSARY

naxus エコシステムの用語（実装詳細・ファイルパスは書かない）。

## struct

データ専用のユーザー定義型。フィールド（プリミティブ、`List<T>` / `Map<string,V>`、ネスト struct、`field?: T`）とリテラル・フィールド参照のみ。メソッドは持たない。DI アリーナの対象外。

## class（DI）

サービス単位の型。コンストラクタで **別クラス**を注入し、メソッドで振る舞いを書く。compile-time DI のグラフは class のみからなる。

## App

エントリ `main.nx` に置く唯一の起動クラス。`run()` がプログラムのエントリポイント。

## main.nx

常にコンパイルのエントリとなるソースファイル名。中身は `class App` のみを想定。

## provider（DI）

コンパイル時 DI が生成・所有するクラス。起動時の `App` または子スコープの入口から必要になり、所有スコープ内で共有される。

## compile-time DI

コンストラクタ引数の型に沿って、コンパイラが new 順序とグラフを静的に解決すること。

## DI スコープ

DI でインスタンスを共有する寿命の単位。スコープの**種類**（例：HTTP リクエスト）と、その**一回の境界**（例：リクエスト A）は異なる。

## import 推移閉包

`main.nx` の import を再帰的にたどって読み込む `.nx` ファイルの集合。ここに無いクラスはプログラムに含まれない。

## kebab-case / PascalCase

サービスファイル名は kebab-case（`sum-service.nx`）、クラス名は PascalCase（`SumService`）。対応はコンパイラが検証する。

## int（プリミティブ）

符号付き 64bit 整数（LLVM `i64`）。リテラルは小数点のない数値（例: `42`）。`double` とは別型で混算しない。

## nullable（`field?: T`）

struct フィールドの **`?`**。値が無いことを **`null`** で表す（`undefined` は言語に無い）。JSON（`Json.decode`）ではキー欠損・JSON `null`・（`string?` のみ）`""` を null に正規化。余計なキーはエラー。`List?` / `Map?` は `[]` / `{}` を **空コレクション**（null ではない）— [0023](../adr/compiler/0023-json-collections-and-db-updates.md)。

## boolean（プリミティブ）

真偽値。リテラルは `true` / `false`。条件式・`int` / `double` との比較結果に使う。

## console.log

TypeScript と同様の組み込み。クラス import とは別。引数は 1 個以上の `double`（同一行・スペース区切りで出力）。

## Http（組み込み入口）

**`Http.serve`** は組み込み（`import` 不要）。表層は `.nx` の Controller と **`HttpRequest` / `HttpResponse` struct**（DI・`handle(req)`・所有権はここ）。ソケット等の床は C runtime。ルートは **`@Get` 等のデコレータ**（定義は stdlib class・効果は compile-time handler）または手書き `handle` のどちらか。

## compile-time decorator（コンパイル時デコレータ）

`@Name(...)` 構文で付ける静的アノテーション。ランタイム反射は使わず、**`compile-time decorator handler`**（コンパイラ側）が意味を解釈する。`@Scoped` は所有スコープを宣言するが、provider を登録しない。

## 公式スタック Third-party（路線 A）

公式の **ORM / HTTP ルート（`@Get` 等）/ `@Transactional`** は、サードパーティと同様 **`.nx` パッケージを import** して使う。`Pg`・`Table`・`Column` は **Postgres パッケージの型名**であり、コンパイラの予約語・組み込み型ではない（`Header`・`Row` に置き換えても同じ）。**Postgres 接続**は表層で **`Pg` 1 型に集約**し、別 `Connection` 型はアプリに出さない（プールも `Pg` lifecycle；[pg-orm-target-api.md](pg-orm-target-api.md)）。コンパイラ core は **ジェネリクス・型検査・一般 codegen** のみ；ORM 用 catalog / `sem/pg_*` は持たない（[0025](../adr/compiler/0025-generics-monomorph-route-a-orm.md) / [0027](../adr/compiler/0027-official-stack-third-party-route-a.md)）。目標の書き方と実装順は [pg-orm-target-api.md](pg-orm-target-api.md)。

## メタデコレータ `@decorator()`

組み込み唯一の特権デコレータ。その class を**デコレータ定義**として登録する（他の `@Foo` はすべてこの定義 class を import して使う）。

## デコレータ定義 class

`@decorator()` 付き class。ctor が `@Foo(...)` の引数形の正。stdlib の `Get` / `Controller` など。

## compile-time decorator handler

デコレータ適用を集めて副作用（例: HTTP ルート表・合成 `handle`）を生成するコンパイラ登録処理。未定義の handler は warning（効果なし）。

## List（組み込み）

struct フィールド向けの組み込み **`List<T>`**（MVP: `T` はプリミティブまたは struct）。式での生成 API は未整備。JSON `[]` は空 List。

## Map（組み込み）

TypeScript の **`Map`** と同様の組み込みコレクション。`new Map<K,V> { … }` または struct フィールド **`Map<string,V>`**（キーは string のみ）。**class import とは別**。実装は runtime（C）。後から `.nx` の std へ移さない方針。

## Json.decode

組み込み **`Json.decode<Struct>(body)`**。HTTP body 等の JSON オブジェクトを struct に正規化（全文スナップショット）。規則は [0021](../adr/compiler/0021-nullable-struct-fields.md) / [0023](../adr/compiler/0023-json-collections-and-db-updates.md)。部分更新用の **`Json.patch`** は将来。

## arena（DI 配置）

寿命を共にする DI インスタンスをまとめて置く領域。アプリ全体の領域と、個々の子スコープの領域は別々に寿命を終える。

## naxus-syntax

パース・AST・`load_program`・DI 解析を担う共有クレート。コンパイラと LSP の境界。