# M25.4 言語サーバーの SDK 同梱と VSIX

Status: Accepted

repos: [naxus-compiler#7fcfdb2, naxus-lsp#f296930, naxus-compiler#bd83577]

## 背景

プロジェクトによって使用する SDK が異なる。エディタが別の SDK の型や公式パッケージを読めば、ビルドと診断の結果が食い違う。利用者が開発用リポジトリを clone したり Rust を導入したりせずに同じ解析器を使えるようにする。

## 配布と起動

- [mise の SDK](../compiler/0077-mise-project-cli.md) に `bin/naxus` と `bin/naxus-lsp` を同梱する。SDK のバージョンを両方の `--version` と LSP の初期化応答に反映する。パッケージ作成時に両方の Cargo 依存グラフが同じ `naxus-syntax` を指すことを確認する。
- [VS Code・Cursor 用拡張](https://github.com/naxus-lang/naxus-lsp/tree/f296930/editors/vscode) はプラットフォーム共通の VSIX にする。拡張には TextMate 文法、言語設定、LSP クライアントと権利表示を含める。ネイティブ実行ファイルは SDK で管理する。VSIX は独立したバージョンを持ち、同じリリースに添付する。
- 信頼済みのワークスペースで、フォルダーごとに `naxus.languageServerPath` の絶対パス、`mise which naxus` と同じディレクトリの `naxus-lsp` の順に選ぶ。CLI を検出できなければ PATH を検索する。明示指定が不正な場合や選択済み SDK に LSP がない場合は修正方法を通知する。
- 拡張からツールの自動導入や mise の信頼設定の変更は行わない。制限モードでは言語サーバーを起動しない。設定や `mise.toml` の変更時には再起動できるようにする。

## 解析責務

[ADR 0001](0001-diagnostics-from-naxus-syntax.md) に従い、宣言と型の解決は共有解析器に置く。`editor` feature で補完、宣言位置、型、シグネチャを問い合わせる。通常の CLI ビルドではこの機能を有効化しない。LSP 側で UTF-16 の位置、応答、ファイル監視と診断の通知を扱う。

編集中のバッファでは構文を検査し、意味解析と依存先の読み込みは保存済みファイルを使う。入力中は 120 ms 待ってから解析し、より新しい更新が届いた場合は古い結果を破棄する。開いているプロジェクトとテストの結果をまとめ、診断が変化したファイルだけを通知する。あるファイルの保存やクローズで別のファイルの診断を消さない。

## 開発 SDK の常駐処理

[常駐解析](../../compiler/self-hosting.md#開発-sdk-の常駐解析)は開発 SDK の任意機能です。LSP は選択済み SDK の直下で通信版を確認し、専用の子を標準入出力で管理します。作業ディレクトリから実行ファイルを探索しません。照合には要求 ID と未保存の依存先を含む編集世代を使います。通信障害時は同じ SDK の単発処理に戻します。正常に受け取った言語エラーはそのまま扱います。

## 適用範囲

直接 import した宣言、DI で注入したフィールド、メソッド、構造体フィールド、引数、ローカル変数を扱う。相対パス、`[paths]`、`@naxus` を解決し、[テスト種別](../compiler/0081-application-tests.md) に合わせて候補を絞る。定義のない組み込み API、未完成のコード、間接参照では移動先や推論結果がない場合がある。

エディタではテストコードの補完と診断を提供し、テストの実行には CLI を使う。自動 import、整形、リネーム、参照検索、デバッグ、拡張ストアへの掲載は M25.4 の対象外とする。[配布物の検証記録](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-4-verification.md) を参照。
