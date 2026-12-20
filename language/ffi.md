# C ABI と外部資源

CStr は内部 NUL を拒否します。終端を保証できない文字列は呼び出し前に複製します。CBytes は string、Slice<u8>、借用 CBytes を受け取れます。外部資源の解放関数とハンドルの関係は [I/O](../packages/io.md) に例があります。

[ADR 0055](../adr/compiler/0055-file-io-and-native-ownership.md) · [ADR 0067](../adr/compiler/0067-c-abi.md)
