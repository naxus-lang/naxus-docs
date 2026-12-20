# naxus.toml の構成と import の解決

Status: Accepted

repos: [naxus-compiler#2429de5, naxus-lsp#45ba3e8]

M25.3 で [ADR 0077](0077-mise-project-cli.md) のプロジェクト定義を更新した。旧形式の [project] は受け付けない。

## 設定例

```toml
name = "my-api"
version = "1.0.0"
entry = "src/main.nx"

[dependencies]
logger = "^1.0.0"

[dev-dependencies]
faker = "^2.0.0"

[paths]
"@app" = "./src/app"
"@shared" = "./libs/shared"

[build]
output = "dist"

[build.debug]
optimization = 0

[build.release]
optimization = 2
```

## 決定

- `name`、`version`、`entry` はトップレベルに置く。`entry` は任意で、指定時は自動検出より優先する。アプリでは `main.nx` と `src/main.nx` を候補とし、両方が存在する場合は明示を求める。
- `[dependencies]` は外部パッケージ専用。内部モジュールは `[paths]` で別名をディレクトリに対応させる。基準は naxus.toml の所在。個別のマニフェストや依存パッケージの取得は不要。
- [公式パッケージ](0078-official-packages.md)の `@naxus` は SDK が提供する予約名。依存宣言は不要で、別名による上書きは禁止する。
- 階層化するのはビルド設定だけ。`[build]` に共通設定を置き、通常の build・run では `[build.debug]`、`--release` 指定時は `[build.release]` を適用する。個別設定にあるキーだけ共通値を上書きする。各セクションは省略できる。
- 上の例では出力の基準ディレクトリを共通の dist にし、最適化レベルをモードごとに設定している。両方の値が既定値と同じなら、個別セクションは不要。
- `[dev-dependencies]` はテストなどの開発用コードで使う外部パッケージ専用。通常の build・run では debug でも使えず、利用側のパッケージへ伝播しない。テスト対象の区別とビルドの最適化設定は独立して扱う。
- `[workspace]` は検討中。`[features]`、`[scripts]`、`[profile]` は保留。

## M25.3 の実装範囲

トップレベルの基本情報、エントリの自動検出と明示指定、内部パスの解決を CLI と LSP で共有する。
次の例では entry を省略し、サブディレクトリから起動しても同じファイルを参照できるようにする。

```toml
name = "my-api"
version = "1.0.0"

[paths]
"@auth" = "./libs/auth"
```

| import | 解決先 |
|---|---|
| @auth/auth-service | 設定ファイル基準の libs/auth/auth-service.nx |
| @naxus/http | SDK の公式 HTTP パッケージ |
| ./user-service.nx | import 元ファイルと同じディレクトリの user-service.nx |

別名は先頭のパス要素で照合し、@auth と @authentication を混同しない。
対応先の変更時には差分キャッシュとエディタの解析結果を更新し、欠落時には同じ import 箇所に診断を出す。

出力先は既定で out、最適化は debug が 0、release が 2。0〜3 を指定できる。[テスト実行](0081-application-tests.md) でも同じ設定を使い、[build.test] は追加しない。
外部依存は宣言を読み取り、未対応の import と開発用依存の誤用を診断する。取得・版解決・ロックファイルは外部パッケージ管理の実装時に扱う。
未対応の設定は黙って無視せず診断する。ワークスペースの仕様は別途検討する。
