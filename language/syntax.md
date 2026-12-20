# 構文と宣言

import の後に関数型の別名、次に宣言を置きます。定数は namespace にまとめます。位置による分解は `let [a, b] = ...`、名前による分解は `let { users, articles } = ...` です。組み込み Tuple は廃止されています。[列挙型と分岐](enums.md)も参照してください。

[ADR 0030](../adr/compiler/0030-class-struct-object-namespace.md) · [ADR 0037](../adr/compiler/0037-namespace-constants.md) · [ADR 0073](../adr/compiler/0073-lexical-functions-and-async.md)
