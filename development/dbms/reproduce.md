# 5 製品の測定と追加試験を再現する

[調査の要点](README.md)・[実測値と計測範囲](measurements.md)・[追加試験のコード](examples.md)

Naxus と PostgreSQL を同じ Mac で実行する試験は、[初版の多段索引](bulk.md#再実行手順)、[末尾追加の改善](append.md#再実行手順)、[任意位置の挿入・更新・削除](edits.md#再実行手順)、[本文分離後の再比較と連続変更](spread.md#再実行手順)、[旧版回収と同期公開の 3 者比較](reuse.md#再実行手順)、[連続挿入の遅延と WAL の測定](latency.md#再実行手順)、[多段索引の WAL と遅延の内訳](tree-wal.md#再実行手順)、[WAL と旧版回収の統合・索引キャッシュ](managed-wal.md#再実行手順)、[同期中の待ちと空きの集約、検索](compact-wal.md#再実行手順)、[連続更新の待ち時間](elastic-wal.md#再実行手順)、[連続挿入の入力と同期](ingest.md#再実行手順)、[更新と WAL 追記](update.md#測定記録と再実行手順)・[削除の WAL と OS 別の測定](reserve.md#再実行手順)を参照してください。

[テーブルごとの行指向と列指向](table-layout.md#再実行手順)と[公開記事の部分索引](public-index.md#再実行手順)、[公開率と更新の追試](public-changes.md#再実行手順)では、同じ Mac 上で PostgreSQL と DuckDB を使います。[WAL 初版](table-wal.md#再実行手順)と[変更ページの並行書き戻し](background-checkpoint.md#再実行手順)は同じ環境で PostgreSQL と比較します。

macOS と Ubuntu Server の両方で 19.0 と比較するには、[両環境の再実行手順](platform.md#再実行手順)を参照してください。

同期の制御を切り替え、同じデータベースで変更を続ける手順は[長時間試験](sync.md#再実行手順)にあります。

## 基準となる表を作る

測定基盤は [naxus-dbms の 76063b8](https://github.com/naxus-lang/naxus-dbms/tree/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/) です。Docker Desktop の Linux ARM64、Compose v2 とホストの Python 3.9 以降を使います。2 リポジトリを同じ親ディレクトリに置き、以下はその親から始めます。イメージ、必要な容量、各コマンドの操作は[測定基盤の README](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/README.md)を確認してください。

```sh
cd naxus-dbms/benchmarks
git rev-parse HEAD
sh lab.sh test
sh lab.sh all
cat out/last
```

`all` は専用の Compose プロジェクトで、新規表での更新、停止・再起動後の照合、集計、内部計測を順に実施して停止します。1 回で [測定表](measurements.md) の 1 試行分です。2 試行を採るには `all` をもう 1 回実行します。初回に認証情報を作り、表と専用ボリュームは保持します。再実行ごとに新規表が増えます。Oracle の試験用表領域は上限 1 GiB です。`out/lab.env` はローカルに保持し、共有資料に含めません。

出力先は `out/` です。`run` と `verify` で 3 製品の更新・再起動後の照合を確認します。`internal` の同じ JSON にある `samples_ns` と `internal_ns` を別々に集計します。`analytics` は通常応答だけの別走行です。測定中に失敗した `.tmp` は集計に使いません。

## 元の標本から中央値を再計算する

引き続き `naxus-dbms/benchmarks` が作業ディレクトリです。次の例は現在の表の `internal` の結果を読みます。1 条件の中央値は 10 標本を昇順にした中央 2 つの平均です。単位は ns から ms に変換します。

```sh
python3 -B - <<'PY'
import json
from pathlib import Path
from statistics import median, quantiles

table = Path("out/last").read_text().strip()
paths = sorted(Path("out").glob(f"{table}-internal-*.json"))
if not paths:
    raise SystemExit("internal の結果がありません")
for path in paths:
    data = json.loads(path.read_text())
    print(path)
    for name, engine in data["engines"].items():
        assert engine["verified_rows"] == 100000
        for field in ("samples_ns", "internal_ns"):
            for case, ns in engine[field].items():
                assert len(ns) == 10 and min(ns) > 0
                q1, _, q3 = quantiles(ns, n=4, method="inclusive")
                print(name, field, case, *(round(x / 1e6, 4) for x in (q1, median(ns), q3)))
PY
```

測定基盤の `sh lab.sh report` に JSON を渡すと結果を再表示できます。条件を変えていない 2 試行は `sh lab.sh compare` に基準側・比較側の JSON を順に渡して確認します。

## 追加試験を実行する

[コード付録](examples.md)の各節は同じ Docker クライアントに標準入力で渡せます。以下の手順は基準表の再利用を前提とします。まず各節の Python をローカルの新しい作業ディレクトリに取り出します。実行前に内容を確認できるように抽出と実行を分けています。

```sh
examples=../../naxus-docs/development/dbms/examples.md
trial=$(mktemp -d out/architecture.XXXXXXXX)
python3 -B - "$examples" "$trial" <<'PY'
from pathlib import Path
import re
import sys

doc = Path(sys.argv[1]).read_text()
dest = Path(sys.argv[2])
names = ("servers", "controls", "write", "chsort", "hist", "duck", "art", "spacing")
for name in names:
    section = doc.split("\n## " + name + "\n", 1)[1].split("\n## ", 1)[0]
    source, = re.findall(r"^```python\n(.*?)^```$", section, re.M | re.S)
    compile(source, name, "exec")
    (dest / (name + ".py")).write_text(source)
print(dest)
PY
```

次の例は 8 項目を順に実行します。`analytics` で 4 サーバーを起動し、保存済みの表を再照合します。これでバッファー状態が変わるため、個々のヒット数まで一致する保証はありません。`hist` は Oracle の試験利用者に専用複製を作り、確認後にこの複製だけを削除します。既存の試験表は変更しません。他の比較はセッション内の一時表または読み取りです。DuckDB はコンテナ内で既存 DB を読み取り専用で開きます。

```sh
(
    set -eu
    trap 'sh lab.sh stop' EXIT
    sh lab.sh analytics
    for name in servers controls write chsort hist duck art spacing
    do
        docker compose --env-file out/lab.env -f docker/compose.yaml \
            run --rm -T client - "$(cat out/last)" \
            < "$trial/$name.py" > "$trial/$name.log"
        grep -v '^samples ' "$trial/$name.log"
    done
)
```

標本は各ログの `samples` 行に ns 単位で記録されます。条件名ごとの配列は検算済みの値です。`ms` 行と `ch` 行にはブロック別の中央値を表示します。`servers` と `hist` は計画・件数・バッファー取得の確認専用です。元の調査では各項目を個別に起動しました。時間の再現性を調べる際は、同時に動いているコンテナ、ホストの負荷、表の状態も記録します。

| 項目 | 確認する値 | 比較上の注意 |
|---|---|---|
| [servers](examples.md#servers) | 4 製品の実際の行数、バッファー、区画数 | 共通の時間測定とは別に取得します。 |
| [controls](examples.md#controls) | PostgreSQL の並列ワーカーと行幅、MySQL の索引指定 | 永続表と一時表の絶対時間は分けます。 |
| [write](examples.md#write) | MySQL で 1,000 件更新、更新後と取消後の両列合計 | 確定を含まない UPDATE の時間です。 |
| [chsort](examples.md#chsort) | ClickHouse のパート・区画、read_rows、read_bytes、elapsed_ns | パート数や区画の境界が違えば、読み取り量が変わります。 |
| [hist](examples.md#hist) | Oracle のヒストグラム種別、推定と実出力、LAST_CR_BUFFER_GETS | 各設定 2 回の経路を見ます。 |
| [duck](examples.md#duck) | DuckDB の集計演算名、投影列、行・行グループ数 | 数値だけの一時表と本文を持つ永続表は分けます。 |
| [art](examples.md#art) | DuckDB の `extra_info.Type` | 演算子名だけで分類しません。 |
| [spacing](examples.md#spacing) | 同じ 97 組で間隔としきい値を変えた実行演算名 | 設定の比較は同じ点数間隔の中で行います。 |

応答や件数の不一致は失敗として扱います。経路が変わった場合は版・統計・行数・設定・データ配置を確認してから時間差を解釈します。既定の計画が同じだった場合も、製品をまたいで内部タイマーの範囲が一致するわけではありません。
