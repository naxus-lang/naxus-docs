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

## 開発 SDK で必須の文字列配列を受け渡す

M27.3 では、JS の読み取りと Native HTTP サービスの書き出しで単一の構造体を扱います。

~~~nx
struct Labels {
  names: List<string>;
}
~~~

- JS の `Json.decode<Labels>(raw)` は宣言した全フィールドが必須の `List<string>` の場合に使えます。ルートは単一の JSON オブジェクトです。キーは宣言順に依存せず、欠落、未知キー、重複キーを拒否します。値は配列で、各要素が文字列であることを検査します。空配列、空文字、重複、Unicode の表記の違い、要素順を維持します。単独のサロゲートは拒否します。
- 変換直後に `Json.peekDecodeOk()` または `Json.peekDecodeError()` の一方を読みます。後者は成功時に空文字列、失敗時に理由を返します。要素位置は0から数えます。診断には宣言名と位置だけを使い、入力値や未知のキー名を含めません。失敗した値のフィールドにはアクセスしないでください。
- 検査が成功した構造体は独立したリストを所有します。[所有権の規則](0042-ownership-plan.md)に従い、リストを所有する構造体を別のリストに格納する操作は引き続き対象外です。
- Native HTTP サービスでは `new Labels { names: new List<string> {} }` と書き、`names.add(value)` で追加できます。単一の構造体の `Json.encode` では、従来のスカラーに加え必須の文字列配列を JSON 配列として出力できます。文字列の参照先は要求中に有効です。送信用の本文は[応答の寿命](0045-http-response-lifetime.md)に従います。確保失敗時は途中の本文を返さず、要求終了時に確保済みの領域を解放します。

### 自己ホスト版の厳密な構造体デコード

JS の `Json.decodeStrict<T>(raw)` はインポートした非再帰の具象 struct を宣言に沿って読み取ります。直後に `Json.peekDecodeOk()` または `Json.peekDecodeError()` で成功を確認します。診断は宣言上のフィールドと配列の添字で位置を示し、受信値を含めません。ルートの形式違いなど、位置を絞れない場合は `$` を返します。

- 対応する型は string、boolean、int、文字列リスト、子構造体、子構造体のリストです。オブジェクトのキー順は自由です。未知キー、復号後に重複するキー、欠落、型違い、単独サロゲートを拒否します。
- `name?: string` はキーが必須で、値に null を許可します。`name.isNull` で判定し、`name.text` で文字列を読みます。null のとき text は空文字です。旧経路の省略・空文字の正規化は維持します。
- エラーの補足情報用の `params?: JsonParams` は省略を許可し、明示的な null を拒否します。`params.present` と `params.entries` で検査します。各要素は key、kind（string または number）、value を持ちます。数値の value は元の数値トークンです。文字列の value は復号した内容です。汎用 Map や Native の出力型には使えません。
- JSON の int は JS の厳密な読み取りと Native HTTP の構造体デコードで、仮数と指数から符号付き64ビットに正確に変換します。1.0 や 1e2 を受理し、文字列、非整数、範囲超過を拒否します。JS は BigInt で保持します。古い行 API の整数処理とは独立です。
- Native HTTP の単一構造体の `Json.encode` は子構造体とそのリストを再帰的に出力し、nullable な文字列の null と空文字を区別します。JS と Native の[複製・解放の範囲](0042-ownership-plan.md)を限定しています。HTTP の要求については次節の型に限り JS の送信と Native の受信に対応します。通常の Native run() での単一構造体のデコードは対象外です。

compiler ディレクトリで `python3 -B scripts/bootstrap/test-strict-record.py "$SDK"` と `python3 -B scripts/bootstrap/test-json-record.py "$SDK"` を実行します。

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

Native アプリケーションの Json.decodeInput<CreateRequest>(raw, "article.tagList") は子構造体を含む要求を読みます。未知の入力キーは無視し、既知のキーの重複はエスケープの復号後に拒否します。第2引数は空文字か、文字列リストのパスを表すリテラルです。指定箇所だけ欠落と null を空配列にします。ネストの上限は32です。無効な UTF-8、未対応の NUL、制御文字の直接記述、単独のサロゲートを拒否し、有効なサロゲート対を復号します。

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