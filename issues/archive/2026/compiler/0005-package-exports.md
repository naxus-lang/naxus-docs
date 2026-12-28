# COMPILER-0005 公式パッケージの公開名とファイルの対応がコンパイラにハードコードされている

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #90](https://github.com/naxus-lang/naxus-docs/issues/90) です。

| 項目 | 内容 |
|---|---|
| 種別 | アーキテクチャ |
| 状態 | Resolved |
| 重要度 | High |
| 分類 | パッケージとコンパイラの責務分離 |
| 関連工程 | M32.1.2・M32.8.1・M25.3・M25.11・M26.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | 2026-12-28 |
| 終了根拠 | 公式宣言の内部移動だけでは公開定義・利用条件が変わらず、同名の自作宣言は標準扱いされないことを確認しました。 |

## 確認した事実と根拠

`naxus` の `9d86742` では `compiler/src/source/loader.nx` の `resolve`（247–249、284–300 行）が `@naxus/http` と `@naxus/app` を特別扱いし、パッケージ直下で指定できる公開名とファイル名の対応を列挙しています。[ADR 0078](../../../../adr/compiler/0078-official-packages.md) に関連する名前付き import です。

M27.2 の開発 SDK で、同じ Native アプリの import を差し替えて `naxus --package shop check` を実行しました。

| 指定した名前 | 読み込み先 | 結果 |
|---|---|---|
| `HttpRequest, HttpResponse` | `@naxus/http` | 成功 |
| `Application, Module` | `@naxus/app` | 成功 |
| `HttpResponses` | `@naxus/http` | `unknown export` |
| `HttpResponses` | `@naxus/http/http-responses` | 成功 |

## 原因の仮説と影響範囲

公開名を追加したり対応ファイルを移動したりするたびに、パッケージとコンパイラの両方を更新する必要があります。表の差は解決経路の違いを示します。`HttpResponses` を直下で公開するかはパッケージ側の設計判断です。

## 改善案

PACKAGES-0004 で定める共通の公開規則を使い、各パッケージ側で公開名と実装の対応を管理します。ローダーから両パッケージ固有の名前の列挙を取り除きます。

## 解決条件と検証方法

- `@naxus/http` と `@naxus/app` で、[公開する名前](../../../../tooling/package-manager.md#m32-の公開範囲と-import)を一つずつ指定しても複数まとめて指定しても import できることを確認します。未公開名と、廃止した `@Application` を使う例は拒否します。
- 同一のコンパイラで、試験用パッケージ側の変更だけで公開名の追加・削除と実装ファイルの移動が反映されることを確認します。
- 新規の一般パッケージでも同じ解決経路を使え、公式パッケージ固有の対応表がコンパイラに残っていないことを確認します。

## 対応履歴

- 2026-12-26　ローダーの分岐を確認し、開発 SDK で上記 4 ケースを検証しました。

- 2026-12-28　M32.1.2 の開発版でローダーの対応表を外し、app、http、platform の公開名を各入口に移しました。一般モジュールと同じ経路で Get と Post を同時に取り込み、Application と HttpResponses の拒否を検証しました。通常の CLI で HttpRequest を取り込んで複数文の run を検査すると、既存のレイアウト検査が headers の Map 型を拒否します。旧内部パスを使う SDK 内の参照も移行が必要です。
- 2026-12-28　利用側で値の配置を必要としない公開構造体の import を検査し、HTTP の公開名を個別・一括で取り込む試験が通りました。一般の Map フィールドの配置には引き続き制約があります。既存の request-io を明示的な公開パスにし、PgSync から読み込む経路を確認しました。アプリ種別の 3 宣言は @naxus/app、利用条件と列挙型は @naxus/platform が公開します。
- 2026-12-28　開発 SDK の HTTP 雛形を ApiApplication に切り替え、CLI 総合試験と生成したアプリの Debug・Release で GET /api/health を検証しました。現在は入口から相対 import した Controller と、注入した設定クラスで待受先と制限値を設定して listen を呼ぶ構成を確認しています。パッケージ内の全 Controller の自動検出、一般の起動処理、旧 web・web-pg 例の移行は未完です。
- 2026-12-28　Native の公開クラスについて、メソッドの本体を配布せずに公開定義からシグネチャを読み込み、既存の型検査でオーバーロードを解決します。Int と Double の加算、Bool と Int を受け取るメソッドを Release で呼び出し、3・4・42 を確認しました。Bool に Int を渡す例は check が引数位置で拒否します。対象はパッケージ内で実装が完結し、公開メソッドの引数と明示した戻り値がこの 3 型のクラスです。
- 2026-12-28　公開構造体、文字列、リスト、文字列キーのマップを Native のパッケージ境界で受け渡す試験を追加しました。引数の借用と戻り値の所有権を通常のメソッドと共通にし、借用引数のリスト・マップをそのまま返す例は作者側の check と build が拒否します。公開メソッドの本体に誤りがある場合は、対象メソッドの診断を公開定義の書き換え前に出します。
- 2026-12-28　メモリ確保の失敗を注入すると Map.set が失敗しても正常終了する例を 3 件確認し、Native の生成コードでランタイムの戻り値を検査するよう修正しました。test-native-values.py で利用側と実装側を別々に計測し、AddressSanitizer と既存の追跡器で最適化なし・ありの各 51 箇所を検証しました。全件で OutOfMemoryError を通知し、追跡中の割り当ては 0 件になりました。
- 2026-12-28　公開名と内部ファイルを対応付けるローダーの分岐を外し、各パッケージの `main.nx` と `PublicModules.collect` で公開範囲を決めるようにしました。`b7289b9` の変更に対し、開発 SDK の `test-public-modules.py` で `@naxus/app` と `@naxus/http` の個別・複数 import、`Application` と `HttpResponses` の拒否を確認しました。同じコンパイラで、試験用に複製した `@naxus/http` に `Example` を追加し、内部移動の前後とも 42、公開前と削除後は unknown export になりました。一般パッケージの `BookService` でも移動前後に 42 を確認しました。

- 2026-12-28　終了時の記録　公式・一般の公開名を共通の入口から解決し、コンパイラを変更せずに公開名の追加・移動・削除を確認。
- 2026-12-28　bcc81ea と追加実装のレビューで再開しました。SDK のコピーで Available、ApplicationKind、Module を個別に内部へ移し入口の import だけを直すと、制約が消えるか標準宣言の import を求められます。移動前後の定義、診断、自作の同名宣言の扱いを比較します。
- 2026-12-28　macOS arm64 の開発 SDK（コンパイラ SHA-256 先頭 `f7756bc0f126`）で再検証しました。`SourceGraph.standard` と `PublicModules`、`Availability` が SDK パッケージと解決した元の宣言名を確認します。`test-public-modules.py` では Module、Available、ApplicationKind、ApiApplication を順に内部へ移動し、同じコンパイラで公開定義のバイト一致、CLI の拒否、API の出力 42 を検証しました。自作 Module を先に読み込む場合や、自作 ApplicationKind、Available を指定した場合も標準宣言と区別します。
