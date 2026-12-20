# 値型のメモリ配置とコンパイル時の問い合わせ

Status: Accepted

repos:

- naxus-compiler#798dcc7
- naxus-lsp#0095dc4

## 背景

従来は入れ子の struct を親のフィールド列に展開していた。例えば `Inner { value: u64; flag: u8; }` の単体サイズは 16 バイトだが、`Outer { inner: Inner; tail: u8; }` の tail は位置 9 にあった。子を 16 バイトの独立した値として上書きすると tail まで変わる。M17 でフィールドを安全に参照するため、子の先頭の整列と末尾までの占有範囲を保証する。

## 決定

- struct のフィールドは宣言順とし、自動で並べ替えない。[展開](0031-struct-field-expansion.md)と単態化を済ませた具体型で計算する。各フィールドは必要な境界まで切り上げて配置し、末尾も型の最大境界まで切り上げる。子を埋め込む際はパディングを含めて格納する。上の例の tail は位置 16、Outer は 24 バイトになる。
- 長さ 0 の Array は要素の境界を維持し、サイズは 0。struct は 1 バイト以上とする。これにより [List の連続格納](0060-contiguous-list-values.md)で要素間隔 0 と個別確保用の識別値が衝突しない。
- `sizeOf<T>()`、`alignOf<T>()`、`offsetOf<T>("field")` はバイト単位の `int` 定数。最後の引数は直接のフィールド名の文字列リテラルに限る。未知の名前、非対応の型、引数の誤りを共有の意味解析で診断する。汎用定数式や配列長への式の埋め込みは含まない。
- 数値、boolean、string、decimal、対応する Array、Slice、List、Map、具体化した struct と enum を問い合わせられる。ハンドルの指す先の領域は数えない。Slice は先頭ポインタと int の組。配列の間隔は要素の末尾パディング込みのサイズ。List の内部表現は要素型や生成経路による。
- nullable の位置は存在フラグがあればその位置を指す。string と decimal は null ポインタを使う。enum は 64 ビットのタグと、必要な場合に最大の値を収める領域を持つ。値の境界をタグの後と型全体に反映する。内部の番号や個々の選択肢の位置は公開しない。

[M18](0066-scoped-allocators.md) で LP64 の整列上限を 64 バイトに拡張した。以下は M16 時点の決定。

## 明示的な指定

```nx
import { Repr } from 'stdlib/memory/repr';
import { Align } from 'stdlib/memory/align';

@Repr("C")
@Align(16)
struct Vector {
  x: f32;
  y: f32;
  z: f32;
}
```

[デコレータ定義](0055-file-io-and-native-ownership.md)の describe が返す `layout` の値を使う。役割は `"representation"` と `"alignment"`。別名で同じ役割を宣言できる。指定は struct に限り、役割の重複は拒否する。

- `@Repr("C")` は対象 ABI の構造体配置を約束する。固定幅の数値、その正の長さの配列、同じ指定の struct に限る。`int` は C の int64_t に相当する。nullable、boolean、所有型、enum、空の型は初版の対象外。入れ子に指定を暗黙伝播しない。関数の引数と返却の ABI は M19 で決める。
- `@Align(N)` は自然な境界以上の 1、2、4、8、16 に限る。型のサイズ、親の境界、返却領域、ヒープ、List の拡張や取り出しまで整列を保つ。packed、非アライン参照、16 を超える境界は参照・アロケータの設計と合わせて検討する。

## 実装と検証

共有の意味解析でターゲットごとに値の配置を計算する。DI の順序とアリーナの確保方針は別に管理する。[所有権計画](0042-ownership-plan.md)は宣言上のフィールド番号の経路を保持し、コピーや解放の生成時に実際の位置に変換する。JSON のキー順、SQL の列順、Interceptor の実行順は変えない。

LLVM の各出力単位に同じターゲットと型定義を渡す。追加の整列は末尾に要素数 0 の整列用配列を置いて表現する。配置規則を含むコンパイラのビルド識別子とターゲット情報を一括 IR の再利用判定に含める。分割オブジェクトは従来どおり実際の IR とツール条件で照合する。配置変更前の成果物との混在はサポートしない。

CLI の `naxus layout main.nx` で具体型ごとのサイズ、境界、間隔、フィールド位置を表示する。LSP は共有パーサと保存済みプロジェクトから offsetOf のフィールド名を補完する。検証手順と計測条件は[開発記録](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/compiler-next.md#m16-の検証)を参照。
