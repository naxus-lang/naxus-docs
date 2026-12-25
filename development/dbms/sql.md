# M29.9.1　SQL の整数式と対話型 CLI

[設計判断](../../adr/dbms/0029-sql.md)・[既存の記事サーバー](server.md)・[正式採用の条件](architecture.md#正式採用の判定方法)

## 起動と再現

macOS arm64 の naxus-dbms 直下で、固定 SDK、Python 3.12、Xcode コマンドラインツール、Homebrew の json-c 0.19 を使用しました。比較試験には pg_config から参照できる PostgreSQL 19.0 を使いました。JSON_C_PREFIX の既定値は /opt/homebrew/opt/json-c です。

```sh
set -e
py=.work/layout312/bin/python
"$py" -B -m tools.build.sql .work/sdk
"$py" -B -m tests.unit.check_layout
"$py" -B -m tests.server.check_sql
```

次の例は同じシェルで順に実行します。-d はサーバーとクライアントの接続先ディレクトリです。所有者以外にアクセス権を与えないでください。鍵は32バイトのバイナリです。

```sh
umask 077
dir=$(mktemp -d)
bin=out/release/naxus-dbms
openssl rand 32 > "$dir/key"
"$bin" serve -d "$dir" < "$dir/key" &
server=$!
```

待ち受け開始後、単発実行には標準入力、対話には専用ファイル記述子を使います。

```sh
"$bin" -d "$dir" --json -c 'SELECT 2 + 3 * 4 AS total' < "$dir/key"
"$bin" -d "$dir" --key-fd 3 3< "$dir/key"
```

対話ではセミコロンで実行し、空の入力状態で `\q` を入力すると終了します。終了後に同じシェルで `kill "$server"` を実行します。試験プログラムは専用ディレクトリと一時 PostgreSQL クラスタを終了時に破棄します。

## API v1

sql.sock に接続し、最初に鍵の32バイトだけを送ります。以降は4バイトのビッグエンディアン長と UTF-8 JSON の組です。認証成功時は `{"v":1,"ok":true}` を受け取ってから要求を直列に送ります。失敗時は AUTH_FAILED を返して切断します。次は要求と応答の例です。

```json
{"v":1,"id":"1","op":"execute","sql":"SELECT 2 + 3 * 4 AS total"}
{"v":1,"id":"1","ok":true,"columns":[{"name":"total","type":"INTEGER"}],"rows":[[14]],"tx":"idle"}
```

- 1要求1文です。整数は符号付き32ビット、演算は括弧、単項正負、乗除、加減に対応します。除算は0方向に丸めます。複数の式と AS による引用なしの ASCII 別名を扱います。空白、行コメント、入れ子のないブロックコメントを認識します。
- SQL は8,192バイト、フレームは65,536バイト、要求 ID は1〜64バイト、列数は128、式の再帰深度は64までです。サーバーの受信待ちは60秒、同時ワーカーは最大8です。壊れたフレームは切断します。
- CLI は成功0、失敗1です。対話中は文の失敗後も次の入力を受け付けます。--json の結果は1文1行です。SYNTAX_ERROR、UNSUPPORTED、LIMIT_EXCEEDED、INVALID_INPUT、NUMERIC_OUT_OF_RANGE、DIVISION_BY_ZERO、AUTH_FAILED などは retryable=false です。byteOffset がある場合は SQL 先頭を0としたバイト位置です。読み取り専用の現段階では TRANSPORT_ERROR のみ再接続して再試行できます。書き込み時にはこの規則を流用しません。

## 検証結果と残り

- macOS arm64 の Debug・Release で tests.server.check_sql が成功しました。4本の共通 SELECT の整数結果が PostgreSQL 19.0 と一致しました。API 直接実行と CLI の応答、疑似端末、複数行・複数文、コメント、誤った鍵、版違い、構文・算術エラー、上限、エラー後の同一接続再利用を検査しました。
- 記事の例をコピーしない環境で SQL 版をビルドしました。空の接続先には sql.sock と .sql.lock だけが作られました。テーブル参照は一律に未対応です。永続カタログの空状態は M29.9.2 で検査します。
- 配置試験2件と別の一時作業領域での旧 kv-bulk の Debug・Release ビルドが成功しました。旧記事・取引・復旧の全回帰、Linux、長時間接続、性能比較は今回未実施です。DBMS-0001〜0003 は未解決です。
- 文字列・NULL・パラメーター、DDL、行操作、EXPLAIN、ロール別認可、変更の結果不明、隔離差分は後続です。追加 GPU 検証は実運用開始後、M29.5 の追加性能測定は休止中です。操作別に PostgreSQL 同等以上という正式採用条件を維持します。
