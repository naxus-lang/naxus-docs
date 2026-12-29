# SDK

SDK に含める LLVM と CLI、[LSP と拡張](../adr/lsp/0003-sdk-and-vsix.md)の組み合わせを固定します。分割ビルドの引数制約は CLI と SDK で一致させます。[配布検証](../development/release.md)で利用者側の動作を確認します。

[ADR 0079](../adr/compiler/0079-sdk-llvm.md)

## PostgreSQL の依存を確認する

開発 SDK には `@naxus/schema`、`@naxus/orm`、`@naxus/migration` と [Migration CLI](cli.md#postgresql-の-migration-cli) の起動スクリプト・ソースを含めます。CLI 本体の起動と SQL の生成には libpq を必要としません。Migration の実行プログラムは呼び出し時に構築するため、`migrate init` でもリンク可能な libpq が必要です。SDK 内のバイナリは署名を検査します。`bin/naxus-migrate` は POSIX シェルスクリプトなので、元ファイルとの一致、実行権限、構文を検査します。

macOS arm64 では本体リポジトリのルートから次のように確認します。`SDK` は展開先を指します。最後のオプションを省くと libpq が必要な検査を省略します。Debug・Release ともに、利用しない import と到達しない呼び出しを含む実行ファイルを最小例と比較します。

~~~sh
python3 -B compiler/scripts/bootstrap/test-pg-sdk.py "$SDK" --libpq
~~~

## ファイル種別と SHA-256

macOS arm64 の開発 SDK では、一般アプリと [MigrationProject](https://github.com/naxus-lang/naxus/blob/main/cli/migrate/migration-project.nx) が同じ標準モジュールを使います。

~~~nx
import { FileInfo } from '@naxus/io/file-info';
import { Sha256 } from '@naxus/io/sha256';

class App {
  constructor(private info: FileInfo, private sha: Sha256) {}

  run() {
    if (this.info.isDirectory("data") == false) { return 1.0; }
    if (this.info.isFile("data/input") == false) { return 1.0; }
    let digest = this.sha.file("data/input");
    if (digest == "") { return 1.0; }
    console.log(digest);
    console.log(this.sha.text("abc"));
    return 0.0;
  }
}
~~~

- `isFile` は通常ファイル、`isDirectory` はディレクトリを判定します。末尾のシンボリックリンクをたどりません。欠落や種別を取得できない場合も両方が偽になります。読み取り権限は別に確認します。
- `file` は通常ファイルの全バイト、`text` は文字列の UTF-8 全バイトを対象に、小文字の16進64桁を返します。ファイルの読取失敗、末尾のリンク、通常ファイル以外、ハッシュ取得失敗では空文字列を返します。長さ付きの文字列には埋め込み NUL を含められます。既存の文字列用処理と同じく、入力が 4,294,967,295 バイトを超えると失敗します。
- [Files.readText](../packages/io.md) は UTF-8 の先頭の BOM を除きます。migrate は承認した SHA-256 とファイルそのもの、読み込んだ SQL の両方を照合します。どちらか一方だけが一致しても拒否します。版、親版、行形式、承認、エラー表示は migrate が扱います。

### 専用処理の移行範囲

[標準 API への移行](https://github.com/naxus-lang/naxus-docs/issues/52) は機能ごとに進めます。開発 SDK の `lib/migrate` には CLI の Naxus ソースだけを収めます。通常の I/O、プロセス、パス、種別は host アーカイブの個別メンバーです。SHA-256 は使用時だけ別の標準アーカイブを選びます。移行中の `naxus_bootstrap` オブジェクトは、検査済みの呼び出しに専用処理があるときだけリンク計画に加えます。これにより専用処理だけの変更で一般アプリの実行ファイルを作り直さずに済みます。

[残る呼び出しの移行](https://github.com/naxus-lang/naxus-docs/issues/137) では、[Host](https://github.com/naxus-lang/naxus/blob/main/tooling/src/native/host.nx) のほか、直接の `nx_bootstrap_fs` と `nx_bootstrap_info` も確認します。

| 利用元 | 残る操作と撤去の条件 |
|---|---|
| `cli/src`、`tooling/src/project`、`tools/pm` | 種別・ハッシュ、SDK 探索、ツリー検査、取得・送信、作業場所の切替とプロセス起動を移します。版や配布物の照合は tooling と PM が担当します。リンク先を調べる `Host.exists` と、末尾のリンクを拒否する種別判定を区別します。 |
| `compiler/src/driver`、`project`、`source`、`testing`、`template`、`codegen`、`native` | ファイル、時計、子プロセス、バイト列操作を共通化します。`SyntaxImage` の pack・unpack、`MethodOutput` の text、IR と実行ファイルの公開時の照合も対象です。所有者やリンク数の検査、ロック内での公開とハッシュ取得を保ちます。ビルド判断はコンパイラに残し、LLVM 出力とリンクの接続は固有の FFI として分けます。 |
| `compiler/src/cli/package-syntax` | パッケージ構文のバイト列の初期化、コンパイラの照合、出力の仮置きと公開を移します。生成結果と読み込みの一致を確認します。 |
| `compiler/src/cli/editor`、`daemon` | SDK 探索、要求受信、応答、再利用件数とメモリ上限を扱います。単発と常駐の応答、編集時の再解析、破棄を照合します。 |
| `tools/dev`、`tools/debug` | 監視・再構築のハッシュ、時刻、待機、入出力、通信、ブラウザ起動を移します。期限、切断、子プロセスの終了と再接続を確認します。 |

各呼び出しを移してから旧処理と SDK の入力を外し、専用部品なしで旧 SDK から自己ビルドします。両構成の Stage 2・3 の一致と全ツールの回帰試験が撤去の条件です。

## 手元で配布物を検証する

検証済みの開発 SDK を起点とするときは、次の2つを組み合わせます。`SEED` はその SDK のルートです。標準の配布検証と同じく LLVM や Rust などのビルド環境を用意します。

~~~sh
python3 -B .github/scripts/release/package-mise.py --local-seed-sdk "$SEED"
python3 -B .github/scripts/release/test-m25.py --local
~~~

Stage 2 と 3 の一致を調べ、自己ホスト版を `compiler/out/local-dist/` に作ります。既存のバージョン名を持つローカル試験用の成果物です。通常の配布先 `out/dist/` とは分けて扱います。この検査では Rust 版からの初回構築の成否は判定できません。公開前には引数なしの配布ビルドで初回構築も検証してください。
