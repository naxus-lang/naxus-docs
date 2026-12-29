# 所有権と解放

所有値の移動後は移動元を使用できません。返した所有値の解放責任は呼び出し側に移ります。通常のブロック終了と return・throw の各経路で未移動の所有値を解放します。[借用](references.md)の終了と所有者の破棄を区別します。

## 自己ホスト版でリストを所有する構造体

通常の struct の必須フィールドに `List<string>` を持たせる場合、フィールド内で新規作成するか、所有するリストを返すメソッドの呼び出しを直接指定します。例えば `new Names { items: new List<string> {} }` と `new Names { items: this.read() }` を使用できます。名前付きのリストや別のフィールドをそのまま渡すことはできません。

構造体を別のローカル変数に移せるのはメソッドの最上位です。引数として渡したときは呼び出し中の借用です。借りた側がリストに要素を追加すると呼び出し元にも反映されます。借用した構造体やそのリストを所有値として返すことはできません。

## 既定値と入れ子の所有権

~~~nx
struct Settings {
  limit: int = 20;
  tags: List<string> = new List<string> { "初" };
}
~~~

`new Settings { limit: 0 }` は指定された 0 をそのまま使い、省略された tags だけを生成します。同じ式をもう一度実行すると別のリストができます。初期値にはリテラル、名前空間の文字列定数、列挙値、対応する生成式を使います。メソッドの呼び出しは生成する側に書きます。

Native では、List や子 object を持つ親 object を返すと、子の解放責任も呼び出し側へ移ります。初期化が途中で失敗した場合は、それまでに取得した資源を解放します。循環する所有関係や移動済みの親・子の再利用は拒否します。

リストを持つ struct を List に追加または代入すると、内側のリストも複製します。添字で取得した値を変更しても、元の行は変更されません。`pop()` は取り除いた行の所有権を呼び出し側に移します。struct への object の格納、object や class を要素とする List は禁止です。

## サービスが所有する object

アプリで共有するサービスや画面の class は、子 object をフィールドで生成できます。次の例では、`left` と `right` がそれぞれ専用のリストを持ちます。宣言は別のファイルに置きます。

~~~nx
object EntryBox {
  private words: List<string> = new List<string> { "one" };
  add(): void { this.words.add("more"); }
  count(): int { return this.words.length(); }
}
~~~

~~~nx
import { EntryBox } from './entry-box.nx';

class Catalog {
  private left: EntryBox = new EntryBox {};
  private right: EntryBox = new EntryBox {};
  add(): void { this.left.add(); }
  size(): int { return this.left.count(); }
  other(): int { return this.right.count(); }
}
~~~

`add()` を 1 度呼ぶと、`size()` は 2、`other()` は 1 を返します。同じサービスを共有している間は、追加した値が残ります。Native で [DI スコープ](../compiler/dependency-injection.md) を入れ子にして別の実体を作ると、内側では両方とも 1 から始まります。内側を閉じても外側のリストは残ります。

## JSON の既定値

JS の `Json.decodeStrict<T>` は、入力にないキーだけを既定値で補います。既定値のない nullable の文字列は null になり、必須項目の欠落はエラーになります。明示した null は nullable の場合だけ受け入れます。0、false、空文字、空一覧は保持します。

[自己ホスト版の使用例と対応範囲](../compiler/self-hosting.md)を参照してください。

[ADR 0032](../adr/compiler/0032-lexical-ownership-and-cleanup.md) · [ADR 0042](../adr/compiler/0042-ownership-plan.md) · [ADR 0044](../adr/compiler/0044-owned-results.md)
