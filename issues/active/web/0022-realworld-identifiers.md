# WEB-0022 既存データと公開 ID の互換条件が未検証

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #80](https://github.com/naxus-lang/naxus-docs/issues/80) です。

| 項目 | 内容 |
|---|---|
| 種別 | 調査・検証 |
| 状態 | Open |
| 重要度 | Medium |
| 分類 | 識別子・データ移行 |
| 関連工程 | M32.5.2・M27.4・M27.6 |
| 関連リポジトリ | naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

移植元 2a8ad33 の `apps/server/src/shared/utils/id-generator.ts` 7 行と `id-generator.test.ts` 26–42 行には CUID2 の検査があります。アプリ 714e99f の `apps/server/articles/article-sql.nx` 108 行、`auth/session-store.nx` 38 行、`comments/comment-sql.nx` 26 行では UUID を利用する箇所があります。M27.11 の ID 生成 6 件は未検証です。

## 影響範囲

識別子の用途を分けずに一律変更すると外部 URL、参照と既存データに影響します。形式差だけで移行失敗とは判断できません。

## 改善案

アプリで内部主キー、公開 ID、URL、関連キーを棚卸しします。既存値を維持して新規発行分を区別する案と、移植元形式に合わせる案の互換性と移行費用を相談します。既存データの変換を前提にしません。

## 解決条件と検証方法

6 件を用途ごとに対応付け、承認した形式・長さ・一意性と不正値、既存と新規両方の参照、更新・削除、復元、公開 ID と内部値の区別を検査します。
