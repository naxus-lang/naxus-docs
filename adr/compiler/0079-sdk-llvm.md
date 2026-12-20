# SDK の LLVM バックエンド

Status: Accepted

repos: [naxus-compiler#2429de5]

## 決定

[ADR 0003](0003-compiler-no-llvm-link.md) の実行時の扱いを変更する。

macOS arm64 のプロジェクト用 build、run は同梱の LLVM 20.1.8 で Naxus の IR を検証・最適化し、オブジェクトを生成する。
利用者の clang の更新で Naxus の IR の解釈や最適化が変わることを避ける。
C、アセンブリ、追加の --link 入力と最終リンクは引き続き Apple clang（または CC）に任せる。
OS SDK、C のコード生成、リンカの版は固定されない。

- backend/llvm/VERSION が実行時の要求版。mise.toml と mise.lock で開発用アーカイブを固定し、更新時は三者を同期する。
- 開発環境では mise run build が llvm-config の版を照合し、静的ライブラリから AArch64 用の共有ライブラリを作る。Rust 単独のビルドと LSP は LLVM にリンクしない。
- SDK では bin/naxus が隣接する lib/libnaxus_llvm.dylib をロードする。doctor とコード生成は 版取得の nx_llvm_version_v1、コード生成の nx_llvm_emit_v2 と LLVM の版を照合する。欠落・不一致時は停止し、外部の LLVM を探索しない。
- 既定値はデバッグが O0、リリースが O2。[ADR 0080](0080-hierarchical-manifest.md) の設定に従い O0〜O3 を指定できる。ターゲットは arm64-apple-macosx11.0.0、CPU は apple-m1、再配置は PIC。これはオブジェクト生成設定であり SDK の対応 OS 下限の保証ではない。
- compile はテキスト IR 出力を維持し、プロジェクトの IR キャッシュも再利用する。利用者の実行ファイルには LLVM をリンクしない。
- 配布試験で CC に .ll や .bc が渡らないこと、SDK の移動、版の不一致と欠落、HTTP、外部 C 連携を確認する。

## 境界

他ターゲットの既存ビルド、開発用の外部ツールを使うベンチマークは別経路として維持する。
パッケージの事前コンパイル、Bitcode の公開仕様、LTO、インメモリ IR への移行は今回の対象外とする。

## 初回検証

Apple Silicon のローカル環境で 54 例を O0・O2 の両方で Mach-O arm64 に変換した。
隔離した mise で doctor、ビルド、実行、依存ライブラリの欠落と版違い、HTTP 200、C 連携を確認した。
このビルドでの共有ライブラリは 34,186,720 バイト、圧縮 SDK は 17,352,342 バイト。
Hello の実行ファイルの動的依存はデバッグ・リリースとも libSystem のみ。実行性能の比較は未実施。
