# TOOLING-0007 LSP の定義ジャンプが別パッケージの同名の型を指す

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #98](https://github.com/naxus-lang/naxus-docs/issues/98) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | 公開名から宣言元までの参照が保持されず、同名の宣言を区別できませんでした。 |
| 本人レビュー | |
| 設計検証 | ImportEdge に宣言元の位置を保持し、再公開・別名・順序反転で参照先を照合しました。対応履歴に記録済みです。 |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | LSP・パッケージの型解決 |
| 関連工程 | M32.1.2・M32.2.3 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-28 |
| 終了根拠 | 元の 4 条件、別名・再公開、編集中の変更、版・取得元の変更、作者側の実装と利用側の公開定義の URI・範囲を実機で照合。 |

## 確認した事実と根拠

本体 `60fd9b3` の開発 SDK `0.1.0-alpha.2` で、別々のファイルが別パッケージから同名のクラスを直接 import すると、LSP の `textDocument/definition` が両方に同じ型の定義位置を返しました。入口の import 順を反転すると、誤った移動先も反転します。現行の `.nx` ソース配布で再現します。M32 の公開定義ファイルは未実装です。

### 再現手順

1. ローカルミラーに `@team-a/storage/1.2.3` と `@team-b/storage/1.2.3` を置きます。それぞれの `naxus.toml` は `name = "storage"`、`version = "1.2.3"` です。両方の `src/storage.nx` に `class Storage` を定義し、`value(): int` で A は `11`、B は `22` を返します。
2. アプリの `[dependencies]` に両方の完全な名前を版 `"1.2.3"` で登録します。アプリの二つのファイルを次のように用意します。
3. `src/main.nx` から `First`、`Second` をこの順に import します。`App` で両方を注入し、`run()` でこの順に `value()` の結果を出力します。`naxus install --from ../mirror`、`naxus check`、`naxus run`、`naxus run --release` を実行します。
4. アプリをルートにして LSP を起動します。各ファイルで import した名前 `Storage`、コンストラクターの型 `Storage`、呼び出し先の `value` に対して定義の URI と範囲を取得します。入口の import 順だけを反転し、新しいセッションで繰り返します。

```nx
// src/first.nx
import { Storage } from '@team-a/storage/storage';
class First {
    constructor(private storage: Storage) {}
    value(): int { return this.storage.value(); }
}

// src/second.nx
import { Storage } from '@team-b/storage/storage';
class Second {
    constructor(private storage: Storage) {}
    value(): int { return this.storage.value(); }
}
```

### 観測結果

表の A、B はそれぞれの依存先です。型の列は import した名前と引数の型の両方で得た結果です。期待値は全行で `First` が A、`Second` が B です。

| 条件 | First の型 | Second の型 | 各 value 呼び出し |
|---|---|---|---|
| First → Second の順 | A | **A（誤り）** | A、B |
| Second → First の順 | **B（誤り）** | B | A、B |
| First → Second の順で B を `@team-b/warehouse` に変更し型名は維持 | A | **A（誤り）** | A、B |
| First → Second の順で B のパッケージ名は `storage` のまま型を `Backup`、ファイルを `backup.nx` に変更 | A | B | A、B |

4 条件ともインストールと検査は成功し、通常・Release の実行結果は順に `11`、`22` でした。ロック上でも二つの依存は区別されます。誤った実装の実行は観測していません。

## 原因の仮説と影響範囲

`compiler/src/analysis/editor.nx` の 193–196 行は型を探すときに全ファイルを走査し、`symbol` で名前を照合します。同じファイルの 177–185 行付近ではメソッドの参照先を所有型からたどります。`tools/lsp/src/server.rs` の `goto_definition` は解析結果を `server/navigation.rs` の `location` に渡します。型名を参照する位置で、import で解決済みの宣言を使わないことが原因候補です。

一つのアプリと一つの入口で再現します。別ワークスペースの入口を選ぶ [TOOLING-0001](../../../active/tooling/0001-lsp-workspace.md) とは再現条件が異なります。パッケージ名を変えても発生するため、公開定義のファイル名を変えるだけでは解決できません。

## 改善案

[公開定義の識別方針](../../../../tooling/package-manager.md#m32-の公開定義ファイル)に沿い、参照位置の import から解決した宣言を型検査とエディタで共有します。LSP はその宣言に対応する URI と範囲を返します。型名や読み込み順で候補を選び直しません。

## 解決条件と検証方法

- [M32.1.2 公開名と依存解決](../../../../ROADMAP.md#m321-アプリとモジュール) で上の 4 条件を共通解析器の試験に加えます。各ファイルの import 名と型注釈が正しい宣言に結び付き、実行結果と一致することを確認します。別名と再公開を経由しても元の型が同じで、非公開名と曖昧な参照は拒否します。
- [M32.2.3 LSP](../../../../ROADMAP.md#m322-共通-ui-ir-と開発環境) で `textDocument/definition` の URI と範囲を両順序で照合します。メソッドの参照先も維持します。開いたまま import を変更した場合、依存の版を切り替えた場合も古い定義が残らないことを確認します。
- [PACKAGES-0004](../../../active/packages/0004-public-api.md) の配布版とワークスペースで、同名の公開定義ファイルがあっても[利用側の読み取り専用の定義](../../../../tooling/lsp.md#m32-のパッケージの定義参照)と作者側の実装を正しく選べることを確認します。

## 対応履歴

2026-12-28　開発 SDK で再現し、M32.1.2 を修正の担当工程、M32.2.3 を LSP の回帰検証に指定しました。

- 2026-12-28　M32.1.2 の開発版で元の 4 条件の import、型注釈、メソッドの URI と範囲を照合しました。通常・Release とも出力は 11、22 です。`compiler/scripts/bootstrap/test-package-definitions.py` は別スコープの同名の storage.nxi とソースを同梱し、同じファイルの別名を使った両順序の参照と定義不一致の拒否を検査します。ソースなしの配布と開いたままの切り替えは引き続き確認が必要です。
- 2026-12-28　開発 SDK で、開いたままの import 順変更と、片方の依存だけを 1.2.3 から 1.2.4 に更新する試験を追加しました。ロック変更の通知後、変更した側と維持した側の定義 URI・範囲を検査し、実行結果も 11・22 から 33・22 に変わりました。対象はソースと公開定義を同梱したローカルミラーです。[旧 Rust 解析器の非対応](../../../active/tooling/0008-legacy-available.md)は別に追跡します。
- 2026-12-28　ワークスペースの 2 モジュールをビルドし、利用側の同名型の import・型注釈・メソッドが各モジュールの読み取り専用の公開定義に移動することを確認しました。ローカルの公開定義が未生成か古い場合は実装ソースを参照するため、生成のタイミングは引き続き検討が必要です。
- 2026-12-28　`test-package-definitions.py` の配布版を実装ソースなしに変更しました。別スコープの Storage の import・型注釈・メソッドについて、両方の import 順と編集中の並べ替えで正しい公開定義の URI と範囲を確認しました。版の変更後は片方の移動先と実行結果だけが変わります。配布物のバイト列が同一の場合も宣言元を区別し、リンク時だけ同じ実装を共有します。
- 2026-12-28　test-package-definitions.py に同名の公開構造体 Item とその別名を追加しました。ワークスペースとソースなしの配布版で、import とローカル変数の型注釈から、対応するスコープの .nxi 内の構造体名の URI と範囲に移動することを検証しました。内容が同じ配布物、import 順の反転、片方だけの更新も対象です。
- 2026-12-28　`b7289b9` の宣言元に基づく名前解決に加え、再公開元をたどって元の宣言位置を `ImportEdge` に保持するようにしました。開発 SDK の `test-package-definitions.py` に上記 4 条件をソースなしの配布物でも追加し、全条件で Debug・Release の出力が 11、22、型とメソッドの URI・範囲がそれぞれ A、B と一致しました。作者側では実装ファイルに移動します。別名を使った二つの再公開経路、編集中の import 順反転、同じ名前と版を異なる取得元から取得した場合、片方の版だけの更新、曖昧な import と誤った型注釈の拒否も確認しました。既存の Rust 解析器の制約は TOOLING-0008 で追跡します。

- 2026-12-28　PACKAGES-0004 の追加試験で 3 パッケージの別名衝突を扱い、再公開を通るメソッドと 3 型の URI・範囲を両 import 順で照合しました。元の定義ジャンプの不具合の再発は確認していません。
