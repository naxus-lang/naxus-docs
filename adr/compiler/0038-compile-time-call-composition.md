# コンパイル時の参照とメソッド呼び出しの合成

Status: Accepted

repos:

- naxus-compiler#f74e311

## 目的

[0016](0016-compile-time-decorators.md) のデコレータ定義に、利用者が前後の処理を指定する手段を追加する。コンパイラが提供する操作を参照・デコレータの照会・呼び出しの配置に絞る。どの注釈に反応し、どの型のどのメソッドを呼ぶかはライブラリが決める。

## 例

次はそれぞれ別ファイルの宣言の抜粋。実行できる例は naxus-compiler の `examples/compose/main.nx` にある。

```nx
@decorator()
class UseInterceptor {
  constructor(hooks: ClassRef) {}

  compose(target: MethodRef) {
    let enter: MethodRef = this.hooks.before;
    let tags = target.getDecorators();
    if (tags.has(Label)) {
      target.before(enter, tags.get(Label).text);
    } else {
      target.before(enter, target.name);
    }
    target.after(this.hooks.after);
  }
}
```

```nx
class App {
  constructor(private logger: Logger) {}

  @UseInterceptor(Logger)
  @Label("find users")
  findAll(early: boolean) {
    console.log("body");
    if (early) {
      return "early";
    }
    return "normal";
  }
}
```

`@Label` は `constructor(text: string) {}` を持つデコレータ定義。コンパイル時に `this.hooks` は `Logger`、`target` は `App.findAll` を指す。`target.before` が呼び出し位置を決め、引数の `enter` が呼び出すメソッドを決める。たとえば `this.hooks.record` を渡すと `Logger.record` が呼ばれる。

`findAll(true)` の実行経路は次のようになる。

```nx
this.logger.before("find users");
console.log("body");
let result = "early";
this.logger.after();
return result;
```

## 参照と評価

| 操作 | 意味 |
|---|---|
| `ClassRef` | 読み込まれた class の宣言への参照。`c.name` がクラス名 |
| `MethodRef` | 宣言元とメソッドの組。`Logger.open`、`c.getMethod("open")` で取得。`m.owner` は ClassRef、`m.name` はメソッド名 |
| `c.getDecorators()` / `m.getDecorators()` | その宣言に直接付いたデコレータを記述順に返す。メソッドからクラス側を見るには `m.owner.getDecorators()` を使う |
| `tags.has(Label)` / `tags.get(Label)` | 存在の判定と 1 件の取得。`get` は 0 件または複数件ならコンパイルエラー |
| `tags.length` / `tags[i]` | 件数と 0 始まりの参照。範囲外はコンパイルエラー |
| `tag.getType()` / `tag.text` | デコレータ定義の ClassRef と、コンストラクタの仮引数名で参照する適用時の値 |
| `c.hasMethod("open")` | メソッドの有無を調べ、任意のフックを選ぶ |
| `m.error(h)` | 入口や[通常のメソッド](0056-method-interceptors.md)で失敗したときの後始末と[型ごとの変換](0039-method-overloads.md)を登録する |
| `m.before(h, ...)` | 対象メソッドの本体に入る前に h を呼ぶ |
| `m.after(h, ...)` | 対象メソッドが正常に終了するとき、呼び出し元へ戻る直前に h を呼ぶ |

- デコレータ定義のコンストラクタ引数には `ClassRef` と `MethodRef` を指定できる。たとえば `@Around(Logger.open, Logger.close)` で 2 つのメソッドを直接渡せる。参照はコンパイル時だけ有効。
- `compose(target: MethodRef)` は適用先ごとに評価する。初期値付き `let`、`if` / `else`、`==` / `!=`、表の操作と定数を使える。選択した分岐だけを評価する。`this` は現在のデコレータの適用を指す。任意の .nx 関数の実行、外部 I/O、他メソッドの書き換えは許可しない。
- 呼び出し先は対象クラスのコンストラクタに型が一致する直接の依存が 1 件必要。MethodRef の合成自体は provider を追加しない。[ClassRef の合成](0040-class-composition.md) で先に追加された依存も直接の依存に含む。フックは可変長・ジェネリックを除く通常のインスタンスメソッドで、追加引数は型が一致する `string` / `int` / `double` / `boolean` の定数。通常の合成ではフックの戻り値を破棄する。入口でのステータス判定と型付き変換は [0036](0036-interceptor-scopes.md) に従う。

## 適用順と境界

クラスに付けた規則を宣言済みの各メソッドに適用し、その内側にメソッドの規則を重ねる。同じ場所では記述順に入って逆順で抜ける。1 つの規則内では前処理同士、後処理同士の記述順を保つ。既存の `@Transactional` と併用すると、開始と終了の内側で合成した処理を呼ぶ。

正常終了時の後処理の指定は `after()` に統一する。本体の戻り式を 1 回評価して結果を保持し、後処理を経てその結果を返す。早期 `return` と `void` の末尾も対象。HTTP 応答の共有領域への書き出しは最後の後処理が終わってから行う。

通常の合成では直接呼び出しを含め、対象メソッドを呼ぶたびに処理が走る。上の例はこの規則に従う。同名の標準ライブラリ版は [0056](0056-method-interceptors.md) の `scope: "interceptor"` を指定する。`scope: "entry"` を指定したデコレータは [0036](0036-interceptor-scopes.md) の入口でだけ実行する。正常応答の差し替えやクロージャによる続行制御は扱わない。

## 検証

naxus-compiler で `mise run aot-compose` を実行する。arena と stack の両方で LLVM IR を検証し、ネイティブ実行の出力を `examples/compose/expected.stdout` と比較する。生成された `out/examples/compose/arena.ll` の `@App_findAll` で前処理と各 return の直前の後処理を確認できる。
