# Desktop の起動とウィンドウ設定

[M32.1.1 で決定した設計](../adr/compiler/0087-browser-rendering.md#m32-の-desktop-の起動)です。macOS 向け開発 SDK では、次の起動方法を使えます。

## 最初のウィンドウを開く

`main.nx` の `@DesktopApplication` で最初に表示するコンポーネントを一度だけ登録します。`App.run()` で `DesktopHost.open()` を呼ぶと、そのコンポーネントをウィンドウに表示します。以下の例では画面の import を省略しています。

```typescript
import { DesktopApplication } from '@naxus/app';
import { DesktopHost } from '@naxus/desktop/desktop-host';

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

## 閉じる前に確認する

主ウィンドウを閉じる操作とアプリの終了要求には、`root` に登録したコンポーネントの `onClose(): boolean` を使えます。引数のない同期メソッドです。定義を省略した場合はそのまま閉じます。

次の例では、編集中の本文と最後に保存した本文が一致する場合だけ終了を許可します。

```typescript
onClose(): boolean {
    if (this.body == this.saved) { return true; }
    return false;
}
```

`true` を返すと終了処理に進み、`false` を返すと画面と購読を維持して編集を続けられます。保存の確認が必要なら、アプリ側で保存に成功したときや明示的に破棄したときにだけ許可します。保存の取消や失敗時には `false` を返します。メソッドがエラーで中断した場合も閉じません。

分離したペインの窓を閉じると元の位置に戻るため、この確認は行いません。コンポーネントの解放処理は従来どおり `onDestroy()` で行います。

## WindowOptions

設定が不要なら `return this.desktop.open();` だけで起動できます。すべての項目を個別に省略できるので、タイトルだけを指定する場合は次のように書けます。タイトルには表示言語や開く文書に応じて決めた文字列も渡せます。

```typescript
return this.desktop.open({ title: "ノート" });
```

`open` に渡す設定の型は次のとおりです。型名を明記するときは `@naxus/desktop/window-options` から `WindowOptions` を import します。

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

## macOS 向け開発 SDK

[都市検索の例](https://github.com/naxus-lang/naxus/blob/f93114186cf0880488d4e6b7c1f7b871978f372b/compiler/examples/store-desktop/main.nx)は `DesktopHost.open()` を使います。[旧起動 API](../adr/compiler/0087-browser-rendering.md#m32-の旧記法と診断)はコンパイルエラーになります。寸法の設定が無効な場合、ウィンドウを開く前に `open` が `1` を返します。

macOS の実装は省略した幅と高さに従来の 460 × 460 を使い、軸ごとに上下限を反映します。M32 の標準サイズの数値は未決定です。

### 複数行の本文を編集する

外部テンプレートの `textarea` に、コンポーネントの文字列を結び付けます。`#left` はこの編集欄を指します。

```html
<textarea #left [value]="body" (input)="edit(left.value)"></textarea>
```

コンポーネントに本文と入力時の処理を用意します。

```typescript
body: string = "";

edit(text: string): void {
    this.body = text;
}
```

読み込んだ文字列を `body` に設定すると、改行を保って表示します。日本語の変換途中の文字は編集中の欄に表示されます。確定した変更を `edit` で受け取り、変換を取り消すと入力前の選択に戻ります。取り消し・やり直しによる本文の変更も同じメソッドで受け取れます。

[開発 SDK の複数行編集の試験例](https://github.com/naxus-lang/naxus/tree/de831bf6affb9cb5791b96fb20e45f7daa6f7522/compiler/scripts/bootstrap/fixtures/desktop-edit)では、アプリの初期化時にテキストを読み込みます。[試験手順](https://github.com/naxus-lang/naxus/blob/de831bf6affb9cb5791b96fb20e45f7daa6f7522/compiler/scripts/bootstrap/test-desktop-edit.py)で設定ファイルと入出力の処理を補い、作業用の文書を用意します。

### 文書を二つのペインで編集する

[テキストメモの例](https://github.com/naxus-lang/naxus/tree/main/compiler/examples/text-editor)を作業用にコピーし、そのディレクトリで `naxus build`、`naxus run` を実行します。見本を残すには「別名で保存」を選びます。

検索欄とファイル一覧、左右の編集欄を一つの窓に表示します。両方の編集欄が同じ文書の本文と履歴を共有し、選択とスクロール位置は別々に保ちます。編集欄を選び、編集メニューの「ペインを分離・再結合」で別窓へ移します。分離した窓を閉じると元の位置に戻ります。

テキストメモでは[閉じる前の確認](#閉じる前に確認する)を使い、日本語変換中や、保存を取り消したとき、書き込みに失敗したときに本文と履歴を保ちます。[文書とペインの寿命](../adr/compiler/0088-common-ui-ir.md#m3234-の文書とペイン)を参照してください。
