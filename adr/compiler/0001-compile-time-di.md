# コンパイル時 DI

Status: Accepted

repos:

- naxus-compiler#98cd6e0

ランタイム DI コンテナ（反射・サービスロケータ）は **使わない**。`App` からコンストラクタ引数の型をたどった **推移閉包**だけをコンパイル時に new し、LLVM IR に展開する。循環依存はコンパイルエラー。

**配置（既定）**: DI オブジェクトを 1 回の **`malloc` アリーナ**に載せ、`App.run()` 後に `free`。`naxus graph` でバイト見積もりとスタック候補を表示し、候補のときのみ `compile --di-stack` でスタック `alloca` も選べる。

Nest 風の `@Injectable` / `@Module` / `bootstrap` は **採用しない**。依存は **import** と **コンストラクタの型**だけで表す。

追補：[0028](0028-di-scope-dependencies.md) と [0029](0029-lexical-child-di-boundaries.md) で、上記のアプリ共有に加えて子の生成入口を導入した。子だけが必要とする共有依存も親に一度だけ配置し、子自身の配置と解放はその境界で行う。

[0040](0040-class-composition.md) で、直接 import した宣言からコンストラクタ引数を合成できるようにした。合成後の引数は手書きの引数と同じ循環・スコープ・配置の検査を受ける。[0041](0041-optional-dependency-policies.md) の規則を指定した場合は、許可する依存先も検査する。
