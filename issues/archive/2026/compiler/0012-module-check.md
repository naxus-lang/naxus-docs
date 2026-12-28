# COMPILER-0012 配布形式の選択でメソッド本体の意味検査が省略される

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #92](https://github.com/naxus-lang/naxus-docs/issues/92) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | 配布形式の選択が意味検査の実行可否を決めていました。 |
| 本人レビュー | |
| 設計検証 | 配布選択前に ModuleMethods で本体を検査する経路と別名経由の author_checks を対応履歴に記録済みです。 |
| 状態 | Resolved |
| 重要度 | High |
| 分類 | 意味解析 |
| 関連工程 | M32.1.2 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-28 |
| 終了根拠 | 相対指定と [paths] の両方で、未使用の依存によらず同じ本体を検査し、誤った戻り値を作者側で拒否しました。 |

## 確認した事実と根拠

int を返す公開メソッドで文字列を返す例に未使用の @naxus/http の Get を加えると check、build、publish が通り、利用側で失敗します。

## 原因の仮説と影響範囲

NativeModule が配布対象外を返すと readMethods に到達しません。

## 改善案

意味検査を先に行い、配布形式の選択と分離します。

## 解決条件と検証方法

未使用 import の有無によらず check と build が同じ位置で拒否し、正しい例が通ります。

内部の [paths] 経由でも同じ宣言なら本体の検査対象が変わらないことを確認します。

## 対応履歴

- 2026-12-28　macOS arm64 の開発 SDK（bcc81ea と作業中の変更）で再現しました。
- 2026-12-28　macOS arm64 の開発 SDK（コンパイラ SHA-256 先頭 `f7756bc0f126`）で再検証しました。`NativeModule.lower` が自パッケージの公開クラスを `ObjectMethods.readMethods` で検査した後に `distribution` を呼びます。`test-public-modules.py` の `author_checks` で未使用の import の有無と戻り値の正誤を組み合わせ、両コマンドの診断を検証しました。
- 2026-12-28　再調査しました。[paths] の @app/bad だけ作者側で誤った戻り値が通過していました。PackageImports.localSources が解決後の所有元でファイルを分類し、ModuleBuild が自パッケージの公開メソッドを ModuleMethods に渡します。プロジェクト外への別名も本体を検査し、配布に含められない入力は build で拒否します。
- 2026-12-28　再検証して終了しました。macOS arm64 開発 SDK（コンパイラ SHA-256 先頭 68100eafb96c）で test-public-modules.py の author_checks、全ワークスペースの check、145 試験、Native 値と依存、定義参照、レジストリ試験に成功しました。
