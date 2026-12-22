# 公式パッケージ

M26.1.1 の開発版では全15公式パッケージに `type = "module"` を指定しています。`@naxus/math` は共通配置で、残る14件は現段階で Native 向けです。[共通実装とターゲット別実装の選択規則](../adr/compiler/0087-browser-rendering.md#パッケージの種別とターゲット)を参照してください。

- [HTTP サーバー](http.md)
- [ファイルとストリーム](io.md)
- [実行引数とパス](process.md)
- [PostgreSQL のクエリと行型](orm.md)
- [PostgreSQL](postgres.md)
- [アプリケーションのテスト](testing.md)
- [WebSocket と SSE](websocket.md)
