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
