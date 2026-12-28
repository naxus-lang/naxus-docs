# LANGUAGE-0001 仕様にある byteLength と charAt を自己ホスト版が拒否する

> 2026年12月28日の移行記録です。現在の状況と更新先は [GitHub Issue #32](https://github.com/naxus-lang/naxus-docs/issues/32) です。

| 項目 | 内容 |
|---|---|
| 種別 | バグ |
| 原因区分 | 実装由来 |
| 判定根拠 | 既存仕様の文字列操作を受ける TextCall の引数なしの分岐と apply に対象操作が欠落し、生成前に拒否しています。 |
| 本人レビュー | |
| 設計検証 | |
| 状態 | Confirmed |
| 重要度 | Medium |
| 分類 | 仕様との不一致 |
| 関連工程 | M32.7.1・M13・M25・M26 |
| 関連リポジトリ | naxus、naxus-docs |
| 終了日 | |
| 終了根拠 | |

## 確認した事実と根拠

M26.5.2 抽出後の保存 SDK（naxus-compiler SHA-256 先頭 3aeb4695b33b、ソース基準 e129b0b） の Native・JS 両方で `"日".byteLength()` は missing string argument、`"𐐀".charAt(0)` は unsupported string call charAt です。`"日".length()` は両方で 1 でした。language/strings.md と ADR 0054 は両メソッドを記載しています。

## 原因の仮説と影響範囲

compiler/src/semantic/body/calls/text-call.nx の引数なしの分岐は length のみで、apply に charAt がありません。仕様例を開発版へ移す際に失敗します。

## 改善案

自己ホスト版の検査・各生成器の対応を揃え、移行中の制限は利用者向けに明記します。

## 解決条件と検証方法

日・補助平面文字・空文字でバイト長と一文字取得を照合し、負の位置・末尾・範囲外の charAt も ADR 0047 に従うことを試験します。
