# ClassRef による依存の選択と転送メソッドの生成

Status: Accepted

repos:

- naxus-compiler#98cd6e0

## 背景と決定

機能の追加に合わせてファイルごとに Handler を登録し、メッセージ型から呼び出しを解決したい。登録規則をパッケージに置けるよう、[メソッドの合成](0038-compile-time-call-composition.md) に加え、クラス宣言を対象にする `compose(target: ClassRef)` を認める。1 定義にはどちらか一方を宣言する。参照はコンパイル時に限り有効。

```nx
import { QueryHandler } from './query-handler.nx';

@decorator()
class Dispatch {
  compose(target: ClassRef) {
    let handlers = target.getImports().withDecorator(QueryHandler);
    target.inject(handlers);
    target.forwardOne("execute", handlers.getMethods("handle"));
  }
}
```

### 対象の収集

- `import * from './queries';` は指定ディレクトリ直下の通常ファイルのうち拡張子が .nx のものをファイル名順に読み込む。再帰探索、シンボリックリンクの追跡、別名の構文は導入しない。通常の命名・重複・循環検査に従う。同じ宣言への直接 import は 1 件にまとめる。
- `Program.direct_imports` は宣言元のクラス名ごとに直接読み込んだ名前を順に保持する。AST を組み立てる側は import がなければ空のマップを渡す。
- `getImports()` は直接 import した DI class、`getDependencies()` はその時点で対象がコンストラクタで受け取る DI class を返す。`withDecorator(D)` は合成元を含む役割で絞る。`getMethods("handle")` は各候補の宣言を指定する。
- クラス用の本体は初期化付きの型推論による let と合成操作に限る。任意の関数や外部 I/O は実行しない。

### 生成と検査の順序

1. デコレータ定義と [役割の合成](0041-optional-dependency-policies.md) を解決する。
2. 各対象の複製上で規則を記述順に評価する。`inject` は同じ型の既存引数を再利用し、なければ内部用の引数を 1 個追加する。既に複数あれば拒否する。他クラスの生成結果には依存できない。
3. `forwardOne` は候補ごとに具体的な struct 引数 1 個のメソッドを選び、同じ引数型と戻り型を持つ通常のメソッドを合成する。明示的な void では呼び出し文を、値を返す場合は return 文を生成する。転送先の欠落、ジェネリック、可変長、同じ引数型の重複は拒否する。対応する候補が 0 件の型を呼べば通常のメソッド解決で失敗する。
4. 全クラスに生成結果を反映してから [オーバーロード](0039-method-overloads.md)、入口の合成、依存制約、内部ルーターの追加、スコープ検査、DI 配置へ進む。通常の型検査とコード生成を共有する。

## 結果

Handler の選択基準やメソッド名は .nx に置く。実行時の登録表、型探索、Bus 専用の IR は不要。既存の 1 ファイル 1 宣言とプログラム内の名前の一意性は維持する。ブロードキャストと EventBus は今回の対象外。

`mise run aot-cqrs` で直接 DI、同一スコープでの共有、複数の引数型、ファイルの追加、重複時の check と compile の診断を検証する。
