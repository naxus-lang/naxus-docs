# PACKAGES-0001 Store の提供先が JS に限られる

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #97](https://github.com/naxus-lang/naxus-docs/issues/97) です。

| 項目 | 内容 |
|---|---|
| 種別 | 機能・移行 |
| 状態 | Resolved |
| 重要度 | High |
| 分類 | 対応範囲 |
| 関連工程 | M26.5・M31.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-26 |
| 終了根拠 | 41f96f0 の Store 宣言と 48049cf の両対象で通知順・破棄を照合 |

## 確認した事実と根拠

e129b0b の compiler/packages/@naxus/store/naxus.toml は target.js のみです。examples/store の親子は Store を利用します。

## 影響と未確認事項

都市検索の状態管理と購読解除を Native で再利用できるか未確認です。

## 解決条件と検証方法

同じ Store を使用して入力・検索・クリア・破棄を実行し、通知順と結果、解除後の通知数を Web と Native で照合します。

## 対応履歴

2026-12-26　JS 専用だった宣言に target.native が加わり、都市検索で状態と購読をマウント単位に管理します。desktop-city/run.py の compare で保存された Web と Native の Debug・Release 履歴を再照合しました。初期、京、大阪、札幌、クリアの件数は 3、2、1、0、3 と一致し、子の破棄・再生成・全体の終了で購読は 4 → 3 → 4 → 0、終了後の通知と予約は 0 でした。694b895 の統合試験記録も確認しました。
