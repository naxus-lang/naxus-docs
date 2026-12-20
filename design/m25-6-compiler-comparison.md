# 変更の検証の参照先

<a id="m256-コンパイラ構成の比較評価"></a>
<a id="m2569-の最終評価"></a>
<a id="alpha-の現状と-m256-の見込み"></a>
<a id="一つの演算を追ってみる"></a>
<a id="各コンパイラから取り入れる点"></a>
<a id="go-からはコマンドとコンパイル処理の分担"></a>
<a id="rust-からは各段階でそろった名前と検査結果の参照方法"></a>
<a id="clang-からは-llvm-生成の状態管理と-ide-の独立性"></a>
<a id="gcc-からは言語固有の変換と共通処理を分ける判断"></a>
<a id="m256-の設計に反映した点"></a>
<a id="1-検査結果のどの部分を誰が使うかを決める"></a>
<a id="2-コマンドラインの解釈を一か所にする"></a>
<a id="3-llvm-のファイル分割と状態の分離を別々に進める"></a>
<a id="4-最小限の構成から増やす"></a>
<a id="どの段階で構成を採用できるか"></a>

[現在の資料](../development/testing.md) · [機能別索引](../README.md) · [移行前の版](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-6-compiler-comparison.md)
