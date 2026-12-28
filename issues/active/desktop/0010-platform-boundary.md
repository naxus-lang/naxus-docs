# DESKTOP-0010 UI の状態管理と編集処理に macOS 側の型が残り、移植範囲が未確定

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #28](https://github.com/naxus-lang/naxus-docs/issues/28) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Open |
| 重要度 | Medium |
| 分類 | 共通 UI と OS 接続の境界 |
| 関連工程 | M32.3.2・M31.11・M31.13・M31.18・M31.20 |
| 関連リポジトリ | naxus、naxus-benchmarks |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

[ADR 0088 の Phase 5](../../../adr/compiler/0088-common-ui-ir.md#phase-5-os-別の接続を分離して複数-os-へ展開する)は OS ごとの接続を分けます。naxus `093c571` の `compiler/runtime/naxus_platform.h` は単一窓のイベント、`naxus_graphics.h` は UI に依存しない描画データを C で定義しています。一方、`naxus_ui_tree.h` の要素や `naxus_ui_edit.h` の編集状態は Objective-C と Foundation の `NSString`、`NSArray`、`NSRange` などを利用します。

## 原因の仮説と影響範囲

描画バックエンドを交換しても、要素の寿命、文字位置、履歴などをどこまで共用できるかは不明です。移植先で編集規則を重複実装すると、IME 変換の取消や文字範囲の扱いが分かれるおそれがあります。Windows・Linux の動作は未検証です。

## 改善案

状態遷移、文字範囲の単位、所有権を共通側で定義し、OS のイベント、フォント計測、IME、支援機能との変換を接続側に置く案を検討します。Graphics は UI や HTML・CSS への依存を持たない構成を保ちます。

## 解決条件と検証方法

依存する型と変換箇所を一覧にし、共用する処理と OS 固有の処理を確定します。共通部分を Apple のフレームワークに依存しない試験で動かし、日本語・結合文字を含む同一操作列の選択、通知順、終了後の配送数を macOS 版と照合します。OS 経由の入力、VoiceOver、異なる画面倍率での検証は個別に記録します。

## 対応履歴

2026-12-27　M31.20 完了後のアーキテクチャレビューで登録しました。
