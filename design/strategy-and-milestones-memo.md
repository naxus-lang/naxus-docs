# 戦略・マイルストーン メモ（対話整理）

Status: **メモ**（ADR ではない）。方針が固まったら `adr/` に昇格する。

## エコシステムの層（std / モジュール / 公式）

| 層 | 中身 | 例 |
|----|------|-----|
| 言語組み込み（builtin） | `.nx` だけでは表現しづらい最小 I/O | `console.log`、MVP 想定の `Http.serve`（後で std へ移行可） |
| C runtime | AOT でリンクする実装 | `runtime/naxus_rt.c`、将来 `naxus_http.c` |
| **std**（公式 `.nx`） | 汎用 API、フレームワーク非依存 | 将来 `Http` / `Router` / `Json` |
| **公式フレームワーク**（オプション・import） | Nest **風**の opinion | 将来 **`naxus-atlas`**（MVP では未作成） |
| **スターター** | 5 分で動かす1本 | 公式別リポ **`naxus-kickstart`**（compiler の `examples/nest-hello` は作らない） |
| サードパーティ | 公式リポ群の外 | コミュニティ製パッケージ |

- **「モジュール」≠ サードパーティ**。公式でも import するオプションパッケージ（`naxus-atlas`）があり得る。
- 原則: **言語は薄く、Nest っぽさはモジュール**。MVP の `Http.serve` は時短用例外。

## リポジトリ・命名

- ドッグフードの顔: **`naxus-kickstart`**（Controller / Service / `curl`）
- 将来 FW 雛形: **`naxus-atlas`**
- `naxus-web-server` は HTTP **実装リポ**に見えるためスターター名には不採用
- `naxus-compiler` は **Http builtin + runtime + 最小 example** のみ。大きなサンプルは kickstart 側

## コンパイラ実装の整理

- **`naxus-syntax/src`**: `ast/`, `diagnostic/`, `lex/`, `parse/`, `program/`, `sem/` に分割済み（公開 API は従来どおり）
- 規模感: syntax 全体 ~2k 行、`parser.rs` ~600、`codegen.rs` ~800 — まだ **丸ごと書き直せるサイズ**
- 1 ファイル目安: 〜400 行快適、600 行は次に触るとき **同フォルダ内で分割**
- **セルフホスト**: 長期ゴール。当面は **Rust を bootstrap host**。全面書き直しは早い；順序は文字列 → kickstart → parser 切片の Naxus 化
- rustc 相比: クレート大量分割 + dev-guide はまだ不要；**パイプライン順フォルダ + README** で十分な段階

## Nest 風・インフラの誤解整理

- **GC**: AOT ネイティブなら V8 型 GC は不要。DI **アリーナ**（`sem/layout.rs`）は静的配置の話
- **AWS / npm 級エコシステム**: Nest 風 MVP の前条件ではない。順序は HTTP → 文字列/JSON → ルーティング → 必要なら `extern` / SDK
- Nest だけだと **Web フレームのデモ言語**に見えやすい

## 言語として「申し分ない」柱

1. 計算モデル・型の一貫性  
2. 複数ファイル + import（+ compile-time DI）  
3. コンパイル時エラー・LSP  
4. ローカル再現可能な実行（AOT）  
5. **文字列・配列・I/O**（まだ弱い）  
6. 他人が README だけで試せる例  

### Nest 以外に作りたいアプリ例

| アプリ | 証明するもの |
|--------|----------------|
| kickstart HTTP API | 多クラス DI・import |
| CLI（stdio・終了コード） | フレーム不要の言語芯 |
| ベンチ／計算ループ | 性能・制御 flow |
| 設定ローダ / HTTP クライアント | 文字列・`extern` |
| ミニ tick / ゲームループ | エンジン帝国の予告編 |

**最短セット**: kickstart + CLI + ベンチ +（文字列後）設定 or HTTP クライアント。

### マイルストーン「100」

公式の世界共通リストはない。チェック用の叩き台は本メモ末尾 [付録: 課題100（叩き台）](#付録-課題100叩き台) を参照。進捗は将来 `design/language-milestones.md` に Done 列を足してもよい。

## マネタイズ・覇権（夢含む）

- ソフトは **基本無料**；儲けは **マネージド・B2B 支援・スポンサー・自社プロダクト** が多い
- Rust 型: Foundation 会費・採用・Ferrous 的支援（**言語ライセンス売りではない**）
- Prisma 型: OSS ORM + **クラウド従量**
- 「言語覇権 → DB / クラウド / エンジン」は **縦積み**が筋。同時全開は非現実的
- 覇権の楔は **「誰が何を書くときのデフォルトか」1 文**から（例: Nest っぽい API をネイティブで）

## メモリ管理: インメモリ KV を最初にトライする件

**結論: 方向性は良い。ただし「言語 + ランタイムの前提」のあとがよい。**

### なぜ KV が「最初のメモリ課題」として推されがちか

- **動的な確保・解放・寿命**を学べる（DI アリーナは主に **起動時固定**）
- キー・値・ハッシュ表は **DB / キャッシュ帝国**の最小形
- バックエンド開発者に説明しやすい（Redis の超簡易版）
- C runtime で実装 → `extern` で `.nx` から触る、という **段階的**道がある

### Naxus 上の注意

| 項目 | メモ |
|------|------|
| 前提 | **文字列型**、値のエンコード（当面は `double` だけでは KV として弱い） |
| DI アリーナとの役割分担 | アリーナ = **オブジェクトグラフ**；KV = **連想データ**（別レイヤ） |
| 順序案 | ① 文字列 ② runtime に小さな `naxus_kv`（または std）③ kickstart から参照 ④ 寿命ポリシー（プロセス終了まで / LRU 等）を ADR 化 |
| やりすぎない | 最初から分散・永続化・TLS は不要。**単一プロセス・単一スレッド・get/set/del** で十分 |

### 推奨ファーストステップ（実装時）

1. **スコープ固定**: `string -> string` または `string -> double` のインメモリのみ  
2. **置き場**: 実装は `runtime/`、表面は将来 `std/kv` または kickstart のデモ Service  
3. **成功条件**: テストから set → get → overwrite → del が通る；DI で `KvService` を ctor 注入できる  

## 次に手を付けやすい順（合意寄り）

1. 文字列（言語）  
2. kickstart + `Http.serve` MVP（compiler + 別リポ）  
3. CLI かベンチのどちらか1本  
4. インメモリ KV（runtime + 薄い API）  
5. 本メモの課題100を Done 更新しながら ADR 化が必要なものだけ `adr/` へ  

---

## 付録: 課題100（叩き台）

進捗管理用。✅ = 一部または完了済み（2025-12 時点の目安）。

### A. フロントエンド（20）

1. ✅ 字句・構文　2. ✅ AST　3. ⬜ 列位置　4. ⬜ 回復パース　5. ⬜ 複数診断　6. ⬜ fmt　7. ⬜ コメント保持　8. ⬜ Unicode 識別子　9. ✅ import　10. ⬜ export　11. ⬜ トップレベル関数　12. ⬜ extern load 配線　13–20. ⬜ ジェネリクス／トレイト／enum／match／マクロ／async／テスト属性／doc コメント ほか

### B. プログラム・ツール（15）

21. ✅ main + import 閉包　22. ✅ kebab↔Pascal　23. ⬜ naxus.toml　24. ⬜ lock　25. ⬜ fmt CLI　26. ⬜ check CLI　27. ✅ layout/graph　28–30. ⬜ watch／cache／registry　31–35. ⬜ LSP 定義・補完・デバッグ等

### C. 意味論（15）

36. ✅ compile-time DI　37. ✅ check MVP　38–50. ⬜ 文字列・bool・配列・map・span・エラー型・const 等

### D. コード生成・ランタイム（15）

51. ✅ LLVM IR　52. ✅ console + rt　53. ⬜ Http.serve　54. ⬜ 文字列 rt　55. ⬜ メモリ方針文書　56–64. ⬜ 例外・クロージャ・スレッド等　62. ✅ DI arena layout　65. ⬜ DWARF

### E. std・相互運用（15）

66–80. ⬜ std 分割・ファイル I/O・HTTP クライアント・JSON・DB・TLS・WASM 等

### F. 信頼・採用（20）

81. ⬜ Language Reference　82. ✅ ADR/GLOSSARY　83–88. ⬜ semver 運用・ベンチ・ギャラリー　89. ⬜ サンプルアプリ5本　90–99. ⬜ チュートリアル・互換・コミュニティ　100. ⬜ **デフォルト楔 1 文**

---

更新: 対話ベースで作成。仕様変更時は該当 ADR を正本とする。