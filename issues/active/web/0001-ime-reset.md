# WEB-0001 変換中のリセット後に通常入力を無視し続ける経路

| 項目 | 内容 |
|---|---|
| 状態 | Open |
| 重要度 | Medium |
| 分類 | イベント順序 |
| 関連工程 | M32.6.4・M26.2.7・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

e129b0b の compiler/runtime/js/nxInput.mjs と packages/@naxus/forms/forms.mjs を Node の EventTarget で試験しました。compositionstart、値変更、control.reset()、blur、通常の input の順で DOM 値は b、モデルは空のままでした。examples/forms/features/profile/forms.test.js は reset 後に compositionend を送ります。

## 原因の仮説と影響範囲

強制描画で ignoreEnd が立ち、compositionend か次の compositionstart まで通常の入力も抑止します。実ブラウザの IME がこの順序になる条件は未確認です。

## 改善案

フォーカス移動・無効化で変換が中断された場合の復帰条件を決めます。

## 解決条件と検証方法

実機 IME と合成イベントを分け、終了通知の有無・遅延の両方で取消文字を復活させず次の入力を一度だけ反映することを検証します。
