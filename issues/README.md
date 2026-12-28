# 技術課題

全リポジトリの課題を [naxus-docs の GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) に集約します。着手・再開時は [アーキテクチャ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Aarchitecture)、[バグ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Abug)、[本人レビュー待ち](https://github.com/orgs/naxus-lang/projects/1/views/2) から対象の Issue 番号、工程、領域を確認します。終了した課題は再発・重複や判断の経緯を調べる場合に参照します。

## 工程と担当

[工程表](../ROADMAP.md) は仕様の範囲と完了条件を示します。[Milestones](https://github.com/naxus-lang/naxus-docs/milestones) は M29、M30、M32 などの大きな単位で作り、説明欄に目的、主要な工程、完了条件と工程表へのリンクを記載します。細かい工程は Issue の「関連工程」に主担当を先頭にして列挙します。例えば M32.1.2 の担当なら Milestone は M32、Phase は M32.1.2 です。

[Naxus Development](https://github.com/orgs/naxus-lang/projects/1) は組織内の非公開 Project です。公開の Issue 本文・ラベルを正本とし、Project を閲覧できない人も経緯と状態を追えるようにします。Project にも機密情報を載せません。

| Project の欄 | 設定 |
|---|---|
| Area / Phase | 件名の領域名に対応する選択肢（例は Compiler → COMPILER）と主担当の工程 |
| Kind / Priority | 種別と重要度。Issue の英語ラベルにも反映 |
| Cause | バグだけに Implementation、Architecture、Undetermined のいずれかを設定 |
| Review | 分類待ちは Classification、方法待ちは Solution、本人の決定後は Agreed、照会なしは Not required |
| Stage / Status | 本文の状態とボードの進捗。未着手・調査・保留は Todo、実装・検証中は In Progress、終了は Done |

## 種別と管理単位

「種別」は何を確認して閉じるかを表します。「分類」には意味解析や依存解決などの論点を記入します。課題の識別には GitHub の Issue 番号を使います。担当領域や種別が変わっても同じ Issue を更新します。

| 種別 | 対象 | 解決を示す記録 |
|---|---|---|
| [アーキテクチャ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Aarchitecture) | 責務の所有者、依存方向、データの確定時点、変更の波及範囲 | 守る設計条件、対象の入口、変更前後の依存や処理経路、違反を検出できる構造検証 |
| [バグ](https://github.com/naxus-lang/naxus-docs/issues?q=is%3Aissue%20is%3Aopen%20label%3Abug) | 既存仕様や期待動作と観測結果の差。再現確認中は Open または Investigating | 対象版・環境、最小入力と手順、期待値と実測、修正前後の回帰試験 |
| 性能 | 応答時間、生成物サイズ、メモリなどの改善 | 同じ条件での変更前後の測定と採用条件 |
| 機能・移行 | 新機能、実装範囲の拡張、既存実装の移植 | 対応範囲と利用側からの実行結果 |
| 調査・検証 | 仕様の適用範囲が不明な事象、測定不足、運用の成立確認 | 調査条件、判定根拠と未確認の範囲 |

同じ設計違反が別経路に残っていれば、元の設計課題に追記し、終了済みなら再開します。独立して修正と確認ができる不具合はバグとして別の Issue にします。構造検証の成功で関連バグを閉じたり、バグの回帰試験だけで設計課題を閉じたりしません。仕様が未確定なら調査・検証に置き、確認後に同じ Issue の種別を見直します。

### バグの受付

脆弱性の疑いは、[非公開の報告手順](../SECURITY.md)に従います。未公表の内容はタイトル、コメント、添付、Project を含めて通常の課題管理へ転記しません。公開可能な改善と非公開で扱う判断の分け方は[セキュリティの記録先](../security/README.md#記録先)に従います。

全リポジトリ共通の[報告窓口](https://github.com/naxus-lang/naxus-docs/issues/new/choose)から受け付けます。外部の報告には接頭辞を求めません。受付後に担当者または AI が領域と内容を確認し、件名と本文を整えます。担当者は既存の再現条件と照合し、重複は元の Issue に関連付けます。新しい事象は報告を引き継いで管理し、同じ内容の Issue を二重に作りません。秘密情報、個人用パス、未公表のセキュリティ情報は掲載せず、[記録先](../security/README.md#記録先)に従います。

### バグの原因判定

「状態」は再現や対応の進み具合、「原因区分」は発生理由を表します。Confirmed でも原因が未判定の場合があります。登録前に分かる範囲で調査し、修正前に必ず判定します。AI は根拠が揃った場合に限り判定できます。修正量や関連課題の有無だけでは決めません。

| 原因区分 | 判定根拠に残すこと | 対応 |
|---|---|---|
| 実装由来 | 既存の仕様・責務・受け渡す情報で正しい動作を実現でき、誤りを特定した実装内で直せる根拠 | 局所修正と回帰試験。途中で前提が崩れたら修正を止めて再判定 |
| アーキテクチャ由来 | 責務の重複、依存方向、失われる情報などが事象を引き起こす経路 | 修正前に設計を再評価。構造検証と回帰試験を別々に記録 |
| 未判定 | 証拠不足、競合する原因や両者の混在など、本人に判断を求める具体的な論点 | 「本人レビュー」に「待ち」を記入。再現と調査に限る |

**本人レビュー**　未判定は例外なく[本人レビュー待ち](https://github.com/orgs/naxus-lang/projects/1/views/2)に載せます。担当時に Issue 番号、観測事実、両方の解釈、推奨と影響を本人に提示します。本人の明示回答まで分類の確定、修正着手、終了を保留します。他の AI の判断、一括の作業依頼、返答がないことを承認と扱いません。種別変更や別課題で迂回しません。

回答後は「本人レビュー」に `YYYY-MM-DD 結論 回答要旨` を残し、原因区分と判定根拠を更新します。結論は「実装由来」「アーキテクチャ由来」のいずれかです。本人が対応不要・重複と判断したときは未判定のまま結論を「対応不要」または「重複」として Rejected・Duplicate にできます。追加調査の指示なら「待ち」を維持します。再度判断が必要になったら前の記録を対応履歴に移します。初めから実装由来と判定でき、本人への照会がない場合は本人レビュー欄を空にします。

**解決方法の決定**　本人とのレビューは 1 件ずつ行います。分類に合意した段階で「解決方法」に `待ち 未決事項` と書きます。変更箇所・処理の流れ・代案・推奨理由・影響・検証方法を提示し、本人が具体的な方法を選んだら `YYYY-MM-DD 決定 採用案` と本文に詳細を記録します。分類と解決方法を同時に決めても構いません。分類だけの合意や関連する仕様の変更だけで次の課題に進みません。未決なら再開時も同じ課題を続けます。本人が対応不要・重複と確定した場合はその判断で完了します。実装由来で本人への照会がない場合は解決方法欄も空にします。

**設計の再評価**　なぜその構造で不具合が生じたか、責務と依存方向、同じ構造を使う他経路、既存原則で防げるか、設計変更や検査追加の要否を調べます。確認した設計違反は既存の設計課題を関連付け、必要なら再開または新規登録します。バグの解決時は「設計検証」に検査対象・結果または本文の該当記録を記入します。設計課題の終了は別途判定します。

### 設計課題とアーキテクチャ由来のバグの本人レビュー

種別が「アーキテクチャ」の課題と、原因区分が「アーキテクチャ由来」のバグは、どちらも本人と解決方法を決めます。分類済みでも方法が未決なら、[本人レビュー待ち](https://github.com/orgs/naxus-lang/projects/1/views/2)の Solution に登録します。設計課題にはバグ専用の「原因区分」「判定根拠」「設計検証」を記入しません。

| 段階 | 本人レビュー | 解決方法 | ラベルと Project の Review |
|---|---|---|---|
| 本人の回答前 | 方法待ち | 待ち ＋ その課題で決める論点 | `review: solution` / Solution |
| 本人が分類や設計上の論点のみ確認 | 日付・結論・回答要旨 | 待ち ＋ 残る論点 | `review: solution` / Solution |
| 本人が具体策を選択 | 日付・結論・回答要旨 | YYYY-MM-DD 決定 採用案 | `review: agreed` / Agreed |

1. 途中のレビューがあればその課題を続けます。ほかは Classification と Solution を合わせて GitHub の番号が小さい順に 1 件ずつ扱います。未判定のバグは先に原因を判断します。
2. 現行の実装と仕様を照合し、責務の所有者、依存方向、同じ構造を使う経路、変更箇所、代案、推奨理由、影響と検証方法を提示します。既存の改善案や関連 Issue の決定を本人の回答として転記しません。方法が決まるまで調査と提案に限ります。
3. 設計課題の回答は `YYYY-MM-DD 設計確認 回答要旨`、バグは原因区分を結論として記録します。分類の回答が既にあれば保持します。対応不要・重複の場合はその結論と根拠、必要な統合先を記録します。
4. 本人の決定後に各 Issue 本文へ解決方法と検証手順を追記します。設計課題には違反を検出できる構造検証、バグには設計の再評価と事象を再現する回帰試験を記載します。関連する課題は個別に合意・検証します。方法の合意だけでは実装に着手せず、終了もしません。

移行時に終了済みだった課題には判断を遡って記入しません。再開した場合は同じ手順で本人レビューに戻します。

## 登録

管理する課題の件名は `[Compiler] Reject decimal integer literals above the u64 limit` のように、領域名と英語の件名を半角空白で区切ります。領域は `[Common]`、`[Compiler]`、`[Language]`、`[Runtime]`、`[Concurrency]`、`[Packages]`、`[Web]`、`[Desktop]`、`[DBMS]`、`[Tooling]`、`[IDE]` のいずれかです。種別はラベルで示します。

番号は GitHub が発行します。独自の連番は付けません。移行した 99 件だけ、旧資料との照合用に本文の管理表に「旧ID」を残します。例として [#4](https://github.com/naxus-lang/naxus-docs/issues/4) の旧ID は `COMPILER-0004` です。

1. [GitHub Issues](https://github.com/naxus-lang/naxus-docs/issues) の Open と Closed の両方で重複を確認し、同じ事象なら元の Issue を使います。
2. [管理用テンプレート](TEMPLATE.md) の先頭行を件名、残りを本文に使います。英語の件名と短い英語要約に続けて、詳細を日本語で記入します。観測事実、仮説、影響、未検証の条件、解決条件と検証方法を区別します。「関連課題」に `#4 #36` のように Issue 番号を空白区切りで記入します。実際の依存だけを Blocked by に設定します。
3. 種別に応じて `architecture`、`bug`、`performance`、`feature`、`investigation` の一つを選びます。重要度は `priority: critical`（正しさや開発継続に重大な影響）、`priority: high`（手戻り大）、`priority: medium`（品質・性能）、`priority: low`（局所的）から選びます。
4. 本人への照会がある場合、`review: classification` → `review: solution` → `review: agreed` と更新します。分類と方法を同時に決めた場合は直接 agreed に進めます。該当する Milestone と Project に追加し、上表に沿って各欄を設定します。

## 更新と終了

- [並行作業](../development/parallel.md)では編集直前に最新の Issue とコメントを読み直し、他の担当者の記録を保持します。実装からは `Refs naxus-lang/naxus-docs#番号` で参照し、マージによる自動終了は使いません。
- Open、Investigating、Confirmed、In Progress、Verifying、Deferred は未解決です。保留時は再開条件を記入します。状態を変えるときは本文、ラベルと Project を照合します。
- 解決条件を満たしたら Resolved とし、終了日（YYYY-MM-DD）、終了根拠、検証結果、該当する修正コミットを記録して個別に Close します。Rejected は判断理由、Duplicate は統合先を記録します。再発時は同じ Issue を Reopen し、終了記録を対応履歴へ移して終了欄を空にします。
- 更新後は docs 直下で `python3 -B scripts/issues.py github-check` を実行します。GitHub CLI で管理対象の課題を読み、件名の領域名、移行した旧ID と Issue 番号の対応、本文、ラベル、本人レビューと終了状態を検査します。本人の回答内容と Project の照合は担当者が行います。検査は読み取り専用で、GitHub の編集操作自体を制限しません。

## 移行時の記録

2026年12月28日の移行時点で未解決だった課題を以下に残します。旧リンクの参照用に `active/` と `archive/` を保持します。以後の追加・更新・終了は GitHub でのみ行います。`python3 -B scripts/check-links.py` は通信せずに旧記録の整合性と資料のリンクを検査します。

<!-- active:start -->
[アーキテクチャ 22 件](architecture.md) ・ [バグ 24 件](bugs.md) ・ 性能 10 件 ・ 機能・移行 19 件 ・ 調査・検証 9 件

### 移行時の未解決一覧（全 84 件）

| ID | 種別 | 重要度 | 状態 | 課題 | 関連工程 |
|---|---|---|---|---|---|
| [COMMON-0003](https://github.com/naxus-lang/naxus-docs/issues/2) | 調査・検証 | High | Open | 依存照合と配布物の対応を継続的に確認する | M32.8.2・M25・M26・M27.13・M29 |
| [COMPILER-0002](https://github.com/naxus-lang/naxus-docs/issues/3) | アーキテクチャ | Low | Open | UI の役割を追加したときの処理漏れ | M32.2.2・M26.5・M31.4 |
| [COMPILER-0004](https://github.com/naxus-lang/naxus-docs/issues/4) | バグ | High | Confirmed | u64 上限超過の十進リテラルが 0 になる | M32.7.1・M25・M26 |
| [COMPILER-0006](https://github.com/naxus-lang/naxus-docs/issues/5) | アーキテクチャ | High | Confirmed | SSE 単独でも WebSocket 実装と libcrypto がリンク対象になる | M32.7.4・M24・M25.6・M27 |
| [COMPILER-0007](https://github.com/naxus-lang/naxus-docs/issues/6) | 性能 | High | Confirmed | 4,096 バイトの固定長配列を含む戻り値で機械語が急増する | M32.7.4・M14・M25.8・M27.2 |
| [COMPILER-0008](https://github.com/naxus-lang/naxus-docs/issues/7) | アーキテクチャ | Medium | Confirmed | 文字コード変換を使わないファイル操作にも libiconv がリンクされる | M32.7.4・M14・M25.6 |
| [COMPILER-0009](https://github.com/naxus-lang/naxus-docs/issues/8) | バグ | Medium | Confirmed | `List<string>` を持つ構造体の layout が理由を表示せず失敗する | M32.7.1・M25・M27.2 |
| [COMPILER-0011](https://github.com/naxus-lang/naxus-docs/issues/9) | アーキテクチャ | Medium | Open | 解析の入口と停止位置が CLI・エディタで分かれ、診断から出力処理に到達する | M32.1.2・M32.2.2・M25.8・M26.2.9・M30・M31.1.1 |
| [COMPILER-0014](https://github.com/naxus-lang/naxus-docs/issues/10) | アーキテクチャ | High | Confirmed | 間接呼び出しの利用条件を公開定義の生成と照合で別々に計算する | M32.1.2 |
| [COMPILER-0015](https://github.com/naxus-lang/naxus-docs/issues/11) | バグ | Medium | Confirmed | 利用条件違反の診断が別のオーバーロードの呼び出しを指す | M32.1.2 |
| [COMPILER-0016](https://github.com/naxus-lang/naxus-docs/issues/12) | アーキテクチャ | High | Confirmed | 宣言・公開経路・選択済みの呼び出しを各段階が別々に識別している | M32.1.2 |
| [COMPILER-0017](https://github.com/naxus-lang/naxus-docs/issues/13) | バグ | High | Confirmed | 公開メソッドに依存制約を指定すると作者側だけが拒否する | M32.1.2 |
| [COMPILER-0018](https://github.com/naxus-lang/naxus-docs/issues/14) | アーキテクチャ | High | Confirmed | 整数リテラルの型と値を確定する責務が基数別の処理と生成器に分散している | M32.7.1 |
| [CONCURRENCY-0001](https://github.com/naxus-lang/naxus-docs/issues/15) | バグ | High | Confirmed | 自己ホスト版が Channel.close を拒否する | M32.7.2・M21・M25 |
| [CONCURRENCY-0002](https://github.com/naxus-lang/naxus-docs/issues/16) | バグ | Medium | Open | 外側のキャンセルが内側のチャネル待機に届かない可能性 | M32.7.2・M21 |
| [CONCURRENCY-0003](https://github.com/naxus-lang/naxus-docs/issues/17) | アーキテクチャ | Medium | Open | Reactive の購読管理とストリームのあふれ処理の担当範囲を見直す | M32.7.2・M23・M23.5・M24 |
| [DBMS-0001](https://github.com/naxus-lang/naxus-docs/issues/18) | 性能 | High | Open | 記事取引の PostgreSQL 比較に未達条件が残る | M29.5・M29.7 |
| [DBMS-0002](https://github.com/naxus-lang/naxus-docs/issues/19) | 調査・検証 | Medium | Open | 復元時間の測定範囲が限定されている | M29.7 |
| [DBMS-0003](https://github.com/naxus-lang/naxus-docs/issues/20) | バグ | Medium | Open | 記事サーバーのアイドル時に終了した子の回収が遅れる可能性 | M29.6・M29.7 |
| [DBMS-0004](https://github.com/naxus-lang/naxus-docs/issues/21) | アーキテクチャ | High | Confirmed | SQL 文の振り分けが C 側の列挙順と Naxus 側の数値に依存する | M29.9 |
| [DESKTOP-0004](https://github.com/naxus-lang/naxus-docs/issues/22) | アーキテクチャ | High | Confirmed | 同じ子コンポーネントを複数配置できず、子の入れ子も制限される | M32.2.1・M32.3.1・M31.5・M31.13・M30 |
| [DESKTOP-0005](https://github.com/naxus-lang/naxus-docs/issues/23) | アーキテクチャ | High | Confirmed | 文書ウィンドウがイベントループを所有し、共通 UI に編集部品を組み込めない | M32.3.4・M32.3.5・M31.19・M31.20・M30 |
| [DESKTOP-0006](https://github.com/naxus-lang/naxus-docs/issues/24) | 性能 | Medium | Confirmed | 局所的な状態変更でも画面のルートから表示と配置を処理する | M32.3.6・M31.13・M31.14・M31.15・M30 |
| [DESKTOP-0007](https://github.com/naxus-lang/naxus-docs/issues/25) | 性能 | Medium | Confirmed | 画面外の一覧行も保持し、要素の生成・計測・配置が総行数に依存する | M32.3.7・M31.15・M30 |
| [DESKTOP-0008](https://github.com/naxus-lang/naxus-docs/issues/26) | 性能 | Medium | Confirmed | 複数行エディターが本文や幅の変更時に全文を組み直す | M32.3.8・M31.18・M31.20・M30 |
| [DESKTOP-0009](https://github.com/naxus-lang/naxus-docs/issues/27) | 性能 | Medium | Open | メインスレッドでの描画と GPU 完了待ちが入力に与える影響が未測定 | M32.3.9・M31.12・M31.15・M31.20・M30 |
| [DESKTOP-0010](https://github.com/naxus-lang/naxus-docs/issues/28) | アーキテクチャ | Medium | Open | UI の状態管理と編集処理に macOS 側の型が残り、移植範囲が未確定 | M32.3.2・M31.11・M31.13・M31.18・M31.20 |
| [DESKTOP-0011](https://github.com/naxus-lang/naxus-docs/issues/29) | 調査・検証 | Medium | Open | IDE の画面構成に必要な HTML・CSS の追加範囲と検証条件が未確定 | M32.3.3・M31.14・M31.20・M30 |
| [DESKTOP-0012](https://github.com/naxus-lang/naxus-docs/issues/30) | バグ | High | Confirmed | 共通 UI のイベント処理から通常の Native ファイル読込処理を呼ぶと生成に失敗する | M32.3.0・M32.3.4・M31.20 |
| [IDE-0001](https://github.com/naxus-lang/naxus-docs/issues/31) | アーキテクチャ | Medium | Open | 作業コピーと実行結果の取り違えを防ぐ操作が未検証 | M30.1・M30.2 |
| [LANGUAGE-0001](https://github.com/naxus-lang/naxus-docs/issues/32) | バグ | Medium | Confirmed | 仕様にある byteLength と charAt を自己ホスト版が拒否する | M32.7.1・M13・M25・M26 |
| [LANGUAGE-0002](https://github.com/naxus-lang/naxus-docs/issues/33) | 機能・移行 | High | Open | 標準の int を i32 に移行し、符号付き 64 ビットの利用箇所に i64 を明示する | M32.7.1 |
| [PACKAGES-0002](https://github.com/naxus-lang/naxus-docs/issues/34) | バグ | Medium | Confirmed | HttpClient.segment のドット要素で URL の階層が変わる | M32.7.3・M27 |
| [PACKAGES-0003](https://github.com/naxus-lang/naxus-docs/issues/35) | バグ | Medium | Confirmed | HTTP の整数判定前に小数が丸められる | M32.7.3・M27 |
| [PACKAGES-0004](https://github.com/naxus-lang/naxus-docs/issues/36) | バグ | High | Confirmed | 明示した利用先と公開メソッドの実装が矛盾したまま公開できる | M32.1.2・M32.8.1・M25.10・M25.11・M26.1.1 |
| [PACKAGES-0005](https://github.com/naxus-lang/naxus-docs/issues/37) | アーキテクチャ | High | Confirmed | PostgreSQL の SQL 生成と接続ポリシーがパッケージ・コンパイラ・ランタイムに分散している | M32.5.2・M19・M24・M27 |
| [PACKAGES-0006](https://github.com/naxus-lang/naxus-docs/issues/38) | アーキテクチャ | High | Confirmed | HTTP のルーティング・応答規則とストリーム処理が複数の層に分散している | M32.4.1・M24・M27 |
| [PACKAGES-0007](https://github.com/naxus-lang/naxus-docs/issues/39) | アーキテクチャ | Medium | Confirmed | ブラウザの HTTP クライアントの通信・応答規則が共通 JS ランタイムにある | M32.6.4・M32.6.6・M32.7.3・M26.1.4・M27 |
| [PACKAGES-0008](https://github.com/naxus-lang/naxus-docs/issues/40) | 機能・移行 | High | Confirmed | Native から認証先への HTTPS と SSR 用の公開 GET を制御する | M32.4.4・M27.5・M27.9 |
| [PACKAGES-0009](https://github.com/naxus-lang/naxus-docs/issues/41) | 機能・移行 | High | Confirmed | 認証用乱数・署名・公開鍵検証の Native 接続が揃っていない | M32.4.4・M27.5 |
| [PACKAGES-0010](https://github.com/naxus-lang/naxus-docs/issues/42) | バグ | High | Confirmed | 一括 import の対象追加後も古い実装を公開できる | M32.1.2 |
| [PACKAGES-0011](https://github.com/naxus-lang/naxus-docs/issues/43) | バグ | High | Confirmed | 旧 SDK の成果物で API 専用の処理を CLI から呼び出せる | M32.1.2 |
| [PACKAGES-0012](https://github.com/naxus-lang/naxus-docs/issues/44) | アーキテクチャ | High | Confirmed | 読込・増分処理・公開でビルド入力の選択規則が分かれている | M32.1.2 |
| [PACKAGES-0013](https://github.com/naxus-lang/naxus-docs/issues/45) | アーキテクチャ | Medium | Confirmed | 解決済みの依存とリンク要求の解釈が複数の処理にまたがる | M32.1.2・M32.1.3 |
| [PACKAGES-0014](https://github.com/naxus-lang/naxus-docs/issues/46) | 調査・検証 | Medium | Open | ソースなし配布で呼び出し元が検証できる依存制約の範囲を確認する | M32.1.2 |
| [RUNTIME-0001](https://github.com/naxus-lang/naxus-docs/issues/47) | バグ | Medium | Confirmed | 外部時計の起点で 0 ms の期限判定が変わる | M32.7.2・M22.5 |
| [RUNTIME-0002](https://github.com/naxus-lang/naxus-docs/issues/48) | アーキテクチャ | High | Open | JSON の型変換規則がコンパイラとアプリケーション用ランタイムに分散している | M32.7.3・M24・M25.8・M27 |
| [RUNTIME-0003](https://github.com/naxus-lang/naxus-docs/issues/49) | アーキテクチャ | Low | Open | 文字列・List・Map・Decimal の標準ライブラリへの移管可否を機能別に検証する | M32.7.5・M9.5・M13・M25.6 |
| [TOOLING-0001](https://github.com/naxus-lang/naxus-docs/issues/50) | バグ | Medium | Open | LSP の代替探索が別ワークスペースの入口を選び得る | M32.2.3・M25・M30 |
| [TOOLING-0002](https://github.com/naxus-lang/naxus-docs/issues/51) | バグ | Medium | Open | 編集中に配信する診断に文書版が付かない | M32.2.3・M25・M30 |
| [TOOLING-0003](https://github.com/naxus-lang/naxus-docs/issues/52) | アーキテクチャ | Medium | Confirmed | 開発ツール固有のホスト処理がアプリ用ランタイムと同じ場所で管理されている | M32.7.5・M25.8・M26.1.5・M26.1.6・M30 |
| [TOOLING-0004](https://github.com/naxus-lang/naxus-docs/issues/53) | アーキテクチャ | High | Confirmed | Web 成果物の構築に生成 JS の解析・切断・追記が必要 | M32.4.2・M32.8.1・M27.2・M27.9 |
| [TOOLING-0005](https://github.com/naxus-lang/naxus-docs/issues/54) | 調査・検証 | High | Open | 配備先の Linux 向け SDK と実行形式の成立が未検証 | M32.8.2・M25・M27.13 |
| [TOOLING-0006](https://github.com/naxus-lang/naxus-docs/issues/55) | 機能・移行 | High | Open | アプリの target から js を外し、Web のビルドで必要な JS を生成する | M32.1.1・M32.1.3・M32.4.2・M27.2 |
| [TOOLING-0008](https://github.com/naxus-lang/naxus-docs/issues/56) | バグ | Medium | Confirmed | 旧 Rust 解析器が SDK の @Available を引数過多として拒否する | M32.2.3・M32.1.2 |
| [TOOLING-0009](https://github.com/naxus-lang/naxus-docs/issues/57) | バグ | Medium | Confirmed | メソッドの定義参照時に入口のデコレータの import が欠落する | M32.1.2 |
| [TOOLING-0010](https://github.com/naxus-lang/naxus-docs/issues/58) | バグ | Medium | Confirmed | 間接呼び出しを含むモジュールで生成直後の公開定義へ移動できない | M32.1.2 |
| [TOOLING-0011](https://github.com/naxus-lang/naxus-docs/issues/59) | バグ | High | Confirmed | 正常なモジュールの作者にエディタが expected class を報告する | M32.1.2 |
| [TOOLING-0012](https://github.com/naxus-lang/naxus-docs/issues/60) | バグ | Medium | Confirmed | 別のオーバーロードへの定義参照が先頭の宣言位置に重複する | M32.1.2 |
| [WEB-0001](https://github.com/naxus-lang/naxus-docs/issues/61) | バグ | Medium | Open | 変換中のリセット後に通常入力を無視し続ける経路 | M32.6.4・M26.2.7・M27 |
| [WEB-0002](https://github.com/naxus-lang/naxus-docs/issues/62) | バグ | Medium | Confirmed | 無効なフォームで子だけを再び編集可能にできる | M32.6.4・M26.2.7 |
| [WEB-0005](https://github.com/naxus-lang/naxus-docs/issues/63) | 性能 | Medium | Confirmed | RealWorld の文書ごとの SSR 処理で一覧の初期描画が遅れる | M32.8.4・M27.9・M27.12・M27.13 |
| [WEB-0006](https://github.com/naxus-lang/naxus-docs/issues/64) | 性能 | Medium | Confirmed | RealWorld の一覧取得とお気に入り変更で API の応答時間が長い | M32.8.4・M27.6・M27.12 |
| [WEB-0007](https://github.com/naxus-lang/naxus-docs/issues/65) | 性能 | Medium | Confirmed | RealWorld のお気に入り登録で本人照会と記事再取得が画面反映までに直列に入る | M32.8.4・M27.8・M27.11・M27.12 |
| [WEB-0008](https://github.com/naxus-lang/naxus-docs/issues/66) | 機能・移行 | High | Confirmed | Web と API の独立起動と同一オリジン配信が Python に依存する | M32.4.1・M32.4.2・M32.4.3・M27.3 |
| [WEB-0009](https://github.com/naxus-lang/naxus-docs/issues/67) | 機能・移行 | High | Confirmed | Google ログイン開始と本人確認を Python が処理している | M32.5.1・M27.5 |
| [WEB-0010](https://github.com/naxus-lang/naxus-docs/issues/68) | 機能・移行 | High | Confirmed | JWT・Cookie・CSRF の判断と発行が認証中継に残っている | M32.5.1・M27.5 |
| [WEB-0011](https://github.com/naxus-lang/naxus-docs/issues/69) | 機能・移行 | High | Confirmed | RealWorld の動的な初期 HTML を Native で生成できない | M32.2.1・M32.6.1・M27.9 |
| [WEB-0012](https://github.com/naxus-lang/naxus-docs/issues/70) | 機能・移行 | High | Confirmed | 動的 DOM と初期データの再利用が手書きスクリプトに依存する | M32.2.1・M32.6.4・M27.9 |
| [WEB-0013](https://github.com/naxus-lang/naxus-docs/issues/71) | 機能・移行 | High | Confirmed | URL・ブラウザ復帰・入力イベントの処理が Web アプリ外にある | M32.6.4・M27.7・M27.8 |
| [WEB-0014](https://github.com/naxus-lang/naxus-docs/issues/72) | 機能・移行 | Medium | Confirmed | 記事のタグ欄でカンマ区切りとキー操作が移植されていない | M32.6.4・M27.8・M27.11 |
| [WEB-0015](https://github.com/naxus-lang/naxus-docs/issues/73) | 機能・移行 | High | Confirmed | 英日別のビルドと URL 選択が Python の書き換えに依存する | M32.6.5・M27.10 |
| [WEB-0016](https://github.com/naxus-lang/naxus-docs/issues/74) | 機能・移行 | Medium | Confirmed | 記事本文の Markdown 変換が手書き JS と外部字句解析に依存する | M32.6.6・M27.10 |
| [WEB-0017](https://github.com/naxus-lang/naxus-docs/issues/75) | 機能・移行 | Medium | Confirmed | メタ情報・robots・XML サイトマップが Native の公開データと分離している | M32.6.6・M27.10 |
| [WEB-0018](https://github.com/naxus-lang/naxus-docs/issues/76) | 機能・移行 | Medium | Confirmed | OG 画像の生成が Swift と AppKit に限られている | M32.6.6・M32.8.2・M27.10 |
| [WEB-0019](https://github.com/naxus-lang/naxus-docs/issues/77) | 機能・移行 | High | Confirmed | 同意の保存・撤回と解析の送信条件が手書き JS に依存する | M32.6.6・M27.10 |
| [WEB-0020](https://github.com/naxus-lang/naxus-docs/issues/78) | 調査・検証 | High | Open | 27 操作と OpenAPI・公開ドキュメントの対応が未確定 | M32.5.2・M27.6 |
| [WEB-0021](https://github.com/naxus-lang/naxus-docs/issues/79) | 機能・移行 | High | Confirmed | 要求・例外の記録と本番の応答制御に移植漏れがある | M32.5.2・M27.6・M27.11 |
| [WEB-0022](https://github.com/naxus-lang/naxus-docs/issues/80) | 調査・検証 | Medium | Open | 既存データと公開 ID の互換条件が未検証 | M32.5.2・M27.4・M27.6 |
| [WEB-0023](https://github.com/naxus-lang/naxus-docs/issues/81) | 機能・移行 | High | Confirmed | 冪等性記録と期限切れセッションの定期処理が Python 起動に依存する | M32.5.2・M27.4・M27.13 |
| [WEB-0024](https://github.com/naxus-lang/naxus-docs/issues/82) | 調査・検証 | High | Confirmed | 統合試験の対象に認証・配信の代替処理が含まれている | M32.8.3・M27.11・M27.12 |
| [WEB-0025](https://github.com/naxus-lang/naxus-docs/issues/83) | 調査・検証 | High | Deferred | 配備・起動監視・切り戻しを Naxus の成果物で再現できていない | M32.8.5・M27.13 |
| [WEB-0026](https://github.com/naxus-lang/naxus-docs/issues/84) | 機能・移行 | High | Confirmed | 親画面を維持したまま子ルートを切り替えられない | M32.2.2・M32.4.2・M32.6.1・M32.6.4 |
| [WEB-0027](https://github.com/naxus-lang/naxus-docs/issues/85) | 性能 | Medium | Confirmed | 引数付きリンクが変わらない更新でも全ルートを再照合する | M32.1.3・M32.8.1・M32.8.4 |
<!-- active:end -->
