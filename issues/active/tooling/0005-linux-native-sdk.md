# TOOLING-0005 配備先の Linux 向け SDK と実行形式の成立が未検証

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #54](https://github.com/naxus-lang/naxus-docs/issues/54) です。

| 項目 | 内容 |
|---|---|
| 種別 | 調査・検証 |
| 状態 | Open |
| 重要度 | High |
| 分類 | SDK・移植性 |
| 関連工程 | M32.8.2・M25・M27.13 |
| 関連リポジトリ | naxus、naxus-realworld-example-app |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

本体 902bd45 の `README.ja.md` 13–25 行、`compiler/scripts/bootstrap/build-workspace.py` 26–55 行、`compiler/runtime/naxus_bootstrap.c` 65–85 行は既存 SDK の準備とホスト別のリンク処理を示します。アプリ 714e99f の `apps/server/auth/bridge-ffi.nx` の macOS 用接続と、撤回済み M27.13 案 `tools/ops/release.py` 43–101 行、`context.py` 13–27 行の Linux amd64 用検査には環境差があります。

## 影響範囲

macOS arm64 の実行ファイルや ELF ヘッダーの検査だけでは Linux で動くことを示せません。依存の棚卸しは COMMON-0003 で行います。

## 改善案

本体・SDK でホストの初期準備、Naxus 製のビルド、LLVM・リンカーと OS 依存を分離します。Linux 上での自己ビルドとクロス生成を比較し、対象 CPU・ABI と配布方法を相談します。アプリは TOOLING-0004 の出力と認証・画像・DB を対象にします。

## 解決条件と検証方法

クリーンな Linux amd64 で Web と API の実行ファイルごとにリンク先、同梱物、起動、停止、再起動を照合します。API で HTTPS・署名・DB、Web で公開 API 経由の SSR・英日画像を確認します。Web に DB 接続情報や署名鍵を含めず、API に公開資産を要求しません。初期 SDK の由来と使用工程を記録し、対象処理の代替実装を同梱・起動しません。
