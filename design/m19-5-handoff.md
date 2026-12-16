# M19.5 引き継ぎ — PostgreSQL の C ラッパー撤廃

> 移行完了後の仕様は [DBMS ADR 0004](../adr/dbms/0004-direct-libpq.md)、結果は [M19.5 の検証](compiler-next.md#m195-の検証)を参照。以下は着手時の記録です。

Naxus の開発を継続します。今回は **M19.5（.nx から libpq を直接呼び出す）** の設計から始めます。`naxus-ecosystem` スキルを使用してください。最初の回答ではコード・文書・DB を変更せず、現状調査、設計の選択肢と推奨理由、移行計画、検証方法を提示してください。設計に合意してから実装します。

## 開始時に確認すること

- `/Users/motora/Projects/naxus-lang/` 配下の naxus-docs、naxus-compiler、naxus-lsp の AGENTS.md、README.md、`git status -sb`、`git log -1 --oneline` を確認し、既存の編集を保持してください。
- [M19 の引き継ぎ](m19-handoff.md) は設計前の提案です。M19 完了時の ADR、実装コミット、テストから実際に使える extern 型、所有・借用、エラー処理、対象環境を確定してください。未決の機能は実装済みと仮定せず、M19 へ戻す汎用機能と DB パッケージで扱う処理を分けてください。
- [ロードマップ](compiler-next.md)、[用語集](GLOSSARY.md)、DBMS ADR [接続](../adr/dbms/0001-postgresql-libpq-connect.md)・[トランザクション](../adr/dbms/0002-pg-request-transaction.md)・[スキーマ](../adr/dbms/0003-schema-catalog-query-builder.md)・[直接呼び出し案](../adr/dbms/0004-direct-libpq.md)、[decimal](../adr/compiler/0049-arbitrary-precision-decimal.md)、[外部資源](../adr/compiler/0055-file-io-and-native-ownership.md)、[領域の寿命](../adr/compiler/0066-scoped-allocators.md) を確認してください。DBMS ADR 0004 は M18 時点で Proposed です。

## 現在の経路を追う

M18 の compiler `9f139fb` を調査時の目印とします。以下は compiler リポジトリからの相対パスです。

- `stdlib/db/pg-query.nx` の `PgQuery.many()` は `Json.decode<List<Row>>(this.pg.query(sql))` を使います。`stdlib/db/pg.nx`、`packages/naxus-db-orm/pg-ffi.nx`、`runtime/naxus_pg.c` と照合し、行取得から所有値への変換までのコピー回数と解放箇所を示してください。
- `packages/naxus-cqrs/pg/` の reader-ffi、query-db、query-rows、command-db、旧 PgConnection のコード生成、`src/codegen/pg_tests.rs`、`crates/naxus-syntax/tests/pg_connection.rs` も対象です。`naxus_pg_`、`naxus_pg.c`、libpq のリンク指定を横断検索し、各呼び出し元と代替先を表にしてください。
- 実際の libpq ヘッダと対象バージョンの PostgreSQL 公式資料で、引数、結果、NULL、文字列の長さ、解放規約を確認してください。接続、結果、結果から借りた列、引用済み識別子、Naxus 所有の文字列を分けた寿命図を提示してください。

## 推奨する移行順序

1. **互換性の基準を固定する。** `examples/pg`、`examples/pg-http`、`examples/cqrs-strict` と `scripts/test-pg-isolated.py` から、公開 API、戻り値、エラー、読み取り権限、トランザクション開始・終了の責任を整理します。既存 API のうち JSON を明示的に返すものと、内部でのみ JSON を使うものを区別します。
2. **接続と結果の所有を .nx に移す。** libpq は引き続き使用します。接続と結果の寿命を分け、PQfinish、PQclear、PQfreemem の呼び出し元を決めます。SQL エラー、途中 return、throw、Interceptor、変換失敗、メモリ不足でも解放は一度だけとし、失敗した接続や未初期化値も扱います。接続情報をログに出さないでください。
3. **SQL 実行と行変換を分ける。** 値のパラメータ化、識別子の引用、読み取り専用接続の権限検査を維持します。PQexecParams の入力配列と各要素の寿命、PQgetisnull・PQgetlength・PQgetvalue の扱いを確認します。列名・順序・型の不一致、NULL と空文字、UTF-8、整数範囲、numeric(36,10) の精度、0 行・複数行を検証してください。結果の解放後に使う値は事前に所有値へ変換します。
4. **型付き取得から中間 JSON を外す。** 通常の .nx パッケージで完結する案と、汎用的なコンパイル時の変換生成を併用する案を比較してください。PgQuery.many、boundRows、scalar、CQRS、旧 PgConnection への影響を個別に示します。アプリ側に PGresult や手動解放を露出しない案を優先します。
5. **全経路の移行後に撤去する。** `runtime/naxus_pg.c`、不要な外部宣言、専用リンク設定、生成コードの旧シンボル参照を取り除き、libpq 自体への依存は残します。新しい C ラッパーへの置き換えで完了扱いにしないでください。

## 合意後の完了条件

- DB の実行検証は **`mise run aot-pg-isolated` のみ**。既存 DB を変更しません。旧ラッパーを削除した状態で記事の作成・参照・更新、読み取り権限、識別子の引用、CLI・HTTP の commit と失敗時の rollback を確認してください。SQL エラー、変換途中の失敗、結果解放後の値の使用を含めます。
- 解放回数とリーク、ASan・UBSan、失敗注入、compiler・LSP のテスト、非 DB アプリのリンク依存を確認してください。旧版と同じデータを使い、DB 往復を含む時間と行変換単独の時間を分けて測ります。確保回数、総バイト、ピーク、コンパイル時間も記録し、共通最適化を揃えて比較してください。
- 不要な cargo clean は行わず、DBMS ADR 0004、用語集、ロードマップ、パッケージと compiler の README、必要な診断と LSP を同期してください。コミット・プッシュは別途指示を受けてください。

## M19 初版で確認できた境界（2026-12-17 追記）

- [ADR 0067](../adr/compiler/0067-c-abi.md) と [検証記録](compiler-next.md#m19-の検証)を参照。M19 の変更は記録時点で未コミット。作業開始時の HEAD と差分を確認する。
- compiler の `scripts/ffi/pq-ffi.nx` は現行 16 関数に PQgetisnull と PQgetlength を加えた宣言例。`scripts/ffi/main.nx` では実際の PGresult から借用した列を読み、必要な列だけを所有 string に変換した。テスト用の fixture_rows は DB パッケージには含めない。
- `mise run aot-ffi-libpq` は接続を作らない。macOS arm64 と libpq 19.0 で検証した。Linux x86_64 の実行、実接続、SQL、権限、rollback、decimal、行マッピングはこのテストでは検証していない。
- `@Lifecycle()` は実際にハンドルを保持する共有 class に必要。現在の PgAdapter と Pg の責任分担を検討する。private な `NativeHandle<Conn>?` は取得関数から直接代入し、null 代入で解放できる。失敗した非 NULL の接続も所有する。ローカルから別の所有場所へのハンドル移動は未対応。
- ローカルの `NativeHandle<Result>?` は NULL 側で return または throw する。列の借用が残る間は同じ結果への別の C 呼び出しを拒否するため、NULL 判定・長さ取得を先に済ませる。unsafe 内で cByteAt を使う場合は列の範囲を呼び出し元で保証する。cCopyBytes は UTF-8 を検査する。クライアントの文字コードも確認する。
- `CStr` 引数には string を直接渡す。テキストパラメータには `cStrings(value, null, "")` のように固定件数を指定する。可変件数の List からの変換は未対応。@CountedBy は配列の件数を検査する。CBytes に付随するバイト長は呼び出し側で正しく渡す。PQescapeIdentifier の返却は専用資源型で所有し、unsafe 内で cCopyOwned により複製する。解放元は PQfreemem のままにする。
- C ヘッダの自動取り込みは未対応。宣言例の状態型と Oid の幅・符号は対象ヘッダで確認する。DB の実行は引き続き `mise run aot-pg-isolated` のみ。
