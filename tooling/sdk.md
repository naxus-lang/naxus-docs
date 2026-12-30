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

### ファイル操作と転送

macOS arm64 の開発 SDK では次の標準 API を [CLI とパッケージ管理](cli.md) でも使います。モジュールはコンストラクタで注入します。

- `FileInfo.pointsToFile(path)` は末尾のシンボリックリンクもたどり、通常ファイルに到達した場合に真を返します。`isMissing` は末尾のリンクをたどらず、不在を確認できた場合だけ真です。リンク切れはどちらも偽です。
- `@naxus/io/file-entries` の `FileEntries.checkTree(base, relative)` は絶対パスの基点から下のディレクトリをたどり、リンクや `..` を拒否します。未作成部分は許容します。`createTree` は不足する部分を作成します。いずれも成功時は真です。`move` は既存の移動先を上書きせず、`exchange` は二つの名前を交換します。`removeWrite` はリンク数が 1 の通常ファイルから書き込み権限を除きます。これらの 3 操作は成功時に 0、失敗時に 1 を返します。
- `@naxus/io/temporary-directory` の `TemporaryDirectory.create(parent, prefix)` は終了時に片付ける専用ディレクトリを作成し、失敗時には空文字列を返します。空の親には環境変数 `TMPDIR` または `/tmp` を使います。終了時には作成したディレクトリと同一かを確認します。
- `@naxus/io/line-ending` の `LineEnding.lf()` と `crlf()` はそれぞれ LF と CRLF を返します。
- `@naxus/io/file-transfer` の `FileTransfer.download(url, file, maximum)` と `upload(url, file, maximum, origin, token, exclusive)` は上限をバイト数で指定します。HTTPS とローカルの `http://127.0.0.1:ポート` を使い、リダイレクトを追いません。受信時は新規ファイルに限り、送信時は許可したオリジンと一致するときだけ Bearer トークンを送ります。`exclusive` は `If-None-Match: *` の指定です。成功時は 0、失敗時は 1 を返します。レジストリの経路、上限と環境変数名は PM が選びます。

### 入出力とファイル照合

macOS arm64 の開発 SDK で、次の標準 API を `@naxus/io` 以下から利用できます。[一般アプリの試験](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/standard_operations.py) はソースとアーカイブの両構成を使います。

- `file-metadata` の `FileMetadata.identity(path, expand)` は実パスとファイルのメタデータから識別値を作り、失敗時は空文字列です。0 以外の `expand` はパターンを展開します。`compare` は末尾のリンクを拒否し、通常ファイルと指定したバイト列の完全一致で 0 を返します。`dropLink` は別名が同じ通常ファイルを指す場合、`removeMatching` は指定した SHA-256 と一致した場合、`removeEmpty` は空ディレクトリの場合に削除します。
- `verified-file` の `VerifiedFile.exact(path, single)` はリンクを経由しない正規の絶対パスでファイルの SHA-256 を返します。`single` が 0 以外ならリンク数は 1 に限ります。`check(path, receipt)` は両方がない場合と保存したハッシュが一致する場合に 0 です。`publish(path, receipt, source, temporary, backup)` は親ディレクトリをロックして照合後にファイルとハッシュを更新し、成功時にハッシュ、失敗時に空文字列を返します。作業用の名前には同じファイルシステム上で未使用の別々のパスを指定します。`remove` は照合に成功した組だけを消します。
- `standard-streams` の `StandardStreams.input(delimiter, limit)` は区切りを除く UTF-8 レコードを最大 16 MiB まで読みます。`size()` はバイト数、`status()` は成功 1、終端 0、不完全な入力や上限超過 -1 です。`write(text, channel)` と `flush(channel)` は標準出力に 1、標準エラー出力に 2 を指定します。
- `loopback-socket` の `LoopbackSocket.listen(port)` は IPv4 のループバックに限って待ち受けます。0 は OS に空きポートの割当てを依頼します。戻り値は実際のポート、失敗時は -1 です。`receive(millis, delimiter)` が 1 を返したら `message()` で読み、`send(first, second)` で応答して接続を閉じます。待ち受けはプロセス内で一つです。
- `words` の `new Words { first: 35 }` は 60 ビットの非負整数を下位から 6 ビットずつ、連続する 64 種類の ASCII 文字で表します。先頭文字のコードは 32〜63 です。`write` と `append` のバッファはスレッド内で共有し、上限は 64 MiB です。`take()` は結果を返して初期化します。`read(text, offset)` の位置はバイト単位で、不正時は -1 です。
- `text-batch` の `new TextBatch { workers: 2 }` は `open` で区切りと終端を指定します。`group` と `put` で登録し、`render` で並列に連結します。`next` は登録順に結果を返します。バッチは一度に一つを使い、最後に `clear` で解放します。`text-scratch` の `TextScratch.open()` は文字列処理用の作業領域を有効にします。

### 専用処理の移行範囲

[標準 API への移行](https://github.com/naxus-lang/naxus-docs/issues/52) では、共通の OS 操作を標準ライブラリから使い、引数の選択、形式の検査、再試行や公開の手順を各ツールの Naxus で実装します。通常の I/O、プロセス、パス、ファイル種別は host アーカイブの個別メンバーです。SHA-256 などの追加機能は使用時だけ標準アーカイブを選びます。一般アプリのリンク計画に LLVM アダプターを含めません。

| 利用元 | 各ツールが担当する処理 |
|---|---|
| CLI、PM、`tooling/src/project` | [実行引数・子プロセス・環境](../packages/process.md) を使って SDK の場所と作業ディレクトリを決定します。PM が承認コミットと配布物を照合します。`lib/migrate` にはマイグレーション CLI の Naxus ソースだけを収めます。 |
| コンパイラ | `SyntaxImage` が構文キャッシュの符号化を決め、`MethodOutput` がメソッドを並べます。`OutputFiles` がハッシュの保存先と一時ファイル名を決めます。リンク引数は `ClangLinker` が作り、LLVM 接続にだけコンパイラ固有の FFI を使います。 |
| パッケージ構文 | コンパイラの照合、バッファの初期化、出力の仮置きと公開を担当します。 |
| 単発・常駐解析 | 同じ SDK で所属と入力を決めます。常駐処理は要求、応答、再利用件数、世代の破棄を管理します。 |
| 開発サーバー・デバッガー | 監視と再構築、ブラウザーの起動と通信、タイムアウト、切断時の処理を担当します。 |

[自己ビルドの起点](../development/release.md#開発版の起点と導入検査) は移行前の SDK から復元できます。移行用のソースと実行ファイルを新しい SDK に同梱しません。[世代間の比較](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/test-stages.py)では、Stage 2・3 の LLVM IR、オブジェクトと実行ファイルに旧ホスト処理への参照がないことも確認します。

[`check-parser-project`](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/architecture/test-parser.py) は、Rust 版で alpha.2 のコンパイラ本体と当時の試験もビルドします。この比較だけは同じ固定コミットの旧 ABI を一時ディレクトリで復元し、試験後に破棄します。サンプルと現行版のリンクには渡しません。比較対象を旧 ABI が不要な世代に更新した時点で、この復元処理を外せます。

本体リポジトリのルートで `python3 -B compiler/scripts/bootstrap/test-workspace.py "$SDK"` を実行すると、[標準 API の動作](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/standard_operations.py)と[ツールへの依存](https://github.com/naxus-lang/naxus/blob/main/compiler/scripts/bootstrap/tooling_boundaries.py)を検査できます。リンク時に使われないアーカイブ内の部品も検査します。

上記の `test-pg-sdk.py` では、最小・引数取得・ファイル読込みの各アプリを Debug と Release でビルドします。SDK の一時コピーでツールの部品を一つずつ変更または除去し、IR と実行ファイルの再利用を調べます。`cache disabled by toolchain` と表示された環境では実行ファイルの再利用は未確認です。リンク入力の記録を有効にすると再リンクされるため、リンクの照合は別のビルドで行います。

## 手元で配布物を検証する

検証済みの開発 SDK を起点とするときは、次の2つを組み合わせます。`SEED` はその SDK のルートです。標準の配布検証と同じく LLVM や Rust などのビルド環境を用意します。

~~~sh
python3 -B .github/scripts/release/package-mise.py --local-seed-sdk "$SEED"
python3 -B .github/scripts/release/test-m25.py --local
~~~

Stage 2 と 3 の一致を調べ、自己ホスト版を `compiler/out/local-dist/` に作ります。既存のバージョン名を持つローカル試験用の成果物です。通常の配布先 `out/dist/` とは分けて扱います。この検査では Rust 版からの初回構築の成否は判定できません。公開前には引数なしの配布ビルドで初回構築も検証してください。
