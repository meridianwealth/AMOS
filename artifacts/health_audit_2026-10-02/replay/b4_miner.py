"""B4 invariant miner -- BLIND prototype. Read-only over a snapshot of the stores.

SEVERITY, DEFINED BEFORE THE RUN (a priori, on generic grounds; disclosed: the
fault-log rows had been read, the miner output had not):
  score = weight * log10(rows_behind_flag)
  weight 4.0  EQUAL(value, threshold) inside one gate record (same parent node)
  weight 3.0  VERDICT-CONSTANT: a verdict-vocabulary field with ONE distinct value
  weight 2.5  VERDICT-NEVER-REJECTS: verdict field, >1 value, zero FAILED/False
              (my extension; reported separately from the design's four kinds)
  weight 2.0  CONSTANT, value numeric or null
  weight 1.5  EQUAL between any other two sibling fields
  weight 1.0  CONSTANT, value string/bool/list
  weight 1.0*share  DOMINANT (one value >= 90% of present rows, not constant)
  ties: more rows first.
Floor: a field needs >= 10 present rows to be flagged at all (the >=20 tally is
reported too).
Table-shape heuristic (itself a declaration, stated): a dict with >=5 keys whose
values are all dicts -> rows; whose values are all scalars -> one column
'<map-value>'.
"""
import sys, json, io, os, math, hashlib, itertools
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')
VERDICT_VOCAB = {'PASSED', 'FAILED', 'CANNOT_EVALUATE', 'PASS', 'FAIL', True, False}
REJECT = {'FAILED', 'FAIL', False}
FLOOR = 10


def flat(d, pre='', out=None):
    if out is None:
        out = {}
    for k, v in d.items():
        p = f'{pre}.{k}' if pre else str(k)
        if isinstance(v, dict) and v:
            flat(v, p, out)
        else:
            out[p] = v
    return out


def keyof(v):
    if isinstance(v, (list, dict)):
        v = json.dumps(v, sort_keys=True, ensure_ascii=False)
        return ('J', v if len(v) <= 120 else hashlib.md5(v.encode()).hexdigest()), v[:120]
    if isinstance(v, str):
        return ('S', v if len(v) <= 120 else hashlib.md5(v.encode()).hexdigest()), v[:120]
    if isinstance(v, bool):
        return ('B', v), v
    if v is None:
        return ('N', None), None
    return ('F', v), v


class Store:
    def __init__(self, name):
        self.name = name
        self.rows = 0
        self.cnt = defaultdict(Counter)
        self.ex = defaultdict(dict)
        self.pair_eq = Counter()
        self.pair_n = Counter()

    def add(self, row):
        self.rows += 1
        f = flat(row) if isinstance(row, dict) else {'<value>': row}
        scal = []
        for p, v in f.items():
            k, ex = keyof(v)
            self.cnt[p][k] += 1
            if k not in self.ex[p] and len(self.ex[p]) < 6:
                self.ex[p][k] = ex
            if v is not None and not isinstance(v, (list, dict, bool)):
                scal.append((p, v))
        if len(scal) <= 150:
            for (p1, v1), (p2, v2) in itertools.combinations(scal, 2):
                num1 = isinstance(v1, (int, float))
                num2 = isinstance(v2, (int, float))
                if (num1 and num2) or (type(v1) is type(v2)):
                    key = (p1, p2) if p1 < p2 else (p2, p1)
                    self.pair_n[key] += 1
                    if v1 == v2:
                        self.pair_eq[key] += 1

    def flags(self):
        res = []
        for p, c in self.cnt.items():
            n = sum(c.values())
            if n < FLOOR:
                continue
            (topk, topn) = c.most_common(1)[0]
            vals = set(k[1] for k in c)
            is_verdict = all((k[0] in ('S', 'B')) and (k[1] in VERDICT_VOCAB) for k in c)
            exemplar = self.ex[p].get(topk)
            base = dict(store=self.name, field=p, rows=n, store_rows=self.rows,
                        distinct=len(c), top=repr(exemplar)[:110], top_n=topn,
                        share=round(topn / n, 4))
            if len(c) == 1:
                if is_verdict:
                    res.append(dict(base, kind='VERDICT-CONSTANT', w=3.0))
                elif topk[0] in ('F', 'N'):
                    res.append(dict(base, kind='CONSTANT', w=2.0))
                else:
                    res.append(dict(base, kind='CONSTANT', w=1.0))
            else:
                if is_verdict and not (vals & REJECT):
                    res.append(dict(base, kind='VERDICT-NEVER-REJECTS', w=2.5,
                                    dist={str(k[1]): v for k, v in c.items()}))
                elif topn / n >= 0.90:
                    res.append(dict(base, kind='DOMINANT', w=1.0 * topn / n,
                                    dist={str(self.ex[p].get(k, k[1]))[:40]: v
                                          for k, v in c.most_common(4)}))
        for key, n in self.pair_n.items():
            if n < FLOOR:
                continue
            e = self.pair_eq[key]
            if e / n >= 0.90:
                p1, p2 = key
                par1, leaf1 = p1.rsplit('.', 1) if '.' in p1 else ('', p1)
                par2, leaf2 = p2.rsplit('.', 1) if '.' in p2 else ('', p2)
                gate = par1 == par2 and {leaf1, leaf2} == {'value', 'threshold'}
                res.append(dict(store=self.name, field=f'{p1} == {p2}', rows=n,
                                store_rows=self.rows, distinct=None, top=None,
                                top_n=e, share=round(e / n, 4),
                                kind='EQUAL(value,threshold)' if gate else 'EQUAL(pair)',
                                w=4.0 if gate else 1.5))
        for r in res:
            r['score'] = round(r['w'] * math.log10(r['rows']), 3)
        return res


def jsonl(name, path):
    s = Store(name)
    bad = 0
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except Exception:
                bad += 1
                continue
            s.add(row)
    return s, bad


def table_of(name, obj, stores):
    if isinstance(obj, list) and len(obj) >= 5 and all(isinstance(x, dict) for x in obj):
        s = stores.setdefault(name, Store(name))
        for x in obj:
            s.add(x)
    elif isinstance(obj, dict):
        vals = list(obj.values())
        if len(vals) >= 5 and all(isinstance(x, dict) for x in vals):
            s = stores.setdefault(name, Store(name))
            for x in vals:
                s.add(x)
        elif len(vals) >= 5 and all(not isinstance(x, (dict, list)) for x in vals):
            s = stores.setdefault(name, Store(name))
            for x in vals:
                s.add({'<map-value>': x})
        else:
            for k, v in obj.items():
                if isinstance(v, (dict, list)):
                    table_of(f'{name}:{k}', v, stores)


ALL = {}
for nm in ['bg_passes.jsonl', 'bg_failures.jsonl', 'kc4_pool.jsonl', 'bg_progress.jsonl']:
    s, bad = jsonl(nm, os.path.join(SNAP, nm))
    ALL[nm] = s
    print(f'{nm}: rows={s.rows} unparseable={bad} fields={len(s.cnt)}', flush=True)
u = Store('JUDGED(passes+failures)')
for nm in ['bg_passes.jsonl', 'bg_failures.jsonl']:
    with open(os.path.join(SNAP, nm), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                u.add(json.loads(line))
ALL[u.name] = u
for nm in ['bg_regime_dials.json', 'bg_data_gate.json', 'targeting_table.json']:
    d = json.load(open(os.path.join(SNAP, nm), encoding='utf-8'))
    st = {}
    table_of(nm, d, st)
    for k, s in st.items():
        print(f'{k}: rows={s.rows} fields={len(s.cnt)}', flush=True)
    ALL.update(st)

flags = []
summary = {}
for name, s in ALL.items():
    fl = s.flags()
    flags += fl
    nf = sum(1 for p, c in s.cnt.items() if sum(c.values()) >= FLOOR)
    summary[name] = dict(rows=s.rows, fields_total=len(s.cnt), fields_at_floor=nf,
                         pairs_tested=sum(1 for k, n in s.pair_n.items() if n >= FLOOR),
                         by_kind=dict(Counter(f['kind'] for f in fl)))
flags.sort(key=lambda r: (-r['score'], -r['rows']))
for i, r in enumerate(flags):
    r['rank'] = i + 1
json.dump(dict(summary=summary, flags=flags),
          open(os.path.join(HERE, 'b4_flags.json'), 'w', encoding='utf-8'),
          indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1))
print('TOTAL flags', len(flags), dict(Counter(f['kind'] for f in flags)))
print('flags with rows>=20:', sum(1 for f in flags if f['rows'] >= 20))
dump = {}
for name, s in ALL.items():
    dump[name] = {p: dict(n=sum(c.values()), distinct=len(c),
                          top=[(str(s.ex[p].get(k, k[1]))[:100], v)
                               for k, v in c.most_common(6)])
                  for p, c in s.cnt.items()}
json.dump(dump, open(os.path.join(HERE, 'b4_fields.json'), 'w', encoding='utf-8'),
          indent=1, ensure_ascii=False)
