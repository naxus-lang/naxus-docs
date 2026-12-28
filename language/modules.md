# import とパッケージ

公式パッケージは `@naxus/` から明示的に import します。`naxus.toml` の外部依存と内部用の `[paths]` は別に解決します。通常ビルドから[テスト](../packages/testing.md)は除外します。`mise run structure -- load` で探索処理を確認できます。

[通常の型名はパッケージ単位で一意](../adr/compiler/0085-build-and-packages.md#型名の一意性)です。開発 SDK `0.1.0-alpha.2` では、別々のパッケージが定義した同名のクラスを、それぞれ別のファイルで import して使えます。異なる宣言を一つのファイルに同じ名前で取り込むと `ambiguous import` になります。別ファイルでの参照でも、[エディタの定義ジャンプ](../issues/active/tooling/0007-lsp-package-definition.md)は誤った型を指す場合があります。

## M32 の import と別名

M32.1.1 で決定した構文です。M32.1.2 の開発版では同名のクラスを別名で注入する例を検証しています。配布済みの alpha.2 は未対応です。異なるパッケージが `User` を公開している場合、個別 import で片方または両方に `as` を指定できます。

```nx
import { User as ApiUser } from 'api-contracts';
import { User as LocalUser } from 'local-models';
```

- 別名の有効範囲はこのファイル内です。同じローカル名が異なる宣言を指す場合はコンパイルエラーです。一括 import の記法は変わりません。
- `ApiUser` は `api-contracts` の `User` と同じ型です。DI の解決と `@Available` の制約も維持します。
- `exports: [ApiUser]` と[再公開](../tooling/package-manager.md#m32-の公開範囲と-import)した場合、利用側の公開名は `User` です。`exports` 内に `as` は書けません。両方を公開する場合は、例えば `models/api` と `models/local` にパスを分けます。

[ADR 0078](../adr/compiler/0078-official-packages.md) · [ADR 0080](../adr/compiler/0080-hierarchical-manifest.md)
