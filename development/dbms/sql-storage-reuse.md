# M29.2〜4で高速化した保存処理の利用状況（変更前）

書き手の再利用と複数取引分の書き戻しを導入した後の判定は、[M29.2〜6 の高速化と現行サーバーSQLへの適用状況](sql-optimization-inventory.md)を参照してください。

サーバーSQLで書き込み用の子を再利用する前の調査です。変更後の実装と計測結果は[現行の処理時間の内訳](sql-current-steps.md)に記録しました。

2026年12月27日。M29.10.2.5 の [変更前の測定値](sql-before-writer-p99.md)と同じ実装を調べました。**3つとも主キー索引と部分更新を使っています。サーバーSQLと組み込みSQLは、変更を確定するたびに本体への書き戻しが終わるまで待ちます。組み込みKVはログを同期してから成功を返し、後続の書き込みや終了時に本体へ反映します。**

## どこまで再利用しているか

通常の永続保存が対象です。組み込みSQLと組み込みKVのメモリ・一時保存も同じ木を使いますが、`src/engine/transaction/group.h` の `finish_group` で `transient_prepare` に進み、永続用のログ同期を行いません。

| 確認項目 | サーバーSQL | 組み込みSQL | 組み込みKV |
|---|---|---|---|
| M29.2 主キー索引、値の分離、変更した経路の書き換え | 使用 | 使用 | 使用 |
| M29.3 取引単位の一括確定と復旧 | 変更列を1件のログに集約 | サーバーSQLと共通の WAL 形式を使用 | 取引ごとにログを同期。複数取引をまとめて書き戻す場合に専用形式を使用 |
| M29.4 世代の保護と競合判定 | 読取世代を固定し、確定前に公開ファイルと両ログを再確認 | 保存先を排他所有し、DB ID と世代を照合 | 保存先を排他所有し、明示取引の DB ID と世代を照合 |
| 操作間で保持するもの | 待受・接続。v5 の自動確定 SELECT は条件付きで読取用の子と索引キャッシュを再利用。更新用の子は毎回起動 | 同一プロセス内でファイルと管理情報、読取用の索引キャッシュを保持 | 同左。さらに範囲取得時に値をキャッシュし、単一取得でも利用可能 |
| 本体への書き戻し | 確定ごとにスレッドを起動して完了を待つ | 確定ごとに呼び出し元で完了まで処理 | 128取引または変更領域・ログのどちらかが4 MiBに達すると、後続の書き込みで分割処理。終了時に残りを処理 |

## 当時の9条件との違い

[macOSで挿入・更新・削除の3規模すべてでp99が短かった測定](platform.md)では、常駐プロセスに1取引1,000件の専用命令を送りました。[原票](platform-events.csv)で各区間の時間が正の取引を数えました。最後に残りを書き戻す処理は計時外です。

| 操作 | 取引数 | WAL 同期 | 本体への書き戻しを開始 | 前の書き戻しの完了を確認 |
|---|---:|---:|---:|---:|
| 挿入 | 300 | 300 | 24 | 18 |
| 更新 | 300 | 300 | 21 | 21 |
| 削除 | 300 | 300 | 19 | 19 |
| 合計 | 900 | 900 | 64 | 58 |

完了確認には既に終了したスレッドの回収も含みます。長時間待った回数ではありません。DBMS `ca0649c` の `bulk/platform_probe.py`、`bulk/managed_native.py` と `bulk/tree-wal.h` で、`wal-elastic` の命令6〜8と最後の命令9の区別を確認しました。

**この違いはSQL実装より前からあります。** [M29.2〜4の統合時の判断](../../adr/dbms/0021-tree-transactions.md)で、別プロセスに渡す取引では公開とログ回収を待つようにしました。`04a37ce` の `bulk/src/transaction/group.h` に既に `log_edit → checkpoint → join_cut` があります。[統合後の性能回帰](integration.md#性能回帰)も従来の専用命令で測っています。M29.9.2 の `6bf834a` からサーバーSQLの自動確定もこの取引処理を使います。従って当時の9条件からサーバーSQLの経年変化は判定できません。

## 変更前のコードで確認した分岐

以下のパスは naxus-dbms 直下からの相対パスです。

1. **共通の索引と変更処理**　`src/engine/transaction/tree-operations.nx` の `servePaged` が読取と挿入・更新・削除を振り分けます。`src/engine/` の `insert/insert-tree.nx` にある連続区間のコピー、`update/update-tree.nx` の値参照の差し替え、`delete/delete-tree.nx` の単一削除は入力と葉の条件に応じて3つとも使えます。空き領域の再利用も共通ですが、他の読み手が世代を保持中は追記に切り替えます。SQL の主キー等値更新・削除は `src/sql/rows/rows.nx` で上下限を同じキーにします。
2. **ログの書き方**　`src/engine/wal/tree-wal.h` で `elastic` が真でも、`wal_end` は取引中なら `finish_operation` に進み、従来の操作別の書き戻し延期判定を通りません。3つとも単独の変更でも取引にまとめます。`log_edit` ではサーバーSQLの取引はヘッダーと本文を別々に書き、組み込みSQLと組み込みKVの取引は連結して書きます。いずれも同期はログ1件につき1回です。当時のファイル入力専用の最適化は、メモリで組み立てた変更列には適用されません。
3. **サーバーSQL**　通常の自動確定で1行を変更して成功する場合、`src/sql/catalog/catalog.nx` の `snapshot` から読取用に1回、`src/sql/transaction/transaction.nx` の `publish` から確定用に1回、`src/sql/storage/bridge.h` の `sql_launch` が `fork` します。明示取引では BEGIN で読取用を起動し、変更があるときだけ COMMIT で確定用を起動します。`src/engine/transaction/group.h` の `finish_group` は確定前の再検査、ログ同期、変更ページ同期、公開、ログ回収の後に成功を通知します。
4. **組み込みSQL**　`src/embedded-sql/cursor.h` から `tree.c` の `esql_tree_page` を最大15行ずつ呼び出します。確定時は `esql_tree_apply` が毎回 `flush_close` で書き戻します。[永続方式の確定処理](embedded-sql.md#永続方式の確定と復旧)では、1取引分の NWR5 を同期して NXH3 を公開します。
5. **組み込みKV**　`src/embedded/engine.c` の `embedded_next` から同じ木を操作します。`resident.h` と `checkpoint.h` が書き戻しを分割します。複数取引の継続ログ NXK6 と管理形式 NXK1 は[組み込みKV固有](../../adr/dbms/0030-embedded.md)です。これをそのままSQLに移すと旧サーバーSQLで復旧できなくなります。

## 差が分かっている区間と未計測の区間

- [サーバーSQLの主キー検索](sql-before-writer-steps.md)は4,096行、2,048文の診断平均で、実行13.20 µs のうち子での範囲処理は1.71 µs、世代確認と固定は5.38 µs、送受信と待ちなどの残りは5.01 µs、親側の評価等は1.10 µs です。世代解放は別に4.04 µs です。これらは更新の所要時間には使えません。
- [同じ4,096行の測定](sql-view-range-operations.csv)でサーバーSQLの4件取消も p50 が1,348.31 µs、PostgreSQL は50.21 µs です。取消では変更を永続化しないため、確定時の同期だけでは差を説明できません。4件確定とは別標本で、分位値の差から同期時間を求めることはできません。
- 1件更新の子の起動・初期化・回収、行と索引の検査、ログ追記・同期、変更ページの書き戻し・公開・ログ回収の個別時間は未計測です。原因の大きさを判定するにはサーバーSQLでこの内訳を同じ要求ごとに計時する必要があります。最新世代の保証、元 DB の保護、一括確定、結果不明時の再送禁止は維持します。正式採用は操作ごとに PostgreSQL 同等以上が条件で、引き続き保留です。

## 照合手順

専用の naxus-dbms 直下で実行します。基準は `13e3fba` に M29.10.2.5 の作業差分を含む版です。保存済みの一括測定のソースと原票に差がないことを確認しました。DB の起動と再測定は行っていません。

```sh
diff -qr src .work/sql-opt8/full/current/src
diff -q .work/sql-opt8/full/csv/operations.csv ../naxus-docs/development/dbms/sql-view-range-operations.csv
git show ca0649c:bulk/tree-wal.h
git show 04a37ce:bulk/src/transaction/group.h
git show 6bf834a:src/sql/storage/bridge.h
git show 6bf834a:src/engine/transaction/group.h
awk -F, '$1=="Darwin" && $4=="elastic" {
  n[$3]++
  syncs[$3]+=($13+0>0)
  starts[$3]+=($14+0>0)
  joins[$3]+=($15+0>0)
} END {for (k in n) print k,n[k],syncs[k],starts[k],joins[k]}' ../naxus-docs/development/dbms/platform-events.csv
```
