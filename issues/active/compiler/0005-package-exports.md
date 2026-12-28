# COMPILER-0005 公式パッケージの公開名とファイルの対応がコンパイラにハードコードされている

| 項目 | 内容 |
|---|---|
| 状態 | Confirmed |
| 重要度 | High |
| 分類 | パッケージとコンパイラの責務分離 |
| 関連工程 | M32.1.2・M32.8.1・M25.3・M25.11・M26.1.1 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

`naxus` の `9d86742` では `compiler/src/source/loader.nx` の `resolve`（247–249、284–300 行）が `@naxus/http` と `@naxus/app` を特別扱いし、パッケージ直下で指定できる公開名とファイル名の対応を列挙しています。[ADR 0078](../../../adr/compiler/0078-official-packages.md) に関連する名前付き import です。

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

- `@naxus/http` と `@naxus/app` で、[公開する名前](../../../tooling/package-manager.md#m32-の公開範囲と-import)を一つずつ指定しても複数まとめて指定しても import できることを確認します。未公開名と、廃止した `@Application` を使う例は拒否します。
- 同一のコンパイラで、試験用パッケージ側の変更だけで公開名の追加・削除と実装ファイルの移動が反映されることを確認します。
- 新規の一般パッケージでも同じ解決経路を使え、公式パッケージ固有の対応表がコンパイラに残っていないことを確認します。

## 対応履歴

- 2026-12-26　ローダーの分岐を確認し、開発 SDK で上記 4 ケースを検証しました。
