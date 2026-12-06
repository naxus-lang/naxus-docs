# コンパイル時 DI

Status: Accepted

repos:

- naxus-compiler#6745cec

ランタイム DI コンテナ（反射・サービスロケータ）は **使わない**。`App` からコンストラクタ引数の型をたどった **推移閉包**だけをコンパイル時に new し、LLVM IR に展開する。循環依存はコンパイルエラー。

**配置（既定）**: DI オブジェクトを 1 回の **`malloc` アリーナ**に載せ、`App.run()` 後に `free`。`naxus graph` でバイト見積もりとスタック候補を表示し、候補のときのみ `compile --di-stack` でスタック `alloca` も選べる。

Nest 風の `@Injectable` / `@Module` / `bootstrap` は **採用しない**。依存は **import** と **コンストラクタの型**だけで表す。