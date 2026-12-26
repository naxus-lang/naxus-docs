# デスクトップのレビュー

一つの入力イベントについて、共通 ViewPlan、状態更新、OS の編集接続と描画面の所有者、終了時の片付けを追います。

## 比較する責務

[Flutter の構成](https://docs.flutter.dev/resources/architectural-overview) で framework、engine、embedder が扱う入力・描画・OS 接続を比較します。標準部品と独自描画の選択は IME、選択、アクセス可能性の再実装費用を含めます。

## 観測と回帰試験

- 観測する項目は、確定イベント数、再入順、破棄後の配送数、切断後の保持数、描画面の同時使用数です。
- 同一入力列を Web と Native で比較し、標準部品の単体対照を置きます。合成イベント、実機 IME、終了と再生成は別に判定します。

[確認項目](../checklist.md) ・ [最新評価](../reviews/latest.md) ・ [課題一覧](../../issues/README.md)
