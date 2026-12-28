# TOOLING-0009 メソッドの定義参照時に入口のデコレータの import が欠落する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #57](https://github.com/naxus-lang/naxus-docs/issues/57) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | 定義照会用に絞った import の集合を、入口の装飾も必要とする検査に渡しており、部分読込と検査の前提が異なります。 |
| 本人レビュー | |
| 設計検証 | |
| 関連課題 | COMPILER-0011 |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | エディタの部分読込 |
| 関連工程 | M32.1.2 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

Reader を注入する App に @ApiApplication() を付けると、型は .nxi を参照できますが this.reader.make() の定義が null になります。naxus-editor の inspect では実際に import 済みの ApiApplication に missing application import が出ます。デコレータを外し import を残した対照は成功します。

## 原因の仮説と影響範囲

EditorSource.memberImport と Loader.resolve は受信型の import に限定しますが、Loader.configured は入口デコレータを解決します。ワークスペースの選択や文書版の問題とは独立しています。

## 改善案

部分読込で必要な入口宣言の依存も解決します。診断を省略せず、無関係なサービスまで読み込まない条件を保ちます。

## 解決条件と検証方法

CLI、単発 editor、LSP で3種類の入口、別名、実際の import 欠落を比較します。通常のメソッド、引数型、import の定義位置と、不要な依存を読まないことを確認します。

## 対応履歴

- 2026-12-28　macOS arm64 の開発 SDK（bcc81ea と作業中の変更、コンパイラ SHA-256 先頭 f7756bc0f126）で再現しました。
