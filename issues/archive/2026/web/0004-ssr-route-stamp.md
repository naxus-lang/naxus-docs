# WEB-0004 HTML と JS の生成順が共有ルートの書き換えに依存する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #100](https://github.com/naxus-lang/naxus-docs/issues/100) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | SSR と hydration のデータ受け渡し |
| 関連工程 | M26.2.9・M26.5・M27 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-27 |
| 終了根拠 | ルート表の書き換えを撤去し、2 ルートの識別値、欠落検査、CSR と Hydration の回帰に合格しました。 |

## 確認した事実と根拠

naxus 9d86742 の `compiler/src/codegen/html/html-views.nx` 188〜190 行で HTML と入力から計算した識別値を `g.stampRoute` で書き込みます。`source/source-graph.nx` 367 行以降は該当ルートを置き換え、`codegen/js/js-views.nx` 500 行が同じ `stamp` を読みます。`driver/front-end.nx` は HTML、JS の順に呼びます。

## 原因の仮説と影響範囲

生成順と共有グラフの更新を両方知る必要があります。生成の並列化や部分再利用で値が一致しなくなる可能性があります。現行の順序での表示不具合は確認していません。

## 改善案

HTML 生成結果にルート別の識別値を含めて JS 側へ明示的に渡し、生成に必要な順序と欠落時の扱いを契約にします。

## 解決条件と検証方法

同じ入力の再生成と一つのルートだけを変更した生成を比較します。SSR と JS の値の一致、変更ルートだけの更新、識別値欠落時の扱い、CSR 単独の動作を確認し、`compiler/scripts/bootstrap/test-hydration.py` の回帰を通します。

## 対応履歴

2026-12-26　初回アーキテクチャレビューで登録しました。

2026-12-27　naxus 902bd45 を基点とする修正版（macOS arm64）で確認しました。compiler/src/driver/front-end.nx が生成ごとに空の識別値一覧を用意します。HtmlViews がルート順に書き出し、JsEmitter が SSR 分の欠落と空値を拒否して JsViews へ渡します。SourceGraph.stampRoute と RouteTarget.stamp を除去しました。js-emitter.test.nx と scripts/bootstrap/test-hydration.py で欠落、HTML と JS の識別値の一致、同じ入力での再生成、ホームだけの変更、記事の不変、CSR 単独を確認しました。test-routing.py と Store あり・なしの Chrome 試験も通りました。識別値を空にした検査用コンパイラでは、対象のルートファイルだけを診断し、直前の JS を保持しました。RealWorld の動的 SSR と初期データ復元は WEB-0011・0012 に残ります。
