# 言語の判定は SDK の解析器に集約する

Status: Accepted

repos:

- naxus-compiler#4435c83
- naxus-lsp#0cec59e

## M32.2.3 の決定

[#50](https://github.com/naxus-lang/naxus-docs/issues/50) と [#56](https://github.com/naxus-lang/naxus-docs/issues/56) の案 C で、従来の Rust クレートへの依存を終了します。Rust の LSP がエディタと通信し、同じ SDK の Naxus 解析器がロード、構文、DI、意味解析、補完と定義の解決を行います。LSP 内にパーサー、入口探索、個別のデコレーター判定を置きません。[SDK の選択と配信](0003-sdk-and-vsix.md)に従います。

CLI と共通のフロントエンドが返す宣言元のファイル、行、列、重大度を使います。1 始まりの Unicode スカラー位置を、該当する文書の本文から 0 始まりの UTF-16 位置に変換します。位置のない解析エラーは対象ファイルの先頭に表示します。

### 保存時と編集中の意味診断

[#141](https://github.com/naxus-lang/naxus-docs/issues/141) の5例は、保存済みの入力にも編集中の本文にも同じ検査を適用します。テストの入口でも、注入されたクラスの非公開フィールドを直接読むと、参照した名前に `private field Store.n` を表示します。公開メソッドを呼び出す場合は許可します。

- 読み取り用の参照を後で使う場合、競合する借用の `&` に `conflicting borrow` と先の参照名・借用開始位置を示します。最後の使用を過ぎた参照は競合しません。
- `Observable` として受け取った値の `next` には `Observable is read-only: next requires Subject` を表示します。元の `Subject` からは送信できます。
- `allowDependencies` 違反は注入先の引数の型名に表示し、`App -> Service -> Store` のような依存経路と制限したデコレーター名を示します。
- 直接注入されたクラスの未呼び出しメソッドも検査します。初期値の型が合わない場合は、その宣言元の `let` に `initializer type mismatch` と期待した型・実際の型を示します。

### 所有ハンドルと借用値

[#143](https://github.com/naxus-lang/naxus-docs/issues/143) では [所有する object](../compiler/0055-file-io-and-native-ownership.md) の移動後に元の変数を読むと、その変数に `use of moved value` と従来の移動済みの説明を表示します。借用する型の不一致は呼び出した関数名に期待する `NativeHandle<T>` を、解放関数の直接呼び出しはその呼び出しに `directly` を含む理由を示します。解放関数の引数や戻り値が宣言と合わない場合は FFI ファイルの関数名に `invalid release function` を表示します。

[外部関数が返した借用値](../compiler/0067-c-abi.md)は、宣言されたブロックと最後の使用を追跡します。次の反復で再使用する場合を含め、借用中に同じ資源を使う呼び出しには `C handle still borrowed` を表示します。

## M25 までの経緯

初版は赤波線（診断）のみ。[M16](../compiler/0063-value-layout.md) で offsetOf のフィールド補完を追加した。編集中の入力位置を UTF-16 から変換し、共有パーサに渡す。保存済みの宣言から具体型の候補を取得する。`naxus-syntax-v0.1.0` タグ以降に LSP リポジトリを scaffold する。

関連: [adr/common/0003](../common/0003-naxus-syntax-release-policy.md)、[adr/compiler/0004](../compiler/0004-semantics-in-naxus-syntax.md)。

[M17](../compiler/0064-lexical-references.md) では、借用の競合位置を診断し、開始位置があればメッセージに含める。型注釈のコロンで Ref・MutRef・Ptr を提示する。ドット入力時は共有パーサが型付き参照引数・単純なローカル借用の参照元を特定し、保存済みの宣言からフィールド名を取得する。未保存の型定義や任意の式の型推論までは扱わない。

[ADR 0065](../compiler/0065-nll-reference-returns-and-views.md) の最後の使用と参照返却の診断も共有する。view の型付き引数と new で構築したローカルのフィールドを補完する。


M25.3（naxus-compiler#2429de5、naxus-lsp#45ba3e8）では [ADR 0080](../compiler/0080-hierarchical-manifest.md) のマニフェスト探索、entry、パス別名と [ADR 0081](../compiler/0081-application-tests.md) のテスト用エントリを CLI と共有する。
テストの意味解析には保存済みのファイルを使う。VS Code 拡張から naxus.toml の変更通知を受け、開いているソースの診断を更新する。
