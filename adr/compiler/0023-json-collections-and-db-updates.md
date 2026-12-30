# JSON の List / Map と DB 部分更新

Status: Accepted（コレクション規則）/ DB 部分更新は **将来 API**

repos:

- naxus-compiler#9c60cd0

## List / Map の JSON 正規化（`sem/json.rs`）

struct フィールド例:

```nx
struct Row {
  tags?: List<string>;
  meta?: Map<string, string>;
}
```

| 状況 | `tags?: List<T>` | `meta?: Map<string, V>` |
|------|------------------|-------------------------|
| キー無し / JSON `null` | **null** | **null** |
| `[]` / `{}` | **空 List（要素 0）** | **空 Map（エントリ 0）** |
| 値あり | 配列を要素ごとに正規化 | オブジェクトを string キーで正規化 |

- **`[]` / `{}` を null にしない**（TypeScript の空配列・空オブジェクトに寄せる）。
- Map のキーは JSON 上 **常に string**（[0021](0021-nullable-struct-fields.md) と同じ）。
- 入れ子 `Map` / `List` を Map の値にするのは **未対応**（ADR 更新前に実装を増やさない）。

### `Json.decode` ランタイム（MVP）

| フィールド型 | ランタイム |
|--------------|------------|
| `List<string>` / `List<string>?` | `naxus_list.c` + `naxus_json_fill_list_string` |
| `Map<string, string>` / `Map<string, string>?` | `naxus_map.c` + `naxus_json_fill_map_string` |
| 入れ子 List/Map を Map の値にする | **未対応**（上表どおり） |
| `Json.decode<List<Struct>>(string)` | JSON 配列を要素 struct の所有 `List` にする。空配列は要素 0。途中の不正要素はそこまでの行と文字列を解放し、失敗を `Json.peekDecodeOk()` で示す。入力は `string` であり、extern の生バッファは呼び出し側が `string` にしてから渡す |

規則の正本は **`sem/json.rs` + テスト**。スモーク: [`examples/http/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/http)（`CreateUser.tags` / `meta`）、[`examples/json-list/`](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/json-list)、`mise run aot-http`。

## 自己ホスト開発 SDK の API ごとの契約

同じ入力でも、呼び出した API によって結果が変わります。例えば `[{"name":"a","name":"b"}]` を読むと、通常の Native の構造体リストでは `a`、HTTP の行読み取りでは `b` になります。この配列の中のオブジェクトを単体で渡すと、Native の `decodeInput` は `$duplicate`、JS の `decodeStrict` は `name` で失敗します。キーの一致はエスケープを復号して判定します。

| 実行先と API | 対応する構造と値 | 未知キーと重複 | 欠落と明示的な null | 失敗の確認 |
|---|---|---|---|---|
| 通常 Native の `decode<List<T>>` | 文字列を含む平坦な行の配列。文字列・整数・double。空配列も可 | 未知は拒否、重複は先頭 | 既定値で欠落を補う。明示的な null は拒否 | `peekDecodeOk`。途中失敗で全行を破棄。失敗値を保持できるが一覧として操作すると TypeError |
| Native HTTP の `decode<T>` | 単体の文字列・整数・double・boolean・文字列リスト・文字列 Map の各欄 | 未知は拒否、重複は先頭。Map 内は末尾 | nullable の欠落と null は区別せず受け取る。初期値があれば欠落だけを補う | `peekDecodeOk`、`$json` |
| Native の `decodeInput` | 平坦な文字列、または子の文字列・文字列リスト | 未知は無視、既知の重複を値より先に拒否 | 必須指定を初期値より優先。指定したリストの欠落だけを空配列にできる | `$json`、`$duplicate`、平坦ならキーか `$type.キー`、子ならパス |
| Native の `decodePatch` と `inputState` | 単一の子の nullable 文字列 | `decodeInput` と同じ | 省略・null・空文字を区別し、初期値を適用しない | 子のパス |
| Native の `isObjectOrArray` | オブジェクトか配列。UTF-8 と深さ32までの構文を検査 | キー検査なし | ルートの null は偽 | 直前の成否と理由を維持 |
| JS の `decode<T>` | 文字列リストの各欄。空配列、順序、同じ値の繰り返しを保持 | どちらも拒否 | 既定値で欠落を補う。明示的な null は拒否 | 理由、宣言名、0始まりの添字 |
| JS の `decodeStrict<T>` | 文字列、nullable 文字列、boolean、整数、文字列リスト、子とそのリスト、`JsonParams` | どちらも拒否 | 初期値がなく省略した nullable 文字列は null。`JsonParams` は省略可、明示的な null は拒否 | 宣言パスと添字、または `$` |
| HTTP の行読み取り | 成功応答のオブジェクトかその配列。整数には対象型の範囲と安全範囲を適用 | 任意のキー、重複は末尾 | `kind` は欠落で `undefined`、null で `object` | 取得不能時の `count` は -1。型の異なる整数取得は TypeError |

Native の `encode` は単体で子とそのリスト、文字列リスト、nullable 文字列とスカラーを扱います。平坦な行一覧の出力はスカラーに限ります。整数は単体でも一覧でも `int` と `i64` を区別します。JS の `encodeFields`、`encodeEnvelope`、`encodePatch` はそれぞれ平坦な文字列、子の文字列・文字列リスト、部分更新を宣言順に書き出します。部分更新の指定値は `omit`、`null`、`value` です。不正な指定では空文字を返します。

### 変換規則の所在と検証

- [標準ライブラリ](https://github.com/naxus-lang/naxus/tree/main/compiler/packages/%40naxus/json)の `JsonSyntax` は空白、エスケープ、数値の区切りと状態遷移を、`JsonPolicy` は API ごとのキー、欠落、null、型の対応と診断を定義します。整数の確定には `JsonInteger` を使います。
- コンパイラは宣言と型を解決して順序、スロット、初期値と読み取り方法を確定します。Native の定数最適化は宣言順で簡単な文字列と整数だけを埋め込み、特殊化できないときは実行時の読み取りに戻します。JS では同じフィールド構成の索引をモジュールの初期化時に一度だけ作ります。可変な配列の初期値は結果ごとに生成します。Native HTTP は整数欄がある場合だけ、解析木が所有する十進原文を Naxus の読み取り関数に渡します。
- [Naxus で書いた生成器](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/json-tables/generate.nx)の出力を `naxus_json_tables.h` と JS の定数に分けます。ホストは Native のバイト列、解析木、要求の寿命、JS の文字列復号やオブジェクトの配置を扱います。JS の厳密な読み取りではフィールドが確定するまで数値を JS の浮動小数点に変換しません。
- Native HTTP では要求データを扱う部分だけを `libnaxus_application_json` にまとめ、使用時だけリンクします。ソースからのビルドでは同じ `naxus_application_json.c` を選びます。生成コードの `nx_app_decode_checked` は Naxus の整数読み取りを渡さないまま整数に到達すると失敗します。C から直接呼ぶ互換用の `nx_app_decode` は従来の C ABI を保ちます。生成コードからこの互換関数を呼び出しません。
- `compiler` で `python3 -B scripts/bootstrap/test-json-contract.py "$SDK"` を実行すると、同じ JSON 原文を通常 Native、実際の Native HTTP サーバー、JS の型付き読み取り、行 API に渡して比較します。送受信の往復、途中失敗と次の読み取りも確認します。`test-json-structure.py` は同じ引数で定数表の再生成、未使用時の除去、整数判定や生成結果を片側だけ変えた負例を検査します。標準ライブラリの変更を反映した SDK で `python3 -B scripts/bootstrap/test-json-structure.py "$SDK" --write` を実行すると定数表を更新できます。その後 SDK を作り直して検査します。ブラウザでの行読み取りには `test-http-integer.py` を併用します。

## 開発 SDK で必須の文字列配列を受け渡す

M27.3 では、JS の読み取りと Native HTTP サービスの書き出しで単一の構造体を扱います。

~~~nx
struct Labels {
  names: List<string>;
}
~~~

- JS の `Json.decode<Labels>(raw)` は宣言した全フィールドが必須の `List<string>` の場合に使えます。ルートは単一の JSON オブジェクトです。キーは宣言順に依存せず、初期値のない項目の欠落、未知キー、重複キーを拒否します。値は配列で、各要素が文字列であることを検査します。空配列、空文字、重複、Unicode の表記の違い、要素順を維持します。単独のサロゲートは拒否します。
- 変換直後に `Json.peekDecodeOk()` または `Json.peekDecodeError()` の一方を読みます。後者は成功時に空文字列、失敗時に理由を返します。要素位置は0から数えます。診断には宣言名と位置だけを使い、入力値や未知のキー名を含めません。失敗した値のフィールドにはアクセスしないでください。
- 検査が成功した構造体は独立したリストを所有します。[所有権の規則](0042-ownership-plan.md)に従い、リストを所有する構造体を別のリストに格納する操作は引き続き対象外です。
- Native HTTP サービスでは `new Labels { names: new List<string> {} }` と書き、`names.add(value)` で追加できます。単一の構造体の `Json.encode` では、従来のスカラーに加え必須の文字列配列を JSON 配列として出力できます。文字列の参照先は要求中に有効です。送信用の本文は[応答の寿命](0045-http-response-lifetime.md)に従います。確保失敗時は途中の本文を返さず、要求終了時に確保済みの領域を解放します。

### 自己ホスト版の厳密な構造体デコード

JS の `Json.decodeStrict<T>(raw)` はインポートした非再帰の具象 struct を宣言に沿って読み取ります。直後に `Json.peekDecodeOk()` または `Json.peekDecodeError()` で成功を確認します。診断は宣言上のフィールドと配列の添字で位置を示し、受信値を含めません。ルートの形式違いなど、位置を絞れない場合は `$` を返します。

- 対応する型は string、boolean、int（i32）、i64、文字列リスト、子構造体、子構造体のリストです。オブジェクトのキー順は自由です。未知キー、復号後に重複するキー、初期値のない必須キーの欠落、型違い、単独サロゲートを拒否します。
- `name?: string` は省略と null を許可します。初期値のないときの省略は null になります。`name.isNull` で判定し、`name.text` で文字列を読みます。null のとき text は空文字です。旧経路の省略・空文字の正規化は維持します。
- エラーの補足情報用の `params?: JsonParams` は省略を許可し、明示的な null を拒否します。`params.present` と `params.entries` で検査します。各要素は key、kind（string または number）、value を持ちます。数値の value は元の数値トークンです。文字列の value は復号した内容です。汎用 Map や Native の出力型には使えません。
- JS の厳密な読み取りと Native HTTP の構造体デコードでは、仮数と指数から宣言型の整数に正確に変換します。1.0 や 1e2 を受理し、文字列、非整数、範囲超過を拒否します。開発版の JS は `int` と `i32` を Number、`i64` を BigInt で保持します。
- Native HTTP の単一構造体の `Json.encode` は子構造体とそのリストを再帰的に出力し、nullable な文字列の null と空文字を区別します。JS と Native の[複製・解放の範囲](0042-ownership-plan.md)を限定しています。HTTP の要求については次節の型に限り JS の送信と Native の受信に対応します。通常の Native run() での単一構造体のデコードは対象外です。

compiler ディレクトリで `python3 -B scripts/bootstrap/test-strict-record.py "$SDK"` と `python3 -B scripts/bootstrap/test-json-record.py "$SDK"` を実行します。

### 開発 SDK の JSON 整数判定

[JsonInteger](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/json/json-integer.nx) は Native と JS で同じ Naxus ソースを使います。[公開名](https://github.com/naxus-lang/naxus/blob/main/compiler/packages/@naxus/json/main.nx)を `@naxus/json` から import します。

```nx
import { JsonInteger, JsonIntegerResult } from '@naxus/json';

class App {
  constructor(private numbers: JsonInteger) {}

  run() {
    let result: JsonIntegerResult = this.numbers.readI64("9007199254740993", 0, 16);
    if (result.ok) { console.log(result.value); }
    else { console.log(result.error); }
    return 0.0;
  }
}
```

入力は原文の `string` と [Unicode スカラー単位](0054-utf8-string-operations.md)の半開区間 `[start, end)` です。呼び出し側は前後の空白や区切りを除いた数値トークン全体を指定します。バイト位置や UTF-16 の添字はそのまま渡せません。

| 宣言型 | 呼び出し | 受理する範囲 |
|---|---|---|
| `i64`（移行前の `int` と同じ範囲） | `readI64(text, start, end)` | −2⁶³ ～ 2⁶³−1 |
| 開発版の `int` と `i32` | `readI32(text, start, end)` | −2³¹ ～ 2³¹−1 |

どちらも `JsonIntegerResult` を値で返します。成功時は `ok` が真、`value` が正確な `i64`、`error` が空文字列です。32 ビットの値は `readI32` の成功後に `i32(result.value)` で取り出せます。失敗時は `ok` が偽、`value` が 0 です。正常な 0 や −0 と区別するため、必ず `ok` を確認します。結果は原文を参照せず、呼び出し元で原文を解放した後や次の呼び出し後も保持できます。

`error` は次の順で決まります。

1. 不正な区間や JSON 数値の文法に合わない場合は `syntax` です。仮数がゼロでも指数の末尾まで検査します。
2. 指数を適用した後も小数部に非ゼロの桁があれば `fraction` です。`1.0` と `1e2` は整数になり、`1.00000000000000001` と `1e-400` は整数になりません。
3. 整数が対象型の範囲外なら `range` です。`double` を経由せず、指数の値に比例する領域も確保しません。

[Native の構造体リスト](https://github.com/naxus-lang/naxus-docs/issues/102)では定数と実行時に同じ判定を使います。

[HTTP 行](https://github.com/naxus-lang/naxus-docs/issues/35)では成功応答の最初の行参照まで本文を保持し、ブラウザーの `JSON.parse` の reviver で `context.source` から数値の原文を受け取ります。原文を取得できない実行環境では整数として受理しません。重複キーは従来どおり最後の値を読み取ります。

数値を初めて参照したとき、`HttpFields` が原文のスカラー区間を `readSigned` に渡し、`int` の範囲で検査します。受理する整数はすべて JS の安全な整数範囲に収まります。完了処理中だけ行・項目ごとの成否と値を `kind` と `integer` で共有します。

同一応答の読み取り専用の行は、オブジェクト全体の原文が一致する場合に限り解析結果と整数判定を再利用できます。たとえば `{"version":7}` と `{"version":7.00000000000000001}` は共有しません。原文の異なる行を丸めた値でまとめることはできません。行の境界候補が文字列や子配列の中にあった場合など、個別のオブジェクトとして検証できなければ元の本文全体を解析します。再利用する行の種類数には上限を設け、取り消しまたは完了処理の終了時に参照を解放します。

JS の `Json.decodeStrict` は同じ `readSigned` に宣言型の幅を渡します。型付き読み取りの項目パスや重複キーの拒否は各呼び出し側で扱います。整数判定は両者を併用しても1回だけ生成します。

`test-strict-record.py` は[共通入力と期待値](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/fixtures/json-integer/cases.tsv)を引用符も含めて文字列のまま読みます。`int_now` は移行前の比較用です。開発版の `int` と `i32` は `int_after_i32`、`i64` は `i64` 列に対し、Native と JS の Debug・Release で照合します。[行 API の試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-http-integer.py)は同じ入力に `http_safe` を追加条件として使います。対象型の検査に成功し、かつ `http_safe` が `yes` の場合だけ整数として扱います。

### Native の構造体リストと整数フィールド

自己ホスト開発 SDK の `Json.decode<List<Item>>` は、文字列を含む平坦な構造体で、整数フィールドごとに上表の判定を使います。`double` は小数を保持します。例えば `n: i64` と `price: double` なら、`[{"name":"日","n":9007199254740993,"price":1.25}]` の両方の数値を保持できます。`n: i32` で同じ入力を読むと、配列全体が失敗します。

コンパイラは[定数最適化](../../compiler/self-hosting.md)で数値原文の区間を渡し、成功した値だけを埋め込みます。最適化できない場合は、実行時に解析木から数値トークンを借りて同じメソッドに渡します。数値は ASCII なので、トークン全体の区間は 0 からバイト長までです。判定結果の文字列はフィールドごとに解放し、成功時にだけ整数値を格納します。途中で失敗すると、追加済みの行と文字列を破棄し、解析木を解放します。呼び出し側は直後の `Json.peekDecodeOk()` で成功を確認してからリストを参照します。

正常な `[]` は長さ 0 のリストです。失敗した結果は空配列と区別し、保持や引数への受け渡しだけでは実行を止めません。失敗した値に対して `length()`、添字参照、`add()` を使うと、TypeScript の実行時に null のプロパティへアクセスした場合と同様に `TypeError` になります。別変数やメソッドの引数を通した場合も同じです。後から別の復号に成功しても、先に失敗した値は参照できません。[失敗後の参照試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-json-list-access.py)で、異常なメモリアクセスを起こさず所有分を解放することを確認します。

[Native リストの試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-json-list-integers.py)はリテラルとコマンドライン引数を共通の期待値に照合し、生成された LLVM IR で実際に選んだ経路も確認します。実行時の入力については、同じ配列を 1 回と 101 回復号したときの割り当ての差を 100 で割り、起動や引数処理の費用を除きます。1 行と 3 行の配列をそれぞれ検査し、[整数変換の変更前](https://github.com/naxus-lang/naxus-docs/issues/153)に測った回数とバイト数を上限にします。処理時間は計装を外して[性能測定の手順](../common/0007-performance-measurement.md)で比較します。

### 自己ホスト版の JSON 要求

必須の string フィールドだけを持つ平坦な要求は、JS で Json.encodeFields<T>(row)、Native アプリケーションで Json.decodeInput<T>(raw, "") を使います。JS 側は型引数と値の型を照合し、宣言順のフィールド名からオブジェクトを組み立て、送信前に JSON 文字列を確定します。省略可能なフィールドは通常の行に現れないため、宣言に含まれる場合は変換を拒否します。既存の外枠と部分更新に用いる出力処理を共有します。

Native 側も宣言順のスロットを使用し、既知のキーの重複検査を値の検査より先に行います。平坦な入力の第2引数は空文字リテラルに限ります。欠落と null はフィールド名、文字列以外は $type. に続けてフィールド名を返します。この区別により必須検査と型検査の結果をそれぞれ返せます。未知のキーは無視します。受信した配列は必須キーなしとして扱います。最上位がオブジェクトでも配列でもない入力と壊れた JSON は $json、既知のキーの重複は $duplicate です。取得した値はデコード成功を確認してから使います。

JS は宣言から要求の外側のキーと子構造体のフィールド順を取得します。次の型に対する Json.encodeEnvelope<CreateRequest>(draft) は Draft の値を article の下に配置します。要求の構造体は単一の子構造体、子のフィールドは string または List<string> を対象とします。通常の構造体の所有権を維持するため、外側の型は変換時の記述にだけ使います。

~~~nx
struct Draft {
  title: string;
  tagList: List<string>;
}
~~~

~~~nx
import { Draft } from "./draft.nx";
struct CreateRequest {
  article: Draft;
}
~~~

Native アプリケーションの Json.isObjectOrArray(raw) は文字列を1つ受け取り、JSON 全体がオブジェクトか配列のときに真を返します。本文の項目を一切使わない操作でも、壊れた JSON を受理しないために使います。型引数はありません。decodeInput と同じバイト列・深さ・構文の検査を行い、解析木をその場で解放します。既知キーや重複の検査は行わず、直前の型付き復号の成否とエラーを維持します。

Native アプリケーションの Json.decodeInput<CreateRequest>(raw, "article.tagList") は子構造体を含む要求を読みます。未知の入力キーは無視し、既知のキーの重複はエスケープの復号後に拒否します。第2引数は空文字か、文字列リストのパスを表すリテラルです。指定箇所の欠落だけを空配列にします。明示的な null は拒否します。ネストの上限は32です。無効な UTF-8、未対応の NUL、制御文字の直接記述、単独のサロゲートを拒否し、有効なサロゲート対を復号します。

変換後に[成否と項目パス](../../packages/http.md)を確認します。空文字を許すかどうかと HTTP ステータスはアプリ側で決定します。既存の Json.decode、応答用の Json.decodeStrict、部分更新の規則とは独立です。

### HTTP の部分更新

省略したキーは元の値を保持し、明示した null は値を消去するために使えるようにします。文字列を送ったときは空文字も1つの値です。必須項目の null を拒否するかは操作ごとに判定します。HTTP のメソッド名には依存しません。

- JS の Json.encodePatch は単一の子構造体を持つ要求型から許容項目を決定します。各項目は省略可能な文字列です。値と指定方法の2引数には、同じ項目名を持つ同一型の文字列レコードを使います。[送信例](../../packages/browser.md)のとおり、指定方法は omit、null、value です。
- Native の Json.decodePatch は同じ宣言を検査します。未知キーと既知キーの重複、構文、型の検査は作成時と共通です。Json.inputState で省略、null、値を読み分けます。要求に含まれた文字列だけを値として参照します。出力には変更を適用した応答用の構造体を作ります。
- この仕組みは HTTP で渡す更新内容を表します。データベースへの書き込みや版番号の検査は含みません。

## DB と「optional」— TS の `undefined` vs `null` と naxus

TypeScript / Nest / TypeORM ではおおよそ次の切り口がある:

| 意味 | TS 側のイメージ | JSON での表現 |
|------|-----------------|---------------|
| 列を触らない | `undefined` / フィールド省略 | キー **無し**（`JSON.stringify` が落とす） |
| NULL に更新 | `null` | キーあり・値 **`null`** |
| 値を更新 | 具体値 | キーあり・値あり |

**naxus に `undefined` はない**（[0021](0021-nullable-struct-fields.md)）。DB 連携では **操作モード** で分ける:

### 1. 全文置換（create / `PUT` 的な `Json.decode`）

今の **`Json.decode<Struct>(body)`** と同じ:

- struct に無いキー → **エラー**
- 無い nullable キー → **null**（「意図的に未設定」）
- `[]` / `{}` → **空コレクション**

→ **送信 JSON がその行の完全なスナップショット**。

### 2. 部分更新（将来: `Json.patch<Struct>` / repository API）

Nest の `PartialType` + PATCH に相当する **別 API** を用意する:

| JSON | DB 動作 |
|------|---------|
| キー **無し** | その列は **更新しない**（TS の omit / undefined に相当） |
| **`null`** | 列を **NULL** に更新 |
| 値あり | その値に更新 |
| `[]` / `{}` | **空コレクション**に更新（null ではない） |

**`Json.decode` に部分更新の意味を混ぜない**（create と patch でルールが逆になるため）。

## 関連

- [0021](0021-nullable-struct-fields.md) — `field?: T` とプリミティブの null 規則
- [0012](0012-std-map-ownership-and-struct-refs.md) — 組み込み `Map`
