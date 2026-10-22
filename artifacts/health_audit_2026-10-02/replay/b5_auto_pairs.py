"""B5: what does an AUTOMATIC two-owner pass find with no hand-written pair list?

Rule (stated before running): a JOIN KEY is a same-named field present in two stores
whose value sets overlap on >= 50% of the smaller store's distinct values and which is
unique per row in at least one of them. A COMPARABLE FIELD is any other same-named
top-level scalar field. Report agreement per (store A, store B, key, field).
"""
import sys, json, io, os, itertools
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'


def jl(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


stores = {}
stores['kc4_pool(REGISTERED)'] = [r for r in jl(os.path.join(SNAP, 'kc4_pool.jsonl')) if r['event'] == 'REGISTERED']
stores['bg_judged'] = list(jl(os.path.join(SNAP, 'bg_passes.jsonl'))) + list(jl(os.path.join(SNAP, 'bg_failures.jsonl')))
stores['bg_progress'] = list(jl(os.path.join(SNAP, 'bg_progress.jsonl')))
stores['tester/registry'] = list(jl(os.path.join(R, 'data', 'tester', 'registry.jsonl')))
stores['tester/t0_frozen'] = list(jl(os.path.join(R, 'data', 'tester', 't0_frozen.jsonl')))
last = {}
for r in jl(os.path.join(R, 'data', 'tester', 't1_state.jsonl')):
    last[r['strategy_id']] = r
stores['tester/t1_state(last row per id)'] = list(last.values())
tt = json.load(open(os.path.join(SNAP, 'targeting_table.json'), encoding='utf-8'))
stores['targeting_table'] = tt['rows']
dg = json.load(open(os.path.join(SNAP, 'bg_data_gate.json'), encoding='utf-8'))
stores['bg_data_gate'] = [dict(v, _key=k) for k, v in dg['records'].items()]

cols = {}
for name, rows in stores.items():
    c = defaultdict(list)
    for r in rows:
        for k, v in r.items():
            if not isinstance(v, (dict, list)):
                c[k].append(v)
    cols[name] = c
    print(f'{name:<36} rows={len(rows):<7} scalar fields={sorted(c)}')

print()
pairs_tested = 0
found = []
nokey = []
for a, b in itertools.combinations(stores, 2):
    shared = set(cols[a]) & set(cols[b])
    keys = []
    for k in shared:
        va = set(x for x in cols[a][k] if x is not None)
        vb = set(x for x in cols[b][k] if x is not None)
        if not va or not vb:
            continue
        small = min(len(va), len(vb))
        ov = len(va & vb)
        uniq = (len(va) == sum(1 for x in cols[a][k] if x is not None)) or (len(vb) == sum(1 for x in cols[b][k] if x is not None))
        if small >= 5 and ov / small >= 0.5 and uniq:
            keys.append((k, ov, small))
    if not keys:
        nokey.append((a, b, sorted(shared)))
        continue
    for k, ov, small in keys:
        ia = {}
        for r in stores[a]:
            if r.get(k) is not None:
                ia[r[k]] = r
        for f in sorted(shared - {k}):
            n = eq = 0
            ex = None
            for r in stores[b]:
                o = ia.get(r.get(k))
                if o is None or f not in r or f not in o:
                    continue
                if isinstance(r[f], (dict, list)) or isinstance(o[f], (dict, list)):
                    continue
                n += 1
                if r[f] == o[f]:
                    eq += 1
                elif ex is None:
                    ex = (r[k], o[f], r[f])
            if n:
                pairs_tested += 1
                found.append((a, b, k, f, n, eq, ex))
print('PAIRS WITH A DISCOVERED KEY (store A, store B, key, field): joined rows, agreeing, first disagreement')
for a, b, k, f, n, eq, ex in found:
    mark = '  <-- DISAGREE' if eq < n else ''
    print(f'  {a} ~ {b} on {k}: field {f:<22} joined {n:<6} agree {eq:<6} ({eq / n:.3f}){mark} {ex if ex else ""}')
print()
print('STORE PAIRS WITH NO DISCOVERABLE JOIN KEY (and the field names they nonetheless share):')
for a, b, sh in nokey:
    print(f'  {a} ~ {b}: shared names {sh}')
print(f'\nstore pairs examined: {len(list(itertools.combinations(stores, 2)))}; with a key: {len(set((a, b) for a, b, *_ in found))}; without: {len(nokey)}; field comparisons run: {pairs_tested}')
