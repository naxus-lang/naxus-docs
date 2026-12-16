# GLOSSARY

naxus エコシステムの用語（実装詳細・ファイルパスは書かない）。

## string

UTF-8 で表現する文字列。文字位置は Unicode スカラー値の個数で数える。複数のスカラー値が一つの書記素として表示される場合もある。

## 文字位置とバイト位置

文字列の先頭から数えた Unicode スカラー値の個数と、UTF-8 のバイト数。どちらも 0 から始め、末尾を有効な境界として扱う。複数バイト文字の途中には対応する文字位置がない。

## struct

フィールドだけを持つデータ専用の型。メソッドは持たず、**DI** の対象にならない。

## メモリレイアウト

型の値が占めるバイト数と、その中で各フィールドが置かれる位置。オフセットは値の先頭からの距離を表す。

## アラインメント

値の先頭アドレスに必要な境界。例えば 8 バイト境界では、先頭アドレスが 8 の倍数になる。

## パディング

必要な境界を満たすためにフィールドの間や値の末尾に入る余白。連続する要素の先頭から次の先頭までの距離を要素間隔と呼ぶ。

## enum

名前を付けた選択肢のうち、どれか一つを表す型。選択肢ごとに値を一つ持たせることができる。

## match

**enum** の選択肢ごとに処理を分ける文。全ての選択肢を一度ずつ記述し、選択肢が持つ値を分岐内で取り出せる。

## class（DI）

**compile-time DI** が生成と寿命を管理するサービスの型。コンストラクタで別の **class** を注入し、利用側では `new` しない。

## object

コードが `new` で生成し、状態とメソッドを持つ型。**class** と異なり DI では共有せず、生成した値の所有者が寿命を管理する。フィールドは外から読めない。ジェネリックな **object** は実行時の値にせず、ファクトリの戻りを同じ式で読むときにだけ使う。

## NativeHandle<T>

外部の資源を種類ごとに区別する不透明なハンドル。`T` は資源の種類を表す。所有する **object** の移動に伴って所有権が移り、外部関数の呼び出し中だけ借用できる。

## チェーンメソッド

`return this;` で受け手自身を返す **object** のメソッド。結果は受け手の **借用** で、所有者を増やさない。

## 所有権の移動（ムーブ）

非コピー型の値を使い終えたときに破棄する責任を、新しい所有者に移すこと。移動元からはその値を使えなくなる。

## 返却領域

メソッドの結果を受け取るために呼び出し側が用意する領域。

## 深いコピー

値に含まれる文字列やコレクションも複製し、元の値と複製先のどちらも独立して使えるようにすること。

## 借用

所有者を変えずに値を一時的に使うこと。借り手は値を破棄せず、所有者の寿命を越えて使えない。

## Ref<T>・MutRef<T>

所有者が保持する値を一時的に指す参照。Ref は複数の読み手で共有できる。MutRef は同じ領域の読み書きを一つの経路に限定する。どちらも null にはならない。

## NLL（Non-Lexical Lifetimes）

参照が必要な期間を、実行経路ごとの最後の使用に基づいて決める規則。借用が終わると所有者を再び変更できる。

## view

複数の借用値と数値や真偽値をまとめて同期処理に渡す読み取り用の型。参照先を所有せず、借用元より長く保持できない。

## Ptr<T>・unsafe

Ptr は null を許容する非所有の生ポインタ。unsafe は、参照先の寿命、範囲、整列などの条件をプログラムの実装者が保証する低水準操作を記述する範囲。

## namespace

インスタンスも共有状態も持たない、処理や定数の名前空間。`Schema.table(...)` のように呼び出し、`Tables.users` のように定数を参照する。

## Interceptor

処理の開始前、正常終了時、失敗時に共通の処理を行う DI クラス。App 全体、Controller 全体、個別のルート、通常の DI クラスやそのメソッドに適用できる。

## オーバーロード

同じ型に同じ名前のメソッドを複数定義し、引数の個数や型の並びで使い分けること。

## Error

送出された任意の struct を借用して受け取る組み込み型。

## throw

現在の処理を中断し、型を持つエラー値を呼び出し元へ伝える文。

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

符号付き 64 ビット整数。`i64` と同じ型。整数リテラルは通常この型になる。

## 固定幅の数値型

`u8`、`u32`、`u64` は符号なし整数、`i32`、`i64` は符号付き整数。数字はビット幅を表す。浮動小数点数は `f32` が 32 ビット、`double` が 64 ビット。異なる型の間では [明示変換](../adr/compiler/0048-fixed-width-numbers.md) を使う。

## decimal（任意精度の十進数）

`0.1m` のように書く。加減乗算は正確な値を返す。`/` で有限小数にならない場合は `DecimalError` を送出する。丸めが必要な計算は `divide` または `round` に小数桁数と丸め方法を指定する。[演算規則](../adr/compiler/0049-arbitrary-precision-decimal.md)

## nullable（`field?: T`）

struct フィールドの **`?`**。値が無いことを **`null`** で表す（`undefined` は言語に無い）。JSON（`Json.decode`）ではキー欠損・JSON `null`・（`string?` のみ）`""` を null に正規化。余計なキーはエラー。`List?` / `Map?` は `[]` / `{}` を **空コレクション**（null ではない）— [0023](../adr/compiler/0023-json-collections-and-db-updates.md)。

## boolean（プリミティブ）

真偽値。リテラルは `true` / `false`。条件式や整数同士、`f32` 同士の比較結果に使う。

## console.log

TypeScript と同様の組み込み。クラス import とは別。引数は 1 個以上の数値または `string`。

## Http（組み込み入口）

**`Http.serve`** は組み込み（`import` 不要）。表層は `.nx` の Controller と **`HttpRequest` / `HttpResponse` struct**（DI・`handle(req)`・所有権はここ）。ソケット等の床は C runtime。ルートは **`@Get` 等のデコレータ**（定義 class がルートの意味を宣言する。クラス名だけでは効かない）または手書き `handle` のどちらか。

## compile-time decorator（コンパイル時デコレータ）

`@Name(...)` 構文で付ける静的アノテーション。コンパイル時に意味を解釈し、実行時の反射を必要としない。`@Scoped` は所有スコープを宣言するが、provider を登録しない。

## 公式スタック Third-party（路線 A）

公式の **ORM / HTTP ルート（`@Get` 等）/ `@Transactional`** は、サードパーティと同様 **`.nx` パッケージを import** して使う。`Pg`・`Table`・`Column` は **Postgres パッケージの型名**であり、コンパイラの予約語・組み込み型ではない（`Header`・`Row` に置き換えても同じ）。通常の接続は `Pg` が担い、[CQRS](../adr/dbms/0002-pg-request-transaction.md) では専用の読み取り窓口も選べる。コンパイラ core は **ジェネリクス・型検査・一般 codegen** のみ；ORM 用 catalog / `sem/pg_*` は持たない（[0025](../adr/compiler/0025-generics-monomorph-route-a-orm.md) / [0027](../adr/compiler/0027-official-stack-third-party-route-a.md)）。目標の書き方と実装順は [pg-orm-target-api.md](pg-orm-target-api.md)。

## メタデコレータ `@decorator()`

組み込み唯一の特権デコレータ。その class を**デコレータ定義**として登録する（他の `@Foo` はすべてこの定義 class を import して使う）。

## デコレータ定義 class

`@decorator()` 付き class。ctor が `@Foo(...)` の引数形の正。効果の種別や呼び出しの前後に置く処理を宣言する。stdlib の `Get` / `Controller` / `Transactional` など。

## ClassRef / MethodRef

コンパイル時に class の宣言を指す参照が **ClassRef**、宣言元とメソッドの組を指す参照が **MethodRef**。どちらも実行時のインスタンスを保持しない。

## VSA（Vertical Slice Architecture）

一つの機能に関係する処理を縦にまとめる設計。Naxus のアプリケーション構成の基本とする。

## CQRS（Command Query Responsibility Segregation）

状態を更新する Command と情報を取得する Query の責務を分ける設計。両者で異なるモデルや同一のデータベースを選べる。

## Handler / Bus

Handler はメッセージを受け取って処理するクラス。Bus はメッセージに応じて担当する Handler へ処理を委譲する窓口。

## compile-time decorator handler

デコレータ適用を集めて副作用（例: HTTP ルート表・合成 `handle`）を生成するコンパイラ登録処理。

## Array（固定長配列）

同じ型の値を決まった個数だけ連続して持つ型。要素の型と個数を `Array<T, N>` と書く。

## Slice（スライス）

配列内の連続した区間を読み取り専用で借りる型。`Slice<T>` は要素の個数が異なる区間を同じ型として扱える。

## List（組み込み）

組み込み **`List<T>`**。`T` は 数値 / `boolean` / `string` / struct。`object` は要素にできない。`add` は末尾へコピーし、`remove` は最初に等しい要素を外して真偽値を返す。`pop` は末尾を移動して返し、空なら停止する。`at` は `T?` で、負の添字は末尾から数える。`list[i]` はコピーで、範囲外は停止する。JSON `[]` は空 List。

## Map（組み込み）

組み込みコレクション。`new Map<string, V> { … }` または struct フィールド **`Map<string, V>`**（キーは string のみ）。`V` は 数値 / `boolean` / `string` / struct。`object` は値にできない。`set` はコピーして格納し、`get` と `delete` は `V?`、`map[key]` はコピーで欠けると停止する。**class import とは別**。実装は runtime（C）。後から `.nx` の std へ移さない方針。

## Json.decode

組み込み **`Json.decode<Struct>(body)`**。HTTP body 等の JSON オブジェクトを struct に正規化（全文スナップショット）。規則は [0021](../adr/compiler/0021-nullable-struct-fields.md) / [0023](../adr/compiler/0023-json-collections-and-db-updates.md)。部分更新用の **`Json.patch`** は将来。

## アロケータ

値を置くメモリを確保し、その領域をいつ再利用できるか管理する仕組み。

## Arena（動的アリーナ）

処理の終了とともにまとめて返却できる領域。フレームはその中で一回の処理にだけ有効な領域で、処理終了後に再利用できる。

## Pool（固定長プール）

同じ型の値を決まった個数まで保持し、削除した場所を再利用する領域。世代付きの ID で、同じ場所に新しく入った値と以前の値を区別する。

## arena（DI 配置）

寿命を共にする DI インスタンスをまとめて置く領域。アプリ全体の領域と、個々の子スコープの領域は別々に寿命を終える。

## naxus-syntax

パース・AST・`load_program`・DI 解析を担う共有クレート。コンパイラと LSP の境界。
