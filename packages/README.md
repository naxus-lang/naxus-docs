# 公式パッケージ

M26.2.8 の開発版では全20公式パッケージに `type = "module"` を指定しています。`@naxus/math` は共通配置、`@naxus/di` はターゲット別、`@naxus/browser`、`@naxus/store`、`@naxus/forms`、`@naxus/store-forms` と `@naxus/router` は JS 専用、残る13件は Native 向けです。[共通実装とターゲット別実装の選択規則](../adr/compiler/0087-browser-rendering.md#パッケージの種別とターゲット)を参照してください。

- [ブラウザの DOM とイベント](browser.md)
- [Store と都市検索](store.md)
- [フォームと Store の連携](forms.md)
- [ブラウザのルーティング](router.md)
- [HTTP サーバー](http.md)
- [ファイルとストリーム](io.md)
- [実行引数とパス](process.md)
- [PostgreSQL のクエリと行型](orm.md)
- [PostgreSQL](postgres.md)
- [アプリケーションのテスト](testing.md)
- [WebSocket と SSE](websocket.md)
