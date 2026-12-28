# セキュリティ

[初回の全領域レビュー](reviews/2026-12-26.md) ・ [防御設計の原則](principles.md) ・ [領域別チェックリスト](checklist.md) ・ [依存関係](dependencies.md) ・ [配布判定](release.md) ・ [専用スキル](../.agents/skills/naxus-security-review/SKILL.md)

## 確認する時期

| 時期 | 確認する内容 |
|---|---|
| 変更時 | 変更した境界と利用側の両方で安全性の条件を確認し、既存の回帰試験を選びます。 |
| 毎週・依存更新時 | 公開アドバイザリの更新、固定版、配布対象、更新後の再照合を確認します。 |
| 毎月 | 11 領域を一巡し、前回の未確認事項と解決済みの対策を再確認します。 |
| 工程完了時 | 設計判断、実装、対象 SDK、試験の対応を確認します。 |
| 配布前 | 配布候補そのものの判定を記録します。 |

これは実施の目安です。自動実行の設定は含みません。通常は最新の記録と対象領域を確認し、過去の報告は差分が必要な場合に限って参照します。

## 記録先

全製品の非公開報告の受付と GitHub Security Advisory の管理・公表を [naxus-lang/naxus-docs](https://github.com/naxus-lang/naxus-docs/security) に集約します。製品側の `SECURITY.md` はここへの案内です。製品ごとに受付を有効にしたり、同じ案件の下書きを複数のリポジトリに作ったりしません。

- 公開可能な判断と集計を `reviews/YYYY-MM-DD.md` に記載し、このページの最新リンクを更新します。対象版、検査日、試験の範囲、未確認事項、再確認条件を残します。
- 公開できる改善事項は[技術課題](../issues/README.md)の担当領域へ登録します。既存の Issue を優先します。解決・重複・対応不要の判断後は終了日と根拠を記録し、公開可能な範囲で [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) を更新します。
- 未公表の脆弱性の疑いは[非公開の報告窓口](../SECURITY.md)で扱います。公開 Issue、Project、公開コミット、CI ログに内容や下書きのリンクを載せません。解決前の内容を既存の公開課題へ追記しません。
- 依存の一致や要調査の集計だけで Advisory を作成しません。詳細な照合結果は管理者が指定したアクセス制限付きの場所で扱います。ローカルの一時記録は Git 管理外の `.work` に置き、権限を所有者に限定します。権限や非公開の宛先が未確認なら外部に送信しません。

## 非公開報告と下書き

1. 報告者は[報告手順](../SECURITY.md)に従います。管理者は同じ案件が届いていれば既存の報告で対応し、重複して下書きを作りません。内部レビューから新たに管理する案件には、管理者またはセキュリティ管理者が非公開の下書きを使います。
2. 対象製品、影響する版、確認済みの影響、未確認事項、対応と検証結果を案件ごとに記録します。対象パッケージには実際に影響を受けるものを記入します。認証情報、個人情報、実データ、生ログは添付しません。閲覧者を必要な関係者に絞ります。
3. 公開時期、修正版、回避策、公開する範囲を本人と確認します。下書きの作成、協力者の追加、CVE 申請、公表は個別に判断し、自動で行いません。公表後は公開された Advisory を参照します。対応不要・重複の場合も判断根拠を非公開で記録します。

Advisory は作成先のリポジトリに属します。修正するコードが別のリポジトリにある場合は、その製品の保守担当者と修正の非公開作業先を確認します。製品側の公開ブランチや通常のプルリクエストに未公表の内容を載せません。

### GitHub CLI

[GitHub CLI の gh api](https://cli.github.com/manual/gh_api) で[報告受付の設定](https://docs.github.com/en/rest/repos/repos#check-if-private-vulnerability-reporting-is-enabled-for-a-repository)と[Advisory の管理](https://docs.github.com/en/rest/security-advisories/repository-advisories)を行えます。製品の作業ディレクトリから実行する場合も送信先は `naxus-lang/naxus-docs` に固定します。次の例は受付の有効・無効だけを読み取ります。

~~~sh
gh api "repos/naxus-lang/naxus-docs/private-vulnerability-reporting" --jq .enabled
~~~

以下は実際に送信する操作です。必要なものだけを選び、送信先・権限・承認を確認します。リクエストは Git 管理外の所有者だけが読める JSON ファイルに用意し、本文をコマンド引数やログに残しません。通常の更新では `state` を指定せず、公表操作を分離します。

| 目的 | コマンド |
|---|---|
| 報告者が管理者へ非公開で送信 | `gh api -X POST "repos/naxus-lang/naxus-docs/security-advisories/reports" --input "${REPORT_JSON:?}" --silent` |
| 管理者が非公開の下書きを作成 | `gh api -X POST "repos/naxus-lang/naxus-docs/security-advisories" --input "${DRAFT_JSON:?}" --jq .ghsa_id` |
| 管理者が既存の下書きを更新 | `gh api -X PATCH "repos/naxus-lang/naxus-docs/security-advisories/${GHSA_ID:?}" --input "${UPDATE_JSON:?}" --silent` |

受付設定の `false` と、権限不足・未対応などによる取得失敗を区別します。送信結果が不明なら同じ操作を繰り返さず、権限のある管理者が GitHub 上の記録を確認します。
