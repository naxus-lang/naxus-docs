# 実行引数とパス

開発版のネイティブ実行で利用できます。公開済み Alpha には含まれません。

| import | 操作 | 戻り値 |
|---|---|---|
| `import { Process } from '@naxus/process/process';` | `process.args()` | 実行ファイル名を除いた `List<string>`。空白を含む引数も一要素です。UTF-8 として不正な引数を読むと終了コード 2 で停止します。 |
| `import { Path } from '@naxus/path/path';` | `paths.canonical(path)` | 既存パスのシンボリックリンクを解決した絶対パス。存在しない場合や解決に失敗した場合は空文字列です。 |
| 同上 | `paths.parent(path)` | 最後の `/` より前の文字列。ルート直下では `/`、区切りがない場合は `.` です。 |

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
