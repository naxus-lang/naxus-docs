# DESKTOP-0004 同じ子コンポーネントを複数配置できず、子の入れ子も制限される

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #22](https://github.com/naxus-lang/naxus-docs/issues/22) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | コンポーネントの実体と寿命 |
| 関連工程 | M32.2.1・M32.3.1・M31.5・M31.13・M30 |
| 関連リポジトリ | naxus、naxus-benchmarks |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

[M31.5 の制約](../../../adr/compiler/0088-common-ui-ir.md#m315-の兄弟コンポーネントと-store)により、Desktop は子の型ごとにフィールドを 1 組だけ持ちます。naxus `093c571` の `compiler/src/codegen/desktop/desktop-views.nx` の `child` 分岐は、入口の直下以外の子と同じ型の二つ目の子を拒否します。naxus-benchmarks `2365659` の `benchmarks/desktop-state/run.py` も重複の診断を検査します。

M31.20 開発 SDK（コンパイラ SHA-256 先頭 `b2669dbeabd6`）で、`compiler/examples/store` と `store-desktop` を相対配置を保って複製し、共有する `store/features/search/search.html` の 2 行目の `<app-search-input>` を直後にもう一つ置きました。各例で `naxus build --release` を実行すると Web は成功し、Desktop は 3 行 2 列で `unsupported desktop binding: child` を報告しました。元の例とボタンだけを複製した例は両方で成功しました。追加例の実行時の挙動は未確認です。

## 原因の仮説と影響範囲

同じ編集部品を左右のペインに置く構成を表せません。診断だけを外すと、片方の破棄で他方の購読やイベントも失うおそれがあります。

## 改善案

部品の定義と配置ごとの実体を分けます。親の実体、テンプレートの呼び出し位置、反復キーで配置を識別し、再生成前の通知を世代で除外する案を検討します。

## 解決条件と検証方法

同型の兄弟、子の入れ子、キー付き反復の並べ替えで、入力、出力、フォーカス、購読を実体ごとに照合します。片方だけを破棄・再生成して古い通知が届かず、残った側の操作が続くことを確認します。対応したケースを正常系に移し、Web と Desktop の Debug・Release で状態遷移を比較します。

## 対応履歴

2026-12-27　M31.20 完了後のアーキテクチャレビューで登録しました。
