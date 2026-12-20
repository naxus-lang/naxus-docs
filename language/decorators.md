# デコレータと呼び出しの合成

デコレータはコンパイル時に解釈します。Interceptor の適用範囲と順序は呼び出し経路に影響します。トランザクション境界は処理の入口に置き、依存の生成順は [DI](../compiler/dependency-injection.md) で確認します。

[ADR 0016](../adr/compiler/0016-compile-time-decorators.md) · [ADR 0036](../adr/compiler/0036-interceptor-scopes.md) · [ADR 0038](../adr/compiler/0038-compile-time-call-composition.md) · [ADR 0056](../adr/compiler/0056-method-interceptors.md)
