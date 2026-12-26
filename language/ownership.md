# 所有権と解放

所有値の移動後は移動元を使用できません。返した所有値の解放責任は呼び出し側に移ります。通常のブロック終了と return・throw の各経路で未移動の所有値を解放します。[借用](references.md)の終了と所有者の破棄を区別します。

## 自己ホスト版でリストを所有する構造体

通常の struct の必須フィールドに `List<string>` を持たせる場合、フィールド内で新規作成するか、所有するリストを返すメソッドの呼び出しを直接指定します。例えば `new Names { items: new List<string> {} }` と `new Names { items: this.read() }` を使用できます。名前付きのリストや別のフィールドをそのまま渡すことはできません。

構造体を別のローカル変数に移せるのはメソッドの最上位です。引数として渡したときは呼び出し中の借用です。借りた側がリストに要素を追加すると呼び出し元にも反映されます。借用した構造体やそのリストを所有値として返すことはできません。リストを持つ object の所有返却も拒否します。

[自己ホスト版の使用例と対応範囲](../compiler/self-hosting.md)を参照してください。

[ADR 0032](../adr/compiler/0032-lexical-ownership-and-cleanup.md) · [ADR 0042](../adr/compiler/0042-ownership-plan.md) · [ADR 0044](../adr/compiler/0044-owned-results.md)
