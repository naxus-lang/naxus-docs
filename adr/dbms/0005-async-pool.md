# HTTP から使う非同期 PostgreSQL プール

Status: Accepted（M24 初版）

repos: [naxus-compiler#5f0ff06]

## 境界

[ADR 0004](0004-direct-libpq.md) の同期 Pg と QueryDb は既存コード用に残す。[M24](../compiler/0076-web-application.md) は `packages/naxus-db-orm/async` の Pg と Transactional を選択して使う。型付きの行変換は既存の PgRows を使い、PGresult は既存の NativeResource による PQclear で解放する。非同期 I/O の駆動、排他、接続の状態遷移、キャンセルのためにパッケージ内に C 実装を置く。コンパイラは libpq の型や SQL の規則を解釈しない。

```ts
@Transactional()
@Post("/pair")
async pair(req: HttpRequest) {
  await this.pg.bound("INSERT INTO messages(body) VALUES ($1)", req.body);
  await Task.sleep(5);
  await this.pg.bound("INSERT INTO audit(body) VALUES ($1)", req.body);
  return Http.ok("ok");
}
```

アプリ共有の Pg を注入し、トランザクションの入口には TransactionInterceptor も注入する。通常の呼び出しには scalar、execute、bound、query<T>、queryBound<T> を await する。初版のパラメータは文字列1個まで。信頼できる単一の SQL 文を使い、トランザクション制御はフックに任せる。自動再試行はしない。

## 接続の所有とキャンセル

- アプリが接続プールを一つ所有する。起動時に1本を検査し、上限まで必要に応じて増やす。Read／Write の分配、SQL 統計に基づく振り分け、レプリカ選択、同じ接続へのパイプラインは導入しない。
- 待機者数と取得期限を制限する。返却時に先頭の待機者を通知し、後着の処理による追い越しを防ぐ。待機中や libpq 呼び出し中はプールの mutex を保持しない。上限超過と取得タイムアウトは HTTP 503。待機中の切断で待機列から外す。ワーカーが1本の場合は同じワーカーで待機している要求の再開時刻を更新する。ロック保持中に再開しない。複数ワーカーではパイプで通知する。通知用のパイプは空の状態を確認して最大16組までプールに保持し、終了時に閉じる。
- 単発の SQL は PGresult を受け取るまで1本を排他的に使う。明示的なトランザクションは要求ごとの記録に貸出を固定する。異なる注入先も同じ記録を使用し、await 中も別の要求に渡さない。配信ハンドラー全体の Transactional は診断する。
- PQconnectStart／Poll、PQsendQueryParams、PQflush、PQconsumeInput、PQgetResult とソケットの読み書き待ちを組み合わせる。接続情報の名前解決など libpq 内で同期処理が起きる場合がある。SQL は通常30秒、確定処理は2秒の上限を設ける。
- 実行中に切断を検知したら libpq 17 以上ではキャンセル要求を最大100 ms 試み、接続を廃棄する。それ以前の版は接続を閉じる。切断済みの確定・キャンセル処理にはワーカー内での時間制限付き poll を使う。キャンセル要求の到達は保証できない。
- COMMIT 送信直前にも切断を確認する。送信後は結果を確認し、不明の場合は接続を廃棄する。コミット済みの可能性があるため、再送や取り消しの成功を仮定しない。SQL エラーはロールバックし、回復不能な接続を廃棄する。
- 接続返却時にトランザクション外で DISCARD ALL を送信し、初期化中として保管する。次回の取得時に結果を最後まで読み、成功とアイドル状態を確認してから新しい SQL を送る。失敗した接続は廃棄する。異なる要求の SQL を同じ接続上で重ねない。全ワーカーの終了後に Lifecycle がプールを閉じる。
