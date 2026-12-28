# COMMON-0001 開発 SDK の健全性確認だけでは JS 試験の前提を判別できない

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #86](https://github.com/naxus-lang/naxus-docs/issues/86) です。

| 項目 | 内容 |
|---|---|
| 種別 | 調査・検証 |
| 状態 | Resolved |
| 重要度 | Medium |
| 分類 | 再現性 |
| 関連工程 | M25・M26・M27.22・M31 |
| 関連リポジトリ | naxus、naxus-benchmarks |
| 終了日 | 2026-12-27 |
| 終了根拠 | 同じ入口で旧 SDK の JS 非対応を再現し、対象 SDK の Release 実行と版・ダイジェストによる区別を確認しました。 |

## 確認した事実と根拠

同じ compiler/examples/js の main.nx と naxus.toml を空の作業先に複製しました。doctor は両 SDK で OK でしたが、コンパイラ SHA-256 先頭 7109be1cc09d（0.1.0-dev）は invalid naxus.toml、3aeb4695b33b（0.1.0-alpha.2）は Release で Hello, Naxus! を出力しました。

## 原因の仮説と影響範囲

異なる世代のローカル SDK が共存しています。doctor の成功だけでは対象機能が使えるか判断できません。既存の配布版自体の故障は示していません。

## 改善案

横断試験の開始時に SDK の識別情報と対象機能の最小例を記録し、比較不能な構成を明示します。

## 解決条件と検証方法

旧 SDK と対象 SDK で同じ試験入口を実行し、準備不足と製品の回帰を区別できること、記録から使用版を特定できることを確認します。

## RealWorld での確認範囲

対象の SDK、コンパイラ、標準パッケージの版とダイジェスト、最小 Native・JS・SSR の成否を先に記録します。ビルド後の加工は TOOLING-0004、実行物の構成は COMMON-0003 で扱います。

## 対応履歴

2026-12-27　naxus 902bd45 を基点とする修正版の `compiler/scripts/bootstrap/sdk_baseline.py` で CLI とコンパイラの版・SHA-256、packages と runtime の内容の SHA-256、doctor と最小アプリの成否を記録します。[横断試験の入口](../../../../development/testing.md#web-の試験前に-sdk-を識別する)で前提の失敗と後続の回帰を区別します。試験用の確認であり、doctor の意味は維持します。

macOS arm64 の独立した SDK コピーで `test-js.py "$SDK" --preflight` を実行しました。コンパイラの SHA-256 先頭 7109be1cc09d は doctor と Native が成功し、JS のマニフェスト拒否を表示して非ゼロで終了しました。4ec785b7b1c9 と修正版 8f27c633d349 は同じ版表示でも識別でき、Native と JS がともに Hello, Naxus! を出力しました。後者 2 つは `test-hydration.py "$SDK" --build-only` でも SSR の生成と描画を確認しました。性能測定は行っていません。
