# 追加試験で使ったコード

[調査の要点](README.md)・[準備と実行方法](reproduce.md)

2026-12-23 の調査を追試するための記録です。各節は独立した 1 回のクライアント実行に対応します。試験環境とデータは [naxus-dbms の測定基盤](https://github.com/naxus-lang/naxus-dbms/tree/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/)を使用します。この版の接続メソッドはインスタンスの属性を参照しないため、接続だけを取り出す箇所では第 1 引数に `None` を渡しています。通常の試験の入口は [run.py](https://github.com/naxus-lang/naxus-dbms/blob/76063b8d3bf70d7ed71eae48faf7c52e806eb34e/benchmarks/run.py) です。

## servers

**4 サーバーの実行計画と統計**　[PostgreSQL](postgresql.md) の共有バッファー、[MySQL](mysql.md) の実行時件数、[ClickHouse](clickhouse.md) の区画数と列サイズ、[Oracle](oracle.md) の子カーソル別統計を表示します。

```python
import sys, re, os, json, secrets
from contextlib import closing
from drivers.postgresql import PostgreSQL
from drivers.oracle import Oracle
from drivers.mysql import MySQL
from datasets.articles import table_name, check
from workloads.analytics import queries
import clickhouse_connect

t = table_name(sys.argv[1])
cases = queries(t)

def run(c, s):
    c.execute(s)
    return c.fetchall()

def tree(node):
    take = ('Node Type', 'Strategy', 'Actual Rows', 'Actual Loops', 'Plan Rows',
            'Shared Hit Blocks', 'Shared Read Blocks',
            'Workers Launched', 'Heap Fetches', 'Rows Removed by Filter', 'HashAgg Batches')
    print({k: node[k] for k in take if k in node})
    for x in node.get('Plans', []):
        tree(x)

with closing(PostgreSQL.connect(None)) as pg, pg.cursor() as c:
    print('pg', run(c, f"SELECT pg_relation_size('{t}'), pg_indexes_size('{t}'), avg(pg_column_size(s)) FROM {t} s"))
    for (k, (sql, want)) in cases.items():
        check(run(c, sql), want)
        print('pg', k)
        tree(run(c, 'EXPLAIN (ANALYZE, TIMING OFF, BUFFERS, FORMAT JSON) ' + sql)[0][0][0]['Plan'])

with closing(MySQL.connect(None)) as my, my.cursor() as c:
    c.execute('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED')
    print('mysql', run(c, f"select index_name,column_name,cardinality from information_schema.statistics where table_schema='lab' and table_name='{t}'"))
    for (k, (sql, want)) in cases.items():
        check(run(c, sql), want)
        print('mysql', k, run(c, 'EXPLAIN ANALYZE FORMAT=TREE ' + sql))

with closing(clickhouse_connect.get_client(host='clickhouse', username='lab', password=os.environ['LAB_CH'], database='lab',
        settings={'max_threads': 2, 'use_query_cache': 0, 'wait_end_of_query': 1})) as ch:
    print('ch', ch.query(f"select name, data_compressed_bytes,data_uncompressed_bytes from system.columns where database='lab' and table='{t}' order by name").result_rows)
    for (k, (sql, want)) in cases.items():
        q = ch.query(sql)
        check(q.result_rows, want)
        print('ch', k, [(x, q.summary.get(x)) for x in ['read_rows', 'read_bytes', 'result_rows']])
        print('ch', k, '|'.join((r[0].strip() for r in ch.query('EXPLAIN indexes=1 ' + sql).result_rows)))

with closing(Oracle.connect(None)) as ora, ora.cursor() as c, closing(Oracle.connect(None, admin=True)) as admin, admin.cursor() as b:
    print('oracle', run(c, f"SELECT column_name,num_distinct,histogram,num_buckets FROM user_tab_col_statistics WHERE table_name='{t.upper()}'"))
    for (k, (sql, want)) in cases.items():
        ident = 'NX29' + secrets.token_hex(5)
        stmt = sql.replace('SELECT ', f'SELECT /*+ gather_plan_statistics */ /*{ident}*/ ')
        check(run(c, stmt), want)
        b.execute("""select id,operation,options,cardinality,last_output_rows,last_cr_buffer_gets,last_disk_reads,last_starts
                     from v$sql_plan_statistics_all where (sql_id,child_number) in
                     (select sql_id,child_number from v$sql where sql_text=:s and parsing_schema_name='NXLAB')
                     order by id""", s=stmt)
        print('oracle', k, b.fetchall())
```

## controls

**PostgreSQL の並列度・行幅と MySQL の索引**　`pg_parallel` はワーカーの上限、`pg_width` は本文の有無です。`my_rare` と `my_common` は一時表上で索引の指定を切り替えます。

```python
from drivers.postgresql import PostgreSQL
from drivers.mysql import MySQL
from datasets.articles import table_name, check
from workloads.analytics import queries
from contextlib import closing
import sys, time, json, statistics

t = table_name(sys.argv[1])
cases = queries(t)

def compare(label, variants, want, rounds):
    for (name, (setup, sql)) in variants.items():
        if setup:
            c.execute(setup)
        c.execute(sql)
        check(c.fetchall(), want)
        c.execute(('EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) '
                if label.startswith('pg') else 'EXPLAIN FORMAT=TREE ') + sql)
        print('plan', label, name, json.dumps(c.fetchall()))
    order = list(variants)
    for rep in range(2):
        samples = {k: [] for k in order}
        for i in range(-4, rounds):
            pos = i % len(order)
            for k in order[pos:] + order[:pos]:
                (setup, sql) = variants[k]
                if setup:
                    c.execute(setup)
                begin = time.perf_counter_ns()
                c.execute(sql)
                got = c.fetchall()
                elapsed = time.perf_counter_ns() - begin
                check(got, want)
                if i >= 0:
                    samples[k].append(elapsed)
        print('ms', label, rep, {k: round(statistics.median(v) / 1000000.0, 5) for (k, v) in samples.items()})
        print('samples', label, rep, json.dumps(samples))

with closing(PostgreSQL.connect(None)) as pg, pg.cursor() as c:
    c.execute("SET LOCAL temp_buffers='128MB'")
    (sql, want) = cases['group']
    compare('pg_parallel', {str(k): (f'SET LOCAL max_parallel_workers_per_gather={k}', sql) for k in (0, 2)}, want, 16)
    c.execute('SET LOCAL max_parallel_workers_per_gather=0')
    for (name, cols) in [('wide', 'id,published,score,revision,body'), ('narrow', 'id,published,score,revision')]:
        c.execute(f'CREATE TEMP TABLE {name} ON COMMIT DROP AS SELECT {cols} FROM {t} ORDER BY id')
        c.execute(f'ANALYZE {name}')
        c.execute(f"SELECT pg_relation_size('{name}')")
        print('size', name, c.fetchall())
    compare('pg_width', {k: (None, sql.replace(t, k)) for k in ('wide', 'narrow')}, want, 16)
    pg.rollback()

with closing(MySQL.connect(None)) as my, my.cursor() as c:
    c.execute('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED')
    c.execute('''CREATE TEMPORARY TABLE nx_cover (
        id INTEGER PRIMARY KEY,published INTEGER NOT NULL,score INTEGER NOT NULL,
        revision INTEGER NOT NULL,body VARCHAR(512) NOT NULL,
        KEY pub (published), KEY covering (published, score)) ENGINE=InnoDB''')
    c.execute(f'INSERT INTO nx_cover SELECT id,published,score,revision,body FROM {t} ORDER BY id')
    my.commit()
    for label in ('rare', 'common'):
        (sql, want) = cases[label]
        compare('my_' + label, {k: (None, sql.replace(t, 'nx_cover ' + hint))
                for (k, hint) in [('default', ''), ('pub', 'FORCE INDEX(pub)'),
                ('cover', 'FORCE INDEX(covering)'), ('scan', 'IGNORE INDEX(pub,covering)')]}, want, 16)
```

## write

**MySQL の更新**　`plain` は公開状態だけの索引、`cover` は点数も含む索引です。各 UPDATE を取り消し、変更後と取消後を検算します。

```python
from drivers.mysql import MySQL
from datasets.articles import check, table_name
from contextlib import closing
import sys, time, json, statistics

t = table_name(sys.argv[1])

with closing(MySQL.connect(None)) as my, my.cursor() as c:
    c.execute('SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED')
    for (name, index) in [('plain', 'published'), ('cover', 'published,score')]:
        c.execute(f'''CREATE TEMPORARY TABLE nx_{name} (
          id INTEGER PRIMARY KEY,published INTEGER NOT NULL,score INTEGER NOT NULL,
          revision INTEGER NOT NULL,body VARCHAR(512) NOT NULL,KEY pub ({index})) ENGINE=InnoDB''')
        c.execute(f'INSERT INTO nx_{name} SELECT id,published,score,revision,body FROM {t} ORDER BY id')
        my.commit()
    for col in ('score', 'revision'):
        for rep in range(2):
            times = {'plain': [], 'cover': []}
            for i in range(-4, 16):
                for name in list(times)[::-1 if i % 2 else 1]:
                    begin = time.perf_counter_ns()
                    c.execute(f'UPDATE nx_{name} SET {col}={col}+1 WHERE id BETWEEN 1001 AND 2000')
                    ns = time.perf_counter_ns() - begin
                    check(c.rowcount, 1000)
                    c.execute(f'SELECT SUM(score),SUM(revision) FROM nx_{name} WHERE id BETWEEN 1001 AND 2000')
                    check(c.fetchall(), [(sum((i % 97 for i in range(1001, 2001))) + 1000 * (col == 'score'), 1000 * (col == 'revision'))])
                    my.rollback()
                    c.execute(f'SELECT SUM(score),SUM(revision) FROM nx_{name} WHERE id BETWEEN 1001 AND 2000')
                    check(c.fetchall(), [(sum((i % 97 for i in range(1001, 2001))), 0)])
                    my.rollback()
                    if i >= 0:
                        times[name].append(ns)
            print('ms', col, rep, {k: round(statistics.median(v) / 1000000.0, 5) for (k, v) in times.items()})
            print('samples', col, rep, json.dumps(times))
```

## chsort

**ClickHouse の並び順**　`byid` は ID 順、`bypub` は公開状態、ID 順です。行数とバイト数の組は各ブロックの全測定で現れた値の集合です。

```python
from workloads.analytics import queries
from datasets.articles import table_name, check
import clickhouse_connect, os, sys, statistics, json
from contextlib import closing

t = table_name(sys.argv[1])

with closing(clickhouse_connect.get_client(host='clickhouse', username='lab', password=os.environ['LAB_CH'], database='lab',
        settings={'max_threads': 2, 'use_query_cache': 0, 'wait_end_of_query': 1})) as ch:
    for (name, order) in [('byid', 'id'), ('bypub', '(published,id)')]:
        ch.command(f'CREATE TEMPORARY TABLE {name} (id Int32,published Int32,score Int32,revision Int32,body String) ENGINE=MergeTree ORDER BY {order}')
        ch.command(f'INSERT INTO {name} SELECT id,published,score,revision,body FROM {t}')
    for (k, (sql, want)) in queries(t).items():
        for name in ['byid', 'bypub']:
            print(k, name, [x[0].strip() for x in ch.query('EXPLAIN indexes=1 ' + sql.replace(t, name)).result_rows
                    if 'Granules' in x[0] or 'Parts:' in x[0]])
        for rep in range(2):
            times = {'byid': [], 'bypub': []}
            count = {key: set() for key in times}
            for i in range(-4, 16):
                for name in list(times)[::-1 if i % 2 else 1]:
                    q = ch.query(sql.replace(t, name))
                    check(q.result_rows, want)
                    if i >= 0:
                        times[name].append(int(q.summary['elapsed_ns']))
                        count[name].add((q.summary['read_rows'], q.summary['read_bytes']))
            print('ch', k, rep, count, {key: round(statistics.median(v) / 1000000.0, 5) for (key, v) in times.items()})
            print('samples', k, rep, json.dumps(times))
```

## hist

**Oracle の頻度統計**　試験用 NXLAB で専用の表を 1 枚作り、統計を変えて実行計画を調べます。作成に成功した複製だけを最後に削除します。統計参照には測定環境の管理用接続を使います。

```python
from contextlib import closing
import secrets
import sys
from drivers.oracle import Oracle
from datasets.articles import check, table_name
from workloads.analytics import queries

source = table_name(sys.argv[1])

t = 'NXH_' + secrets.token_hex(6).upper()

with closing(Oracle.connect(None)) as con, con.cursor() as c, closing(Oracle.connect(None, admin=True)) as admin, admin.cursor() as b:
    c.execute(f'CREATE TABLE {t} AS SELECT * FROM {source} ORDER BY id')
    try:
        c.execute(f'ALTER TABLE {t} ADD PRIMARY KEY (id)')
        c.execute(f'CREATE INDEX i_{t} ON {t}(published)')
        for size in [1, 2, 1, 2]:
            setting = 'FOR ALL COLUMNS SIZE 1'
            if size == 2:
                setting += ' FOR COLUMNS SIZE 2 published'
            c.execute(f"""BEGIN DBMS_STATS.GATHER_TABLE_STATS(
                USER, '{t}', estimate_percent=>100, cascade=>TRUE,
                method_opt=>'{setting}', no_invalidate=>FALSE); END;""")
            c.execute("""SELECT num_distinct, histogram, num_buckets, density, sample_size
                         FROM user_tab_col_statistics
                         WHERE table_name=:t AND column_name='PUBLISHED'""", t=t)
            print(size, c.fetchall())
            for k in ('rare', 'common'):
                (sql, want) = queries(t)[k]
                stmt = sql.replace('SELECT ', 'SELECT /*+ gather_plan_statistics */ /*NXH' + secrets.token_hex(5) + '*/ ')
                c.execute(stmt)
                check(c.fetchall(), want)
                b.execute("""SELECT id, operation, options, cardinality, last_output_rows,
                                    last_cr_buffer_gets, last_starts
                             FROM v$sql_plan_statistics_all WHERE (sql_id, child_number) IN
                             (SELECT sql_id, child_number FROM v$sql WHERE sql_text=:s
                              AND parsing_schema_name='NXLAB') ORDER BY id""", s=stmt)
                rows = b.fetchall()
                check(rows[0][4], 1)
                print(size, k, rows)
    finally:
        c.execute(f'DROP TABLE {t} PURGE')
        print('scratch table removed', t)
```

## duck

**DuckDB の集計・本文・並列度・配置**　`2t12` は 2 スレッドで完全ハッシュのしきい値が 12 の設定です。`layout` の `d` は ID 順に生成した表、`s` は公開状態、ID 順に作り直した表です。

```python
import sys, json, duckdb, statistics, time
from datasets.articles import table_name, grouped
from workloads.analytics import queries

t = table_name(sys.argv[1])
db = duckdb.connect('/data/articles.duckdb', read_only=True, config={'threads': 2, 'memory_limit': '2GB'})

def rows(sql):
    return db.execute(sql).fetchall()

def check(x, y):
    if x != y:
        raise ValueError((str(x)[:100], str(y)[:100]))

def profile(sql):
    p = json.loads(rows('EXPLAIN (ANALYZE, FORMAT JSON) ' + sql)[0][1])

    def walk(op):
        yield op
        for child in op.get('children', []):
            yield from walk(child)
    ops = list(walk(p['operator'][0]))
    return ([(node['name'], node.get('intermediate_rows'), node['extra_info'])
            for node in ops if any((x in node['name'] for x in ['SCAN', 'GROUP', 'AGGREGATE']))],
            p['query']['total_rows_scanned'], p['query']['total_row_groups_scanned'])

print(rows('select * from pragma_version()'))

print(rows(f"select row_group_id,column_name,segment_type,compression,sum(count) from pragma_storage_info('{t}') group by all"))

print(rows("select name,value from duckdb_settings() where name in ('perfect_ht_threshold','threads')"))

for (key, (sql, want)) in queries(t).items():
    check(rows(sql), want)
    print(key, profile(sql))

def compare(label, cases):
    res = {}
    for (name, (setup, sql, want)) in cases.items():
        for s in setup:
            rows(s)
        check(rows(sql), want)
        print(label, name, profile(sql))
    for trial in range(2):
        data = {k: [] for k in cases}
        order = list(cases)
        for i in range(-4, 24):
            step = i % len(order)
            for key in order[step:] + order[:step]:
                (setup, sql, want) = cases[key]
                for s in setup:
                    rows(s)
                a = time.perf_counter_ns()
                ans = rows(sql)
                ns = time.perf_counter_ns() - a
                check(ans, want)
                if i >= 0:
                    data[key].append(ns)
        print('ms', label, trial, {k: round(statistics.median(v) / 1000000.0, 5) for (k, v) in data.items()})
        res[trial] = data
    print('samples', label, json.dumps(res))
(base, want) = queries(t)['group']
compare('hash', {f'{n}t{h}': ([f'SET threads={n}', f'SET perfect_ht_threshold={h}'], base, want)
        for n in [1, 2] for h in [12, 0]})
rows('SET threads=2')
rows('SET perfect_ht_threshold=12')
compare('projection', {'three': ([], base, want),
        'body': ([], base.replace('SUM(id)', 'SUM(id), SUM(ascii(right(body, 1)))'), [r + (98 * r[1],) for r in want])})

for n in (100000, 1000000):
    rows(f'CREATE TEMP TABLE d{n} AS SELECT i::INTEGER AS id,(i%97)::INTEGER AS score,(i%1000=0)::INTEGER AS published FROM range(1,{n + 1}) x(i)')
    rows(f'CREATE TEMP TABLE s{n} AS SELECT * FROM d{n} ORDER BY published,id')
    sql = base.replace(t, f'd{n}')
    expected = [(i, len(ids), sum((j % 1000 == 0 for j in ids)), sum(ids))
            for i in range(97) for ids in [range(i or 97, n + 1, 97)]]
    compare('scale' + str(n), {f'{k}t{ht}': ([f'SET threads={k}', f'SET perfect_ht_threshold={ht}'], sql, expected)
            for k in (1, 2) for ht in (12, 0)})
    rows('SET threads=2')
    rows('SET perfect_ht_threshold=12')
    compare('layout' + str(n), {key: ([], f'SELECT COUNT(*), SUM(score) FROM {key}{n} WHERE published=1',
            [(n // 1000, sum((j % 97 for j in range(1000, n + 1, 1000))))]) for key in ('d', 's')})
```

## art

**DuckDB の索引**　`a` と `b` は同じ ID 順の表です。`b` にだけ公開状態の ART 索引を追加します。

```python
import duckdb, json, sys, statistics, time
from datasets.articles import check, table_name
from workloads.analytics import queries

t = table_name(sys.argv[1])
db = duckdb.connect('/data/articles.duckdb', read_only=True, config={'threads': 2, 'memory_limit': '2GB'})

def read(sql):
    return db.execute(sql).fetchall()

for k in ['a', 'b']:
    read(f'CREATE TEMP TABLE test_{k} AS SELECT id,published,score FROM {t} ORDER BY id')
read('CREATE INDEX test_art ON test_b(published)')
print(read("select name,value from duckdb_settings() where name like 'index_scan%'"))

def show(node):
    if 'SCAN' in node['name']:
        print(node['name'], node['extra_info'], node['intermediate_rows'])
    for x in node.get('children', []):
        show(x)

for label in ('rare', 'common'):
    (sql, want) = queries(t)[label]
    for k in ['a', 'b']:
        plan = json.loads(read('EXPLAIN (ANALYZE, FORMAT JSON) ' + sql.replace(t, 'test_' + k))[0][1])
        print(label, k)
        show(plan['operator'][0])
    for rep in range(2):
        samples = {'a': [], 'b': []}
        for i in range(-4, 24):
            for k in 'ab' if i % 2 == 0 else 'ba':
                stmt = sql.replace(t, 'test_' + k)
                begin = time.perf_counter_ns()
                got = read(stmt)
                ns = time.perf_counter_ns() - begin
                check(got, want)
                if i >= 0:
                    samples[k].append(ns)
        print('ms', label, rep, {k: round(statistics.median(v) / 1000000.0, 5) for (k, v) in samples.items()})
        print('samples', label, rep, json.dumps(samples))
```

## spacing

**DuckDB の点数の間隔**　`32x_12` は点数を 32 倍して格納し、完全ハッシュのしきい値を 12 にした条件です。計画に表示される集計演算子と出力 97 組も確認します。

```python
from contextlib import closing
import json
import statistics
import sys
import time
import duckdb
from datasets.articles import check, table_name
from workloads.analytics import queries

t = table_name(sys.argv[1])
(base, expected) = queries(t)['group']

with closing(duckdb.connect('/data/articles.duckdb', read_only=True, config={'threads': 1, 'memory_limit': '2GB'})) as db:
    tests = {}
    for factor in (1, 32, 64, 1024):
        name = f'g{factor}'
        db.execute(f'''CREATE TEMP TABLE {name} AS SELECT id, published,
                    (score * {factor})::INTEGER AS score FROM {t} ORDER BY id''')
        query = base.replace(t, name)
        wanted = [(s * factor, *rest) for (s, *rest) in expected]
        for limit in (12, 0):
            setting = f'SET perfect_ht_threshold={limit}'
            db.execute(setting)
            plan = json.loads(db.execute('EXPLAIN (ANALYZE, FORMAT JSON) ' + query).fetchone()[1])

            def groups(node):
                if 'GROUP_BY' in node['name']:
                    yield (node['name'], node['intermediate_rows'])
                for child in node.get('children', []):
                    yield from groups(child)
            observed = list(groups(plan['operator'][0]))
            check(len(observed), 1)
            check(observed[0][1], 97)
            print(factor, limit, observed)
            tests[f'{factor}x_{limit}'] = (setting, query, wanted)
    for rep in range(2):
        samples = {key: [] for key in tests}
        keys = list(tests)
        for i in range(-4, 24):
            offset = i % len(keys)
            for key in keys[offset:] + keys[:offset]:
                (setting, query, wanted) = tests[key]
                db.execute(setting)
                start = time.perf_counter_ns()
                got = db.execute(query).fetchall()
                ns = time.perf_counter_ns() - start
                check(got, wanted)
                if i >= 0:
                    samples[key].append(ns)
        print('ms spacing', rep, {k: round(statistics.median(v) / 1000000.0, 5) for (k, v) in samples.items()})
        print('samples spacing', rep, json.dumps(samples))
```
