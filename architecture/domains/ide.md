# IDE のレビュー

同じ相対パスを含む複数ルートと未保存の作業コピーを起点に、編集、実行、差分確認、反映の対象を追います。

## 比較する責務

VS Code の [複数ルート](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces) と [TextDocument の版](https://code.visualstudio.com/api/references/vscode-api) を比較します。業務機能の表示と物理ディレクトリを使い分け、表示名から独立して対象を識別します。

## 観測と回帰試験

- 観測する項目は、ルート・文書版・実行対象の取り違え、失効した結果の適用数、確認操作数です。設計段階では計測可否も記録します。
- 同名ファイル、未保存編集、取り消し、古い実行結果、二重送信で人が対象を確認できるかを試します。設計レビューと実装試験を区別します。

[確認項目](../checklist.md) ・ [最新評価](../reviews/latest.md) ・ [課題一覧](../../issues/README.md)
