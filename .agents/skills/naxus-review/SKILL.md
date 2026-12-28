---
name: naxus-review
description: Naxus の実装・設計・試験をレビューし、領域横断の技術課題を確認、登録、整理します。
---

# 技術課題のレビュー

未公表の脆弱性が疑われる場合は、公開 Issue に起票・追記する前に[非公開の報告手順](../../../security/README.md#記録先)へ切り替えます。原因判定と本人レビューの内容も同じ非公開範囲に保ちます。

バグは修正前に[原因を判定](../../../issues/README.md#バグの原因判定)します。判断に迷えば [Owner Review](https://github.com/orgs/naxus-lang/projects/1/views/2) の Classification に置き、分類に合意後は Solution にします。両方が決まるまで調査に限ります。再開時は Issue 本文と回答記録を確認します。

責務分離・依存方向・他製品との構成比較は[アーキテクチャレビュー](../naxus-architecture-review/SKILL.md)、防御設計・依存の照合は[セキュリティレビュー](../naxus-security-review/SKILL.md)で確認します。

## 本人と課題をレビューする場合

1. [設計課題とアーキテクチャ由来のバグ](../../../issues/README.md#設計課題とアーキテクチャ由来のバグの本人レビュー)も未決のものはすべて Solution に登録します。分類の合意を推測して記入しません。関連する設計課題とバグは別々に扱います。
2. 直前に未決事項があれば同じ課題から再開します。ほかは Classification と Solution を合わせて Issue 番号の小さい順に 1 件ずつ扱います。原因分類が決まったらその回答を記録します。
3. 発生経路に沿って、どこで何を変更するか、代案、推奨理由、影響、検証方法を示します。仕様判断が必要なら具体例も添えます。設計に由来する場合は責務の所有者、同じ構造を使う他経路、再発を検出する構造検証も含めます。
4. 分類の合意だけでは次の課題に進みません。本人が解決方法を明示的に選ぶまで、調査と提案を同じ課題で続けます。未決事項を「解決方法」に残します。
5. 合意した内容と検証方法を Issue 本文に記録し、Review を Agreed にしてから次に進みます。対応不要・重複の場合は本人の判断根拠と必要な統合先を記録します。合意・実装依頼・解決済みの判定は別々です。

## 調査と記録

1. [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) と [Project](https://github.com/orgs/naxus-lang/projects/1) の Phase、Area で既存の Issue 番号と重複を確認します。履歴調査では Closed も検索します。
2. [担当の特定](../naxus-ecosystem/SKILL.md)に従い、現行実装、試験、仕様、採用条件を照合します。観測結果、仮説、未検証の条件を分けます。
3. [並行作業の手順](../../../development/parallel.md)を守り、[登録方法](../../../issues/README.md#登録)に沿って既存 Issue に追記します。新規の場合は公開可能な内容に限定し、件名を `[Compiler] Short English title` の形式にし、英語の要約と日本語の詳細を記録します。外部報告に領域名がなければ受付後に補います。GitHub の番号で参照し、独自採番はしません。移行分の「旧ID」は維持します。設計違反と不具合は別の Issue として相互参照し、実際に作業を妨げる関係だけを Blocked by に設定します。
4. [検証](../naxus-verify-change/SKILL.md)後に[正式資料の更新](../naxus-update-docs/SKILL.md)を行います。終了日と根拠を記録して Issue を Close し、関連する未解決の Issue は開いたままにします。
