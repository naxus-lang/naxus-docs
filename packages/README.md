# 公式パッケージ

M26.2.9 の開発版では全22公式パッケージに `type = "module"` を指定しています。`@naxus/math` と `@naxus/platform` は共通配置、`@naxus/di` はターゲット別、`@naxus/browser`、`@naxus/store`、`@naxus/forms`、`@naxus/store-forms` と `@naxus/router` は JS 専用です。`@naxus/ssr` を含む残り14件は Native 向けです。[共通実装とターゲット別実装の選択規則](../adr/compiler/0087-browser-rendering.md#パッケージの種別とターゲット)を参照してください。

- [ブラウザの DOM とイベント](browser.md)
- [Store と都市検索](store.md)
- [検索、表示設定、コード例の共有範囲](store.md#検索表示設定コード例の共有範囲)
- [フォームと Store の連携](forms.md)
- [ブラウザのルーティング](router.md)
- [初回描画と Platform の試作](router.md#初回描画と-platformm2629-試作)
- [HTTP サーバー](http.md)
- [認証用の乱数・ハッシュ・署名](crypto.md)
- [ファイルとストリーム](io.md)
- [実行引数とパス](process.md)
- [PostgreSQL のクエリと行型](orm.md)
- [PostgreSQL](postgres.md)
- [アプリケーションのテスト](testing.md)
- [WebSocket と SSE](websocket.md)
