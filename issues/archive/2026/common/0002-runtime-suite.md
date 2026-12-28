# COMMON-0002 ランタイムのリンク照合が JS 専用例で中断する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #87](https://github.com/naxus-lang/naxus-docs/issues/87) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | 実装由来 |
| 判定根拠 | 試験が既存のマニフェストの生成先を見ず、JS 専用例を Native の比較に含めていました。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | 試験の対象選定 |
| 関連工程 | M25・M26・M27 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-27 |
| 終了根拠 | Rust 版と 4 分割のリンク入力が 57 例で一致し、追加 JS 例の選別と不一致の検出を確認しました。 |

## 確認した事実と根拠

c1d1af2 の compiler で `python3 -B scripts/architecture/test-runtime.py` を実行しました。check_examples は examples 以下の main.nx を列挙し、個別に扱う既知の例を除き target/debug/naxus で Native 用にコンパイルします。target が js の examples/article-app で処理が止まり、後続の照合は未実施です。

## 影響と改善案

単一生成と 4 分割生成のリンク入力比較を最後まで確認できません。生成先をマニフェストから選び、双方に対応できる例は共通部分を比較し、JS 専用例は別の検査へ対応付けます。対象選択と個々のコンパイル失敗を区別します。

## 解決条件と検証方法

JS 専用例の追加後も対象一覧と除外理由を確認でき、Native 対象の比較が完走すること、意図的に不一致を含めた試験で検出できることを確認します。

## 対応履歴

2026-12-27　naxus 902bd45 を基点とする修正版（macOS arm64）で確認しました。中断を article-app で再現し、compiler/scripts/architecture/test-runtime.py で直近のマニフェストの target と対象理由を表示するようにしました。共通部分を持つ 3 例は Native 用の入力を維持します。JS 専用 7 例、Rust 版に Desktop 生成・文書 FFI がない 2 例、DI 負例を区別しました。JS 7 例と Desktop 2 例は自己ホスト SDK で Debug・Release のビルドを別途確認しました。追加の JS 専用例と Native 例を並べ、リンク入力を一つ増やした場合とコンパイル失敗をそれぞれ検出しました。
