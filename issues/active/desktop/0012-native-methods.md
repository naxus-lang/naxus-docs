# DESKTOP-0012 共通 UI のイベント処理から通常の Native ファイル読込処理を呼ぶと生成に失敗する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #30](https://github.com/naxus-lang/naxus-docs/issues/30) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | Desktop では通常の Native 生成とリンク入力を置き換えるため、通常のメソッドを別の生成器が再実装する構造です。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | Desktop と Native のコード生成・リンク |
| 関連工程 | M32.3.0・M32.3.4・M31.20 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

naxus `7f2e31c` の macOS 開発 SDK で、`compiler/examples/store` と `store-desktop` を相対配置を保って複製しました。各変更は元の例から独立して行い、`store-desktop` で `naxus build` と `naxus build --release` を実行しました。元の例は両方で成功しました。

| 変更 | 両構成で最初に出た診断 |
|---|---|
| SearchComponent に `Files` を注入し、クリアボタンの `clear()` で `console.log(this.files.readText("input.txt"))` を実行する | `unsupported desktop method:IoStatus.encoding$.TextEncoding` |
| `examples/text-editor/transfer.nx` を同じ機能に置き、同じボタンで下記を実行する | `unsupported desktop method:Transfer.read$` |
| `store-desktop/main.nx` の mount 直前に `console.log("start")` を加える | `unsupported desktop entry: expected mount followed by return 0.0` |

~~~nx
let input = new Transfer { handle: nx_io_open_text("input.txt", 0) };
console.log(input.read());
console.log(input.finishRead());
~~~

`nx_io_open_text` は `@naxus/io/io-ffi` から読み込みます。対照として通常の Native アプリの `App.run()` で最初の二例を実行しました。どちらも Debug・Release で日本語の本文を読み込めました。Desktop は生成段階で止まるため、実行時の読込と画面反映は未確認です。

## 原因の仮説と影響範囲

`compiler/src/codegen/desktop/desktop-emitter.nx` はアプリの入口を mount と return に制限し、メソッド本体も `desktop-methods.nx` で生成します。`compiler/src/driver/project-build.nx` は Desktop の生成結果があると通常の Native 生成を省き、リンク入力を Desktop 用に置き換えます。診断が出たメソッド内の未対応命令と、生成後に必要なリンク入力は個別に切り分けます。

文書専用の窓を使わない都市検索でも再現します。文書窓のイベントループと画面構成は [DESKTOP-0005](0005-document-composition.md) で扱います。

## 改善案

[ADR 0088 の接続案](../../../adr/compiler/0088-common-ui-ir.md#通常の-native-処理との接続)に沿い、通常の Naxus メソッドと共通 UI IR から生成したイベント処理を一つのアプリで呼び出せるようにします。

## 解決条件と検証方法

- [M32.3.0](../../../ROADMAP.md#m323-デスクトップの統一) で両方の読込例を通常の開発 SDK から Debug・Release でビルド・起動します。ボタン操作で同じ画面に本文を表示し、読込失敗後に操作と再試行ができ、終了時に資源が解放されることを確かめます。
- 文書専用 API、追加リンクや試験用ホストを使わず、通常の Native コードと UI の呼び出し先を確認します。既存の都市検索と通常の Native アプリの回帰も確認します。入口の仕様は M32.1.1 で別に判断します。

## 対応履歴

2026-12-27　通常の Native と共通 UI を使った Desktop の差を再現し、文書画面移行に先立つ課題として登録しました。
