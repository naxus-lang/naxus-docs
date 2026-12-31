# 実行引数とパス

開発版のネイティブ実行で利用できます。公開済み Alpha には含まれません。

| import | 操作 | 戻り値 |
|---|---|---|
| `import { Process } from '@naxus/process/process';` | `process.args()` | 実行ファイル名を除いた `List<string>`。空白を含む引数も一要素です。UTF-8 として不正な引数を読むと終了コード 2 で停止します。 |
| `import { Path } from '@naxus/path/path';` | `paths.canonical(path)` | 既存パスのシンボリックリンクを解決した絶対パス。存在しない場合や解決に失敗した場合は空文字列です。 |
| 同上 | `paths.parent(path)` | 最後の `/` より前の文字列。ルート直下では `/`、区切りがない場合は `.` です。 |
| `import { Installation } from '@naxus/process/installation';` | `installation.root("APP_ROOT")` | 指定環境変数が空か未設定なら実行ファイルの親の親を返します。値があれば実在する絶対パスに解決し、失敗すると空文字列です。 |
| `import { Environment } from '@naxus/process/environment';` | `environment.executable()` | 実行中のファイルの絶対パス。取得・解決に失敗すると空文字列です。 |
| 同上 | `environment.value(name)`、`environment.nonempty(name)` | 環境変数の UTF-8 の値と、元の値が空でないかを返します。未定義・不正な名前・不正な UTF-8 の値では `value` は空文字列です。 |
| `import { ChildProcess } from '@naxus/process/child-process';` | `child.runForwarded(file, directory, skip)` | 子を起動し、終了コードを待ちます。シグナル終了時は 128 にシグナル番号を加え、起動や待機の失敗時は 1 を返します。 |
| 同上 | `child.replace(file, directory, skip)` | 現在のプロセスを置き換えます。成功時には戻りません。失敗時は 1 です。 |
| 同上 | `child.command(args, output)` | 実行ファイルを先頭とする引数列をそのまま実行し、終了コードを待ちます。出力先が空文字列なら標準出力を継承し、指定時は新規ファイルにだけ書きます。 |

macOS arm64 の開発 SDK で、子プロセスの起動にシェルを介しません。`runForwarded` と `replace` は実行中のプロセスに渡された引数から先頭の `skip` 個を除いて渡します。実行ファイル名は数に含めません。0 から引数の個数まで指定でき、空白、空の引数、改行を保持します。`directory` が空文字列の場合は現在の作業ディレクトリを使います。

`command` は先頭が絶対パスで、全体が 1〜32 要素のときに使えます。空要素、改行、NUL を含む引数を拒否します。要素ごとに 1 バイトの区切りを含めて `PATH_MAX` バイトまでです。不正な引数・出力先・起動失敗では 1 を返します。

各クラスはコンストラクタで注入します。パスの区切りは `/` です。相対パスはプロセスの作業ディレクトリを基準に解決します。

```nx
import { Process } from '@naxus/process/process';
import { Path } from '@naxus/path/path';

class App {
  constructor(private process: Process, private paths: Path) {}

  run() {
    let args = this.process.args();
    if (args.length() != 1) { return 2.0; }
    let path = this.paths.canonical(args[0]);
    if (path == "") { return 1.0; }
    console.log(path);
    return 0.0;
  }
}
```

コンパイラの `mise run check-bootstrap` で、引数なし、日本語と空白を含むパス、シンボリックリンク経由の重複参照を確認します。
## 子プロセスの待機と通信

- `@naxus/process/unix-clock` の `UnixClock.seconds()` は Native のシステム時計を Unix 秒の `i64` で返します。失敗時は -1 です。絶対時刻との比較に使い、経過時間や待機の管理には単調時計を使います。

macOS arm64 の開発 SDK では、次のクラスを `@naxus/process` 以下の各モジュールから読み込み、コンストラクタで注入できます。

- `monotonic-clock` の `MonotonicClock.now()` は単調時計の値をナノ秒単位の `i64` で返します。0 も有効です。`sleep(millis)` はミリ秒指定で、成功時は 0、負値や失敗時は 1 を返します。
- `environment` の `Environment.defined(name)` は空文字列を含む定義の有無、`prefix(prefix)` は環境の先頭一致の有無を 1 または 0 で返します。`machine()` と `release()` は OS が報告する機種とリリースです。
- `jobs` の `Jobs.arguments(args)` は NUL 区切りの引数列を作ります。各引数内の NUL は拒否します。実行ファイルの絶対パスを先頭に、256 要素まで、各 1,024 バイト未満、区切り込みで全体 65,536 バイト未満です。`execute(args, directory)` は終了を待ちます。`output(data)` は成功時に UTF-8 の標準出力を返し、失敗時は空文字列です。
- `Jobs.start(data, directory, setting, destination, mode)` は正のハンドルを返し、起動失敗時は 0 を返します。空の作業場所、環境の上書き、出力先は各々継承です。`setting` に `名前=値` を一つ指定できます。`mode` の下位ビットは標準エラー出力の合流、次のビットは既存出力の切り詰めを指定します。通常は新規作成です。
- `poll(handle)` と `wait(handle, millis)` は終了コード、シグナル終了時は 128 とシグナル番号の和、実行中や時間切れは -2、無効なハンドルや待機失敗は -1 です。待機期限は -1 だけが無期限で、0 は即時確認です。`stop(handle)` は実行中の子を終了して回収します。回収済みのハンドルは再使用できません。
- `captured-lines` の `CapturedLines.run(data)` は子の標準出力を一時ファイルに収め、成功時は 0 を返します。`line()` で改行を除いた各行を順に読みます。終端と空行はいずれも空文字列です。
- `interrupt` の `Interrupt.watch()` は SIGINT と SIGTERM を監視し、SIGPIPE を無視します。プロセス全体に作用します。
- `record-pipes` の `RecordPipes.open(channel, data, toChild, fromChild, delimiter)` は 1〜8 のチャネルで子を起動し、子側の記述子と区切りバイトを指定します。入力を渡さない場合は `toChild` を -1 にします。`write(channel, text)` は区切りを追加して送信します。`poll(first, millis)` の `first` が 0 なら標準入力の行も含め、1 なら子だけを待ちます。受信時はチャネル番号に 1 を加えた値、時間切れは 0、割り込みや入力終端は -1、チャネル異常は -2 です。`message()` で直前のレコードを得ます。子とパイプはプロセス終了時に片付けます。

[入出力とファイル照合](../tooling/sdk.md) も参照してください。
