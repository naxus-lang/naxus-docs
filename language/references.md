# 参照と借用期間

Ref と MutRef は初期化済みの場所を借り、null を許しません。名前付き参照・Slice・view は最後に使う文まで借用元を保護します。引数に直接渡す借用は後続引数の評価から呼び出し終了まで有効です。借用中に格納先を無効化する変更はできません。

[ADR 0064](../adr/compiler/0064-lexical-references.md) · [ADR 0065](../adr/compiler/0065-nll-reference-returns-and-views.md)
