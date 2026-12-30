# 所有者と振る舞いで class・struct・object・namespace を分ける

Status: Accepted（`namespace` の初版の範囲は [0031](0031-struct-field-expansion.md)、実行時の `object` は [0033](0033-runtime-object.md)）

repos:

- naxus-compiler#996192c

接続を共有する `Pg` と、クエリごとに状態が変わる `PgQuery` をどちらも `class` と書くと、どちらを DI で共有してよいか宣言から読み取れない。`struct` はデータ専用のままにし、所有者とインスタンスの有無で宣言を分ける。

## 決定

- **`class`** は DI が生成・所有するサービス。利用側の `new` は不可。`App` または子スコープの入口から必要になったものだけを、そのスコープで共有する。
- **`struct`** はフィールドだけのデータ。メソッドも DI 注入も持たない。データに `this` の借用や返却の規則を持ち込まない（[0010](0010-struct-mvp.md)）。
- **`object`** はコードが `new` し、状態とメソッドを持つ。DI の注入・解決対象にしない。所有者は一つで、移動後は元の所有者から使えない。所有者の寿命が終わると所有する資源を解放し、借りた資源は解放しない。継承・循環所有・暗黙の共有所有は認めず、GC を前提としない。
- **`namespace`** はインスタンスのない処理の集合。フィールド、コンストラクタ、`this`、`new`、DI 注入はなく、`Schema.table(...)` のように呼ぶ。メソッドに `static` や `function` は書かない。通常のトップレベル `function` は導入せず、`extern function` は FFI 宣言に限る。

`@decorator()` 付きの定義とスコープ名の参照は従来どおりコンパイル時の用途で、それだけで provider は生成しない（[0016](0016-compile-time-decorators.md)、[0028](0028-di-scope-dependencies.md)）。

## 依存方向と通常引数（2026-12-30、案D-2）

画面やサービスの寿命は DI スコープが管理します。共通の操作は interface で定義し、共通の実装は明示した一つの基底 class から継承します。暗黙の共通基底では、編集済みかを調べる `clean()` のような操作を保証できません。多重継承と class・object 間の継承は認めません。object はほかの object との合成で処理を共有します。object に interface 型の値を渡すことは禁止します。独自のコンストラクタは持ちません。struct はデータ専用で class を保持せず、interface 実装も継承も行いません。

class は別の class を利用でき、object を生成・所有して呼び出せます。逆に object から class への依存は、短期の借用を含めて禁止します。寿命の証明だけでは、コードが所有する値から DI 管理の実体へ依存する経路が残るためです。フィールド、引数、戻り値、ローカル値と呼び出しについて、別名や型引数、コンテナ、interface、コールバックを通しても宣言と実体の種類で判定します。class が取得したデータを object に渡すことは許可します。

class が別の class を通常引数に渡すときは、具体型、明示した基底型、interface のいずれでも呼び出し元と同じ実体を同期呼び出しの間だけ借ります。コピーや DI の再解決は、同型の画面を複数配置したときに別の画面の状態を読む原因になります。[寿命の規則](0032-lexical-ownership-and-cleanup.md)を適用します。

### 継承と型検査

以下は採用した設計です。[実装・移行の確認状況](https://github.com/naxus-lang/naxus-docs/issues/145)は個別に記録します。

```typescript
interface Editable {
  clean(): boolean;
}

class Security extends BasePage implements Editable, Printable {
  override clean(): boolean { return super.clean(); }
  print(): void {}
}
```

interface はメソッドだけを宣言し、複数の interface を継承できます。明示的に実装した class とその派生だけが適合し、基底から継承した公開メソッドでも契約を満たせます。object と struct は実装できません。interface を引数に取れるのは class の通常メソッドだけです。constructor の引数には使えません。

Security を BasePage や Editable として渡せます。逆方向は認めません。呼び出すメソッドは実体の型で決まります。同名の要求と上書きでは引数の型・順序と戻り値が一致する必要があります。引数名の違いは許します。上書きには必ず `override` を付けます。新規のメソッドに付けるとエラーです。`protected` は基底と派生から、`private` は宣言元だけから使えます。`virtual` と抽象クラスは導入しません。

DI は各クラスの constructor から依存を集め、基底のスコープを引き継ぎます。派生での変更は認めません。依存の準備後、基底から派生へ初期化します。破棄時は通知を止め、逆順で解放します。途中失敗時は作成済みのものだけを解放します。共有サービスの寿命は所有スコープに従います。

画面の登録、画面名、HTML は継承しません。onInit と onDestroy も上書き時は override を要求します。基底の処理を呼ぶときだけ super を明示します。自動解放は常に実行します。所有者付きの購読は `subscribe(this, ...)` に限り、基底で使う this も実際の画面を指します。

## ORM への適用

列定義の集合 `ColumnDefs<Row>` とテーブル記述子 `PgTable<Name, Row>` はデータだけなので、ジェネリック `struct` で表す。このために型別名 `type` や交差型 `&` は導入しない。

`namespace Schema` が列定義からテーブル記述子を作ります。接続の管理は DI 側の責務です。列や SQL のデータだけを扱うビルダーには `object` を使えます。取引のセッションを注入する場合は [式の子スコープ](0029-lexical-child-di-boundaries.md) を使い、`class Pg` に注入した `Factory<PgQuery>` から呼び出しごとに独立した `class PgQuery` を作ります。`select` の `return this` は同じクエリの連鎖で、所有者を増やしません。クエリが `Pg` 自体を借用する旧案は撤回しました。[ORM の移行](https://github.com/naxus-lang/naxus-docs/issues/37)では `from(...).select(...).many()` の記法と取引を維持します。結果の寿命と解放は [0032](0032-lexical-ownership-and-cleanup.md) に従います。

[0025](0025-generics-monomorph-route-a-orm.md)〜[0027](0027-official-stack-third-party-route-a.md) のクエリに必要なジェネリクスは、`object` とメソッドの型引数で表す。コンパイラに ORM 固有の名前判定を追加しない。型の変換構文や借用検査の詳細はこの決定に含めない。具体例は [Postgres ORM 目標 API](../../packages/orm.md) を参照。
