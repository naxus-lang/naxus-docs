# PACKAGES-0001 Store の提供先が JS に限られる

| 項目 | 内容 |
|---|---|
| 状態 | Open |
| 重要度 | High |
| 分類 | 対応範囲 |
| 関連工程 | M26.5・M31.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

e129b0b の compiler/packages/@naxus/store/naxus.toml は target.js のみです。examples/store の親子は Store を利用します。

## 影響と未確認事項

都市検索の状態管理と購読解除を Native で再利用できるか未確認です。

## 解決条件と検証方法

同じ Store を使用して入力・検索・クリア・破棄を実行し、通知順と結果、解除後の通知数を Web と Native で照合します。
