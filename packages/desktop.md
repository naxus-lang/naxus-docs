# Desktop の起動とウィンドウ設定

[M32.1.1 で決定した設計](../adr/compiler/0087-browser-rendering.md#m32-の-desktop-の起動)です。現行 SDK には未実装です。

## 最初のウィンドウを開く

`main.nx` の `@DesktopApplication` で最初に表示するコンポーネントを一度だけ登録します。`App.run()` で `DesktopHost.open()` を呼ぶと、そのコンポーネントをウィンドウに表示します。以下の例では import を省略しています。

```typescript
@DesktopApplication({ root: AppComponent })
class App {
    constructor(private desktop: DesktopHost) {}

    run() {
        return this.desktop.open({
            title: "エディタ",
            width: 1200,
            height: 800,
            minWidth: 800,
            minHeight: 600
        });
    }
}
```

この例では初期表示が 1200 × 800、最小サイズが 800 × 600 です。アプリによる最大サイズの制限はありません。Web の入口 HTML や描画先を探すためのタグは不要です。`root` のコンポーネントは[外部テンプレート](../language/templates.md)を使えます。

アプリは一つのイベントループを所有し、終了時に `open()` が結果を返します。ウィンドウを開く前に設定を読み込んだり、初期化に失敗したら `run()` から早期に戻ったりできます。コンポーネントにアプリの起動処理を持たせる必要はありません。

## WindowOptions

設定が不要なら `return this.desktop.open();` だけで起動できます。すべての項目を個別に省略できるので、タイトルだけを指定する場合は次のように書けます。タイトルには表示言語や開く文書に応じて決めた文字列も渡せます。

```typescript
return this.desktop.open({ title: "ノート" });
```

`open` に渡す設定の型は次のとおりです。

```typescript
struct WindowOptions {
    title?: string;
    width?: int;
    height?: int;
    minWidth?: int;
    minHeight?: int;
    maxWidth?: int;
    maxHeight?: int;
    resizable?: boolean;
    fullscreen?: boolean;
}
```

[構造体の初期化規則](../language/syntax.md#m32-の構造体の初期化)に従い、省略した項目には `null` が入ります。`DesktopHost` が次の既定動作を適用します。

| 項目 | 省略時または `null` の場合 |
|---|---|
| `title` | アプリのパッケージ名を使う |
| `width`、`height` | 幅と高さそれぞれに標準サイズを使い、指定済みの上下限に収める |
| `minWidth`、`minHeight` | 省略した軸にアプリ独自の下限を設けない |
| `maxWidth`、`maxHeight` | 省略した軸にアプリ独自の上限を設けない |
| `resizable` | `true`。通常表示でサイズを変更できる |
| `fullscreen` | `false`。通常表示で起動する |

### サイズの決め方

寸法はタイトルバーと枠を除いた表示領域を、画面倍率に依存しない論理単位で指定します。指定する寸法は正の整数です。幅と高さは独立して扱います。

```typescript
return this.desktop.open({ minWidth: 800 });
```

標準の幅が 800 未満なら、初期幅を 800 にします。標準の幅が 800 以上ならそのまま使います。高さには制限を加えません。

- 各軸で最小値が最大値を超える指定は無効です。両者が等しければ、その軸だけ固定できます。
- 自動で範囲内に収めるのは省略した初期寸法です。`width: 640, minWidth: 800` のように明示した初期寸法が範囲外なら設定エラーです。`0` も省略扱いにはなりません。

例えば、初期サイズを 1200 × 800 にして、幅だけを 800 以上 1920 以下に制限できます。上下限は起動後に利用者がサイズを変更するときにも適用します。

```typescript
return this.desktop.open({
    width: 1200, height: 800,
    minWidth: 800, maxWidth: 1920
});
```

### リサイズと全画面表示

`resizable` は通常表示でのサイズ変更、`fullscreen` は起動時の表示方法を制御します。

| `resizable` | `fullscreen` | 起動時 | 通常表示での操作 |
|---|---|---|---|
| `true` | `false` | 通常表示 | 指定範囲内で変更可能 |
| `false` | `false` | 通常表示 | サイズ固定 |
| `true` | `true` | 全画面 | 解除後は指定範囲内で変更可能 |
| `false` | `true` | 全画面 | 解除後はサイズ固定 |

```typescript
return this.desktop.open({
    width: 1280,
    height: 720,
    resizable: false,
    fullscreen: true
});
```

全画面表示中は通常の最小・最大サイズを一時的に適用しません。解除すると直前の通常サイズと制約を復元します。最初から全画面で起動した場合は初期サイズに戻ります。この例では 1280 × 720 に戻り、利用者によるサイズ変更はできません。

## 現行 SDK との差

現行の [都市検索の例](https://github.com/naxus-lang/naxus/blob/60fd9b33caf06598590d1425965bd7266b448efb/compiler/examples/store-desktop/main.nx) は `DesktopApplication.mount<SearchComponent>()` を使います。macOS の共通 UI ではタイトルが `Naxus`、初期表示領域が 460 × 460 に固定されています。M32 で使う標準サイズの数値は未決定です。[旧起動 API](../adr/compiler/0087-browser-rendering.md#m32-の旧記法と診断)は切り替え時からコンパイルエラーになります。
