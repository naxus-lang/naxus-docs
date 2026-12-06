# ADR と実装の同期

Status: Accepted

設計がコードから離れると、未実装の ADR やドキュメント未更新の実装が残る。**完全自動同期は目指さない**が、以下で摩擦を下げる。

## ルール

1. **言語仕様・公開境界を変える PR**  
   理想は **naxus-docs の ADR 更新** と **naxus-compiler（など）のコード PR** を同じ変更セット、または同日の連続 PR にすること。

2. **ADR の実装メモ（任意 YAML）**  
   各 ADR の冒頭に、最後に整合したコミットを書く:

   ```yaml
   repos:
     - naxus-compiler#deb3219
   ```

3. **設計先行**  
   実装前の ADR は `Status: Proposed` とし、Accepted にするタイミングで `repos:` を付ける。

4. **naxus-docs の CI（将来）**  
   markdown lint、内部リンクチェックを docs 側に置く。コード repo の test/build とは別。

## Consequences

- 1 リポジトリだけの PR でも禁止しない（小さな修正）。**仕様を変えたときだけ**セット更新を強く推奨する。