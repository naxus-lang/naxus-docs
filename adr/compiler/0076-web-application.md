# M24 の HTTP アプリケーションと配信

Status: Accepted（初版）

repos: [naxus-compiler#5f0ff06, naxus-lsp#9aee722]

## アプリケーション構成

`packages/naxus-app` に Application と Module、`packages/naxus-http` に HttpServer、配信とスコープの定義を置く。Controller と設定専用 Module は併用できる。起動時のリフレクションやモジュール探索は行わない。

```ts
@Module({ providers: [provideHttp(HttpConfig)] })
class WebModule {}
```

```ts
@Application({
  imports: [WebModule, ApiController, FeedController],
  providers: [providePostgres(DatabaseConfig)]
})
class App {
  constructor(private server: HttpServer) {}

  run() {
    return this.server.listen(8080);
  }
}
```

各 class は別ファイルに置き、参照先を直接 import する。上記は import を省略した組み合わせ例。構成関数はパッケージのメタデータで宣言する。設定クラスをコンストラクタの型に結び付ける binding と、起動時に設定メソッドを呼ぶ setup を使う。コンパイル時に利用者の関数は実行しない。設定関数の重複、モジュールの循環、同じ HTTP メソッドとパスの重複を診断する。初版は App.run 直下の listen 1箇所に限定する。

Node.js のイベント待機と固定数のワーカーを組み合わせる。共有 Controller と明示的な子スコープは NestJS、設定だけをまとめる構成は Angular の standalone と provider、ストリームは C# の非同期列挙と RxJS の購読を参考にした。Go の要求単位のキャンセル、Rust の借用、C++ のスコープ終了時の解放に対応する境界を、既存の Naxus の型検査と解放経路で表現する。

## 自己ホスト版の要求と経路

既定のルーターでは HttpRequest を取る経路に名前付き変数を使えるようにし、同じ要求から本文・ヘッダーと Http.param の値を参照する。固定経路を優先し、パス要素は分割後に1回だけ復号する。途中の変数、複数の変数、変数の値に含まれる符号化したスラッシュを扱う。旧来の単一 string・int 引数と独自ルーターはそれぞれの照合方法を維持する。

[HTTP の使用例](../../packages/http.md)に沿って @Put・@Delete もメソッドと経路の組で照合する。204は本文・Content-Type・Content-Length を抑止し、Cookie の設定を維持する。

HEAD の経路は @Head で明示する。通常の HttpResponse の構造を保ち、リダイレクトは Http.redirect で同一オリジンのパスに制限する。値を1件渡す形式ではクエリを1回だけ符号化する。呼び出し側が CookieOptions を発行・更新・削除に共用し、同名の Cookie でも Path と Domain が一致するものを操作する。従来の boolean による発行も維持する。

応答の追加行は Location と個別の Set-Cookie に限る。要求中に借用した文字列を各呼び出しでコピーし、送信前に全行を確定する。構築失敗時には一部の行だけを送らない。送信終了、失敗、切断で領域を解放し、同じ接続の次の要求へ持ち越さない。送信開始後の取消では、利用者側が Cookie を受け取ったかどうかを応答の有無から判断できない。

Http.empty() は200で本文が空、Content-Length が0、Content-Type がない応答を明示する。Cookie の送信を維持し、従来の Http.ok("") と204の挙動を保つ。Native のアプリケーションでは string 同士の加算と substring(start, end) による文字列の切り出しを使える。Unicode スカラー値の位置で範囲を検査し、生成した文字列を要求内で所有する。範囲外や確保失敗時は要求の失敗処理に合流する。

### 開発版での通常メソッドの実行

[ハンドラーから呼ぶ通常クラス](../../packages/http.md#通常メソッドの呼び出し)は Native の型検査とメソッド本体を共有する。要求のスロットから値を渡す処理と、戻り値の登録、失敗後の要求中止を呼び出し側で行う。通常メソッドの所有物を解放してから既存の要求終了処理に戻す。同期の C 関数を呼ぶだけではワーカーは待機に移らない。

## 並列性と寿命

- 従来の同期 `Http.serve` と新しいサーバーのコード生成を分ける。新サーバーは既定で4ワーカー。各ワーカーが poll でソケットとタイマーを管理し、担当した接続の継続を同じスレッドで再開する。1接続の HTTP 要求は順番に処理する。同期ルートと async ルートを共存させられる。同期の重い計算や任意のブロッキング FFI は担当ワーカーを占有する。
- macOS ではリスナーに新しい接続があれば各ワーカーは最初の1件を受け付ける。2件目以降は、担当接続数が全体の平均を超えたら一巡分の受付を終える。新しい接続の集中を抑える。既存の接続と処理中の要求は他のワーカーに移さない。
- macOS の複数ワーカー構成では、短い Keep-Alive 応答が続くときだけ次の読み取りをまとめる。ワーカー単位で直前の巡回で16接続以上を担当し、4件以上の応答を完了していることを前提とする。直前の処理時間と次の巡回開始までの時間は単調時計のミリ秒値で判定する。通常はそれぞれ1 ms以内、40件以上を完了した場合は処理が2 ms以内、処理開始から次の開始までが3 ms以内とする。
- 通常は8件以上の応答を完了したら、1件につき10 µs、最大200 µs を次の poll までの休止時間として指定する。休止しないときは5接続以上を担当して Keep-Alive の応答を完了した場合に一巡につき1回だけ sched_yield を呼ぶ。
- macOS の複数ワーカー構成で、各ワーカーが40〜128接続を担当し、直前の巡回で40件以上かつ現在の担当数の半分以上の応答を完了した場合、平文の Keep-Alive では次の巡回でリスナーだけをタイムアウト0で確認し、各ソケットの空の受信バッファに直接1回ずつノンブロッキングで読み込む。既存のバッファがない接続だけはソケットを個別に確認する。読み込み済みのデータは既存のパーサーに渡し、入力がまだなければその巡回では処理しない。切断と読み込みエラーは既存の終了処理に渡す。処理件数が減ったら次の巡回で通常の poll に戻る。中断や入力の残りがある巡回、TLS、停止中には直接読み取りを開始しない。
- 40接続以上かつ担当の半数以上が処理可能な場合、または上記の直接読み取りを使う場合は、16件応答するごとに最大4回、経過時間を確認する。目安は1件あたり通常17.2 µs、直接読み取りでは17.7 µs。処理開始から各時点までの目安に届かない分だけ休止し、64件目には最初の poll にかかった時間も差し引く。すでに時間がかかっていれば追加で待たない。この制御を使った巡回では末尾の通常休止を省く。通常の poll 後に読み取り可能になった接続を拾うため、残り64接続以内で最初の通知がなかったソケットをタイムアウト0の poll で再確認する。
- リスナーの通知、すでに中断中の処理、読み取り済みの入力を事前に確認する。これらがある場合や、処理中に新たな中断や入力の残りを検出した後、停止中には休止を入れない。すでに到着した要求に待ちが生じる場合があり、実際の再開時刻は OS に依存する。単一ワーカーと Linux ではこの制御を使わない。
- アプリ共有の class は状態を持たないものに限定する。可変フィールドと共有 Kv の使用を診断する。接続の待機状態、HTTP ヘッダー・本文、出力領域、トランザクションの貸出記録を要求ごとに分ける。任意の外部コードのスレッド安全性は検査できない。
- `@Scoped(HttpRequestScope)` は Keep-Alive の次の要求で作り直す。`@Scoped(HttpConnectionScope)` は SSE または WebSocket のハンドラーが終了するまで保持する。共有から子への依存を生成ゲートウェイに限定し、同じ型への依存を一度だけ要求内に構築する。初版の子スコープの状態は int、double、boolean。子の Lifecycle と共有ネイティブハンドルは許可しない。所有されたコレクションや購読にはローカル変数を使う。
- 要求中の借用は受信領域が有効な間に使用する。送信完了または送信の中断まで応答の所有値を保持し、解放後に同じ継続を再開しない。M23 のローカル Subject を別ワーカーには渡さない。
- `await Task.sleep(10)` などの待機に切断と期限を自動伝播する。`req.signal.throwIfAborted()` または `req.signal.aborted` で明示的にも確認できる。CPU 処理の強制停止は行わない。読取側の EOF を切断と扱うため、送信側だけ閉じて応答を待つクライアントには対応しない。

## 終了と過負荷

| 条件 | 処理順序 |
|---|---|
| 正常 | ハンドラーとローカル購読の終了 → トランザクション確定 → 応答送信 → 所有値解放 → 次の要求または close |
| 例外 | error フック → ロールバックまたは接続廃棄 → 未送信ならマッパーまたは 500 → 解放 |
| 期限・切断 | 中断点で再開して解放経路に入る → 未確定の処理を取り消す → 期限超過で未送信なら 503 を試行 → close |
| 配信開始後の失敗 | 追加の HTTP 応答を送らず、購読とフレームを解放して切断 |
| SIGINT・SIGTERM | 新規受付を止める → 配信と待機接続を終了 → 通常要求に最大2秒の猶予を与えてキャンセルを要求 → ワーカーを join → 共有 Lifecycle の close |

既定は接続4096、実行中の要求512、通常要求30秒。接続枠が埋まると accept を抑制し、要求枠が埋まると 503 を返す。HTTP/1.1 のヘッダーは16 KiB、復号後の本文は1 MiB。Content-Length または chunked を受け付ける。両方の併記、長さの重複、未対応の転送符号化、不正なフレームを拒否する。チャンクの制御情報は合計64 KiB、1行8 KiB まで。トレーラーから経路や長さ、認証を変更できず、アプリのヘッダーには追加しない。書き込みは部分送信を継続し、詰まった送信は10秒で中断する。配信の送信待ちは接続ごとに1回。配信中は通常要求の期限を外す。上限は HTTP の接続・要求と個別の操作に対するものであり、利用者が確保する全メモリの上限ではない。

同名の要求ヘッダー行を最後の値で上書きすると、単一値を求めるハンドラーが重複を検出できない。既に重複を拒否する項目はそのまま拒否し、受理する同名行は受信順にカンマと空白で結合する。個々のアプリケーションが要求する値の形式はハンドラーで検査する。

## SSE と WebSocket

```ts
@Sse("/events")
async *events(): AsyncStream<string> {
  yield Sse.event("1", "ready", "connected", 2000);
  await Task.sleep(100);
  yield "tick";
}
```

`Sse.event(id, event, data, retryMs)` は yield 位置で使う。Last-Event-ID は `req.headers.get("last-event-id")` で読み、再送の判断と履歴の保持はアプリに委ねる。ローカルの整数 Observable は既存の容量付き toAsyncStream を介して配信できる。購読は [ADR 0075](0075-reactive-subscriptions.md) の寿命に従う。

```ts
@WebSocket("/echo")
async echo(socket: WebSocketConnection) {
  for await (let message of socket.messages()) {
    await socket.send(message);
  }
}
```

WebSocket はバージョン13、拡張なし。Origin があれば Host と照合する。クライアントのマスク、継続フレーム、テキストの UTF-8、制御フレームを検査する。メッセージの上限は1 MiB。messages と send は受信した種別を返信に使う。バイナリ専用のハンドラーは次の形にする。認証やアクセス制御は別途必要となる。

```ts
@WebSocket("/binary")
async binary(socket: WebSocketConnection) {
  for await (let message of socket.binaryMessages()) {
    await socket.sendBytes(message.bytes);
  }
}
```

binaryMessages の要素は WebSocketBinary。bytes は所有権のある List<int> で、次のフレーム受信時に内容を上書きしない。整数の範囲は 0〜255。sendBytes は呼び出しの間だけリストを借用する。テキスト受信時は 1003、送信する値が範囲外の場合は 1007、サイズ超過時は 1009 で閉じる。Naxus ランタイム用 extern の List<int> は引数を借用、戻り値を新規所有として扱う。extern "C" の規則は変更しない。

## 待ち受けと TLS

provideHttp(HttpConfig) の設定例。

```ts
import { HttpOptions } from 'packages/naxus-http/http-options';
import { HttpsOptions } from 'packages/naxus-http/https-options';

class HttpConfig {
  constructor(private http: HttpOptions, private https: HttpsOptions) {}

  configure(): void {
    this.http.bind("::1");
    this.http.limits(4, 4096, 512, 30000);
    this.https.tls("cert-chain.pem", "private-key.pem");
  }
}
```

既定の待ち受けは 127.0.0.1。bind は IPv4 または IPv6 の数値アドレスを受け取り、無効な値では起動に失敗する。TLS を有効にすると HTTPS、WSS、SSE が同じリスナーを使う。最小バージョンは TLS 1.2。OpenSSL の読み書き待ちはワーカーの poll に合流する。証明書チェーンと秘密鍵を起動時に読み、検証に失敗すると起動を中止する。平文への自動切り替えは行わない。プロトコルは HTTP/1.1。

## 配布と制約

同じワーカー内で AArch64 または x86-64 System V の呼び出し規約に沿ってレジスタを保存・復元する。arm64e、シャドウスタック有効時の x86-64 は未対応。各実行中の要求にガードページ付き256 KiB の仮想領域を確保する。Keep-Alive の待機中はスタックを持たず、ワーカーごとに再利用用の領域を1個だけ残す。アドレスサニタイザにはスタック切り替えを通知する。

サーバー、SSE、WebSocket、[非同期 DB](../dbms/0005-async-pool.md) は生成 IR の到達シンボルからリンクを選択する。DB 未使用時には libpq を必要としない。WebSocket は libcrypto を使い、TLS を使うときに libssl が加わる。ベアメタルとランタイム禁止の構成からサーバーを起動できない。
