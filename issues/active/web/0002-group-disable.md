# WEB-0002 無効なフォームで子だけを再び編集可能にできる

| 項目 | 内容 |
|---|---|
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 状態の整合性 |
| 関連工程 | M32.6.4・M26.2.7 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

e129b0b の compiler/packages/@naxus/forms/forms.mjs を Node の EventTarget に接続し、NxGroup.disable() 後に先頭の NxControl.enable() を呼ぶと group.disabled は true、control.disabled と node.disabled は false になりました。

## 原因の仮説と影響範囲

NxControl.toggle は親の disabled を再確認しません。グループの送信禁止と項目の編集可否が別の状態になります。公開 API の親子優先規則は曖昧です。

## 改善案

親と子の無効化を別々に保持するか、どちらを優先するか仕様に明記します。

## 解決条件と検証方法

親子を逆順に無効化・有効化し、要素の再接続も挟んで DOM、編集、検証、送信の可否を公開 API から照合します。
