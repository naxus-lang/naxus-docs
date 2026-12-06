# コンパイラは LLVM にリンクしない

Status: Accepted

repos:

- naxus-compiler#6745cec

**naxus コンパイラ（Rust）は LLVM ライブラリにリンクしない。** `.nx` から **テキストの LLVM IR（`.ll`）** を生成するだけとする。

**実行・リンク**は外部ツールに任せる:

- `llvm-as` + `lli` — console 未使用 IR のスモーク
- **AOT（推奨）**: `clang` + [`runtime/naxus_rt.c`](https://github.com/naxus-lang/naxus-compiler/blob/main/runtime/naxus_rt.c)（`console.log` など）

**理由**: Rust ビルドを軽く保ち、mise で pin した LLVM バイナリと役割分担する。inkwell 等のランタイム LLVM 依存をコンパイラ本体に入れない。