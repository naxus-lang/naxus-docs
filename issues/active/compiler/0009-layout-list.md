# COMPILER-0009 `List<string>` を持つ構造体の layout が理由を表示せず失敗する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #8](https://github.com/naxus-lang/naxus-docs/issues/8) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | アーキテクチャ由来 |
| 判定根拠 | CLI が ABI の型分類を独自に計算し、生成側でポインタになる List を構造体として探索します。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 型規則と CLI 表示の不整合 |
| 関連工程 | M32.7.1・M25・M27.2 |
| 関連リポジトリ | naxus |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

naxus 9d86742 の `compiler/src/semantic/body/layouts.nx` は `List:string` を認識し、`codegen/llvm/record-emitter.nx` は対応するフィールドをポインタとして扱います。`cli/inspection.nx` の `measure` は幅やアラインメントを別途計算し、この型を入れ子の構造体と同様に再帰探索します。測定できないと `layout` は 1 を返します。

M27.2 の macOS arm64 用開発 SDK（naxus-compiler の SHA-256 先頭 `61da238c43ba`）で次の 3 ファイルを同じ空ディレクトリに置きます。

~~~toml
# naxus.toml
name="demo"
version="1.0.0"
type="application"
entry="main.nx"
~~~

~~~text
// group.nx
struct Group { names: List<string>; }
~~~

~~~text
// main.nx
import { Group } from './group.nx';
class App { run() { let row = new Group { names: new List<string> {} }; return 0.0; } }
~~~

`naxus check main.nx`、`naxus build --release` はともに終了 0、`naxus layout main.nx` は無出力で終了 1 でした。型を `int`、値を `1` にした対照はすべて終了 0、`Group size=8 align=8 stride=8` です。

## 原因の仮説と影響範囲

新しい型を追加した時に表示側の更新を見落とせます。生成された機械語のレイアウト不正は確認していません。

## 改善案

対象 ABI の型分類を共用し、CLI は計算結果の表示を担当します。意図的に対象外とする型はフィールド名と理由を診断します。

## 解決条件と検証方法

上の対照、List、入れ子、明示的なアラインメントを試験します。対応型は Native での配置と照合し、未対応なら対象を示す診断を検査します。

## 対応履歴

2026-12-26　初回アーキテクチャレビューで登録しました。

694b895 統合時の開発 SDK（SHA-256 先頭 `be49773755b7`）のコピーでも両ケースで同じ結果でした。
