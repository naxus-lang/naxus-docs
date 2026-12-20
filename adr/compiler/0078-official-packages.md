# M25.3 公式パッケージの統合

Status: Accepted

repos: [naxus-compiler#2429de5, naxus-lsp#45ba3e8]

## 決定

初回バイナリ配布前に公式ライブラリの名前と配置を統一する。
利用者は SDK 内部の分類を覚える必要がなく、HTTP の宣言と設定を同じ場所から読み込める。
[M25.2 の配布構成](0077-mise-project-cli.md) から stdlib ディレクトリを廃止する。
過去の ADR と検証記録の旧パスは当時の配置を示す。

| 旧 import | 新 import |
|---|---|
| stdlib/X | @naxus/X |
| packages/naxus-http/X | @naxus/http/X |
| packages/naxus-db-orm/X | @naxus/orm/X |
| packages/naxus-cqrs/X | @naxus/cqrs/X |
| packages/naxus-app/X | @naxus/app/X |

公式パッケージは SDK の `packages/@naxus/` に同梱し、依存宣言は不要とする。
旧 import は解決せず、移行先を診断に示す。相対 import は変更しない。

```nx
import { Controller, Get, HttpOptions } from '@naxus/http';
import { Scoped } from '@naxus/di';
```

共有ローダーでパッケージ直下の名前指定を、型名に対応する kebab-case のファイル指定に展開する。
例えば HttpOptions は http/http-options.nx を参照する。並列読み込みとキャッシュの記録より先に展開し、
未指定のファイルは依存先でない限り読み込まない。ネストしたディレクトリや extern 宣言はファイルを明示する。
既存のワイルドカード import はディレクトリ全体を対象とする。
ローカル依存の宣言・解決、LSP の配布 SDK 探索は別途扱う。
