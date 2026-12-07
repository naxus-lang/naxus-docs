# 文字列型 MVP

Status: Accepted

repos:

- naxus-compiler#ef66594

**`string`** をプリミティブ型として追加する。MVP の範囲は **文字列リテラル・`let` ローカル・メソッドの `return`・`this.フィールド` 経由の依存メソッド呼び出し**まで。`+` による連結・`constructor` の `string` 注入・`console.log` の string 引数は後続。

**ランタイム**: IR 上の値は `ptr`（`%Naxus.String = type { ptr, i64 }` を指す）。リテラルはモジュール内グローバルに配置し、プロセス終了まで有効（リーク可）。C 側は [`runtime/naxus_rt.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_rt.c) の `NaxusString` / `naxus_print_string`。

**エントリ `App.run()`**: 戻り型は `double` または `string`（メソッド本体の `return` から推論し、混在はエラー）。`string` のとき `__naxus_user_main` 内で `naxus_print_string` し、プロセス終了コードは **0**（従来の `double` → exit code 変換は `double` のみ）。