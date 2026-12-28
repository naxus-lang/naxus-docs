# アーキテクチャレビュー

変更の責任者と契約を追い、機能の追加で別の領域の規則まで書き換える必要があるかを確認します。[初回を含む最新の全体評価](reviews/latest.md) と [未解決の設計課題](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Aarchitecture) を分けて管理します。対応状況の正本は [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) です。

## 実装時の入口

開始・再開時は下表から担当の行を選び、[確認項目](checklist.md) と該当する領域だけを開きます。変更した契約の利用側にも確認範囲を広げます。工程の途中で基準が更新された場合は次の区切りで参照します。作業中のブランチに資料を取り込む必要はありません。

| 担当 | 読む領域 | 最初に確かめること |
|---|---|---|
| Web・API 統合（M27） | [Web](domains/web.md)・[パッケージ](domains/packages.md) | 機能内の画面と API の契約、SSR と JS の一致、公開名と内部実装の境界 |
| DBMS（M29） | [DBMS](domains/dbms.md) | SQL の追加で変更する共通定義、失敗時の取引状態、永続形式との互換性 |
| デスクトップ（M31） | [デスクトップ](domains/desktop.md)・[Web](domains/web.md) | 共通のイベント列、IME 確定と取消、OS 固有の寿命管理 |
| 言語・処理系 | [言語](domains/language.md)・[コンパイラ](domains/compiler.md)・[ランタイム](domains/runtime.md)・[並行処理](domains/concurrency.md) | 規則の定義元、検査から生成への依存、標準ライブラリに委ねられる処理 |
| 配布・開発環境 | [共通](domains/common.md)・[ツール](domains/tooling.md)・[IDE](domains/ide.md) | プロジェクト、SDK、作業コピー、実行結果の識別 |
| 独立したセキュリティ確認 | [専用スキル](../.agents/skills/naxus-security-review/SKILL.md)・[運用](../security/README.md) | 実装側が確定した差分で、外部入力、権限、依存、配布物に関わる変更を確認 |

## 三つの実装と独立したレビュー

実装担当は担当する変更と通常の検証を続けます。独立した確認は確定したコミットを読み、[並行作業の手順](../development/parallel.md)に沿って SDK・出力・DB を分離します。実装中のファイル、索引、ブランチを操作しません。再現条件と該当 ID を次の工程へ渡し、担当者の作業を自動的に差し替えません。緊急性の高い問題は影響と確度を区別して所有者に報告します。詳細な防御情報の扱いはセキュリティ側の手順に従います。

## レビューの更新

- 差分確認では[原則](principles.md)と担当領域に絞ります。構造変更、工程の節目、横断依頼では[専用スキル](../.agents/skills/naxus-architecture-review/SKILL.md)と[測定手順](metrics.md)を使います。全体評価は 11 領域を一巡した時に更新します。
- 全体評価を更新する時は従来の `reviews/latest.md` を `reviews/archive/YYYY-MM-DD.md`（旧評価日、同日なら連番付き）へ移し、移動後の相対リンクを直して新しい最新版と一緒に検証します。通常は過去版を検索せず、傾向調査時だけ対象版を指定します。
- 同じ設計違反は既存の設計課題で扱います。[動作上の不具合](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Abug)は別の Issue として関連付け、設計条件と動作を独立して検証します。解決条件を満たしたら終了日と検証根拠を記録し、[課題の更新と終了](../issues/README.md)に従い個別に Close します。比較で得た提案は採用時に仕様と ADR に反映します。
