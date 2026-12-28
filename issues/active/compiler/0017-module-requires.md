# COMPILER-0017 公開メソッドに依存制約を指定すると作者側だけが拒否する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #13](https://github.com/naxus-lang/naxus-docs/issues/13) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | FrontEnd は本体の検査前に Requirements.collect を通します。作者側の ModuleBuild は独自の検査順で ModuleMethods から ObjectMethods に進み、未処理の装飾を拒否します。 |
| 本人レビュー | |
| 設計検証 | |
| 関連課題 | COMPILER-0011 COMPILER-0014 |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | 依存制約の検査 |
| 関連工程 | M32.1.2 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

公開クラスに `@Requires() read(): int { return 42; }` を置きます。作者側は `unsupported decorated object method` で失敗し、ワークスペースの利用側は検査と実行に成功します。`@Requires("os")` を指定して console.log を使った場合も、OS 利用を許す呼び出し元で同じ差が出ます。

## 原因の仮説と影響範囲

作者側で[依存制約の宣言](../../../adr/compiler/0087-browser-rendering.md#依存制約の宣言)が適用される前に通常の装飾付きメソッドとして扱われる可能性があります。

## 改善案

作者側でも既存の依存制約を検査します。

## 解決条件と検証方法

定数のみ、許可したログ出力、禁止したログ出力を作者側とワークスペース利用側で比較します。check と build は前二者を受理し、禁止した例は NX2620 と対象位置を示すことを検証します。

## 対応履歴

- 2026-12-28　macOS arm64 の開発 SDK（コンパイラ SHA-256 先頭 68100eafb96c）で確認しました。
