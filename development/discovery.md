# AI の探索精度と読み込み量

以前の Alpha 比較とは分けて、同じ compiler の版とモデルを使い、資料の変更前後で各課題に独立した読み取り専用セッションを用意します。事前に正解と対象範囲を固定し、回答者に評価表を渡しません。

一覧、検索、行範囲の参照、機能別案内を合わせて最大 12 回、1 回の本文は 3,900 文字までとします。最初の実装と試験の候補を一度だけ記録し、追加調査後に根拠と変更予定を回答します。

## 過去の比較と採点対象

| 課題 | 初回の実装先（Alpha → 現行） | 初回のテスト（Alpha → 現行） |
|---|---|---|
| `u8(1) >> 8` の診断 | `sem/types.rs` → `sem/types/binary.rs` | `tests/primitives.rs` → `spec/primitives.spec.rs` |
| 符号の異なる右シフトの LLVM 命令 | `src/codegen/numeric.rs` → LLVM の `src/numeric.rs` | `scripts/test-values.py` → LLVM の `spec/numeric.spec.rs` |
| `--parse-jobs` の上限と CLI の境界値 | 両版とも `program/load/parallel.rs` | `scripts/check-parallel.py` → **誤り** `src/cli/commands/compile.test.rs` |
| 個別の `await` の再開情報に項目を加える | `sem/flow.rs` → `sem/async_flow/resume.rs` | `scripts/check-m22.py` → LLVM の `src/async_flow/resume.test.rs` |

上表は以前の測定結果です。次回の正解は現行のソースに固定します。

[過去の測定表](https://github.com/naxus-lang/naxus-docs/blob/c28f431c93add17a60a28dd4572b491ba28caffb/design/m25-6-final.md#正答率と読み込み量)では初回の実装先は 4/4、試験は 3/4 です。CLI 境界値は `scripts/architecture/test-jobs.py` が正解です。

初回・最終の正答数、無関係な変更予定、検索で見たファイル数と明示的に開いた数、返却文字数を課題別に比較します。案内・スキルの文字数を別記し、合算も出します。文字数からトークン数を断定しません。未使用の課題も別に評価します。通常の調査で計測・自己ビルドを起動せず、現状値と Alpha 比較、再測定の要否を区別できることも確認します。

## 調査を終える条件

[担当の探索](../.agents/skills/naxus-ecosystem/SKILL.md)では、実装の分岐と直接の試験の期待値を照合します。診断文や上限の変更では、旧表記や定数の参照先を言語をまたいで確認します。変更範囲とその理由を説明でき、結論に影響する疑問がなければ終了します。追加調査は「SDK が同じ定数を参照するか」など、変更対象を左右する疑問に絞ります。資料と実装が食い違う場合は根拠を確かめ、解消できない点を明記します。

[変更の検証](../.agents/skills/naxus-verify-change/SKILL.md)を依頼された場合は、調査後に必要な試験を実行し、実行結果と未確認範囲を報告します。

## 再評価の方法

各条件で課題ごとに新しいセッションを使い、複数回測定します。両リポジトリの AGENTS と担当探索スキルも本文に含め、最初の候補登録までと、その後の根拠確認に使った量を分けます。探索上限に達した回数も記録します。調査を短くした場合は、正解のファイル名だけでなく、該当する実装と試験の本文がログにあり、回答の根拠を裏付けることも確認します。正解表とログは回答者に渡さず、作業記録は Git 管理外の `.work/` に置きます。

追加の課題には複数生成物の公開失敗からの復元と、オーバーロードの具体型別の記録・解析間の分離を使えます。案内の役割名と参照先の整合は compiler で `mise run check-architecture` を実行して確認します。案内に正しい候補があるかと、初見で選べるかは独立に判定します。
