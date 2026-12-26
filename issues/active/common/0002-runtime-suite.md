# COMMON-0002 ランタイムのリンク照合が JS 専用例で中断する

| 項目 | 内容 |
|---|---|
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 試験の対象選定 |
| 関連工程 | M25・M26・M27 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

c1d1af2 の compiler で `python3 -B scripts/architecture/test-runtime.py` を実行しました。check_examples は examples 以下の main.nx を列挙し、個別に扱う既知の例を除き target/debug/naxus で Native 用にコンパイルします。target が js の examples/article-app で処理が止まり、後続の照合は未実施です。

## 影響と改善案

単一生成と 4 分割生成のリンク入力比較を最後まで確認できません。生成先をマニフェストから選び、双方に対応できる例は共通部分を比較し、JS 専用例は別の検査へ対応付けます。対象選択と個々のコンパイル失敗を区別します。

## 解決条件と検証方法

JS 専用例の追加後も対象一覧と除外理由を確認でき、Native 対象の比較が完走すること、意図的に不一致を含めた試験で検出できることを確認します。
