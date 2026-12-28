# PACKAGES-0002 HttpClient.segment のドット要素で URL の階層が変わる

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #34](https://github.com/naxus-lang/naxus-docs/issues/34) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | 未判定 |
| 判定根拠 | ドット要素の検査漏れとして扱えるか、保持できない要素の扱いを URL 構築側と呼び出し側で決め直す必要があるか。 |
| 本人レビュー | 待ち |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 入力境界 |
| 関連工程 | M32.7.3・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

c1d1af2 の compiler/runtime/js/nxHttpSegment.mjs を Node で実行しました。`"/articles/" + nxHttpSegment(value)` を URL として解決すると "." は /articles/、".." は /、"A/B" は /articles/A%2FB になりました。packages/browser.md ではパス要素用の API です。

## 原因の仮説と影響範囲

encodeURIComponent がドットを残すため URL の正規化で別のパスになります。単体での確認で、記事ルートから該当値が渡るかは未確認です。

## 改善案

単独のドット要素や空の要素をどう扱うか決め、元の要素を保持できない入力は呼び出し側で判別できるようにします。

## 解決条件と検証方法

空文字、ドット、二連ドット、スラッシュ、空白、日本語の最終的な pathname か明示エラーを確認します。
