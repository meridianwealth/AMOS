"""B6 record contract -- prototype. Every contract below was DECLARED BY HAND in this file."""
import sys, json, io, os, re, csv, glob, datetime as dt
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')
CACHE = os.path.join(R, 'data', 'cache')
NOW_UTC = dt.datetime.now(dt.timezone.utc)
TODAY = NOW_UTC.date().isoformat()
print('run at (UTC):', NOW_UTC.isoformat(timespec='seconds'))


def jl(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def last_line(path):
    with open(path, 'rb') as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - 400))
        tail = f.read().decode('utf-8', 'replace').strip().split('\n')
    return tail[-1]


def nrows(path):
    with open(path, 'rb') as f:
        return sum(1 for _ in f) - 1


# ------------------------------------------------------------ S1 cache sidecars (CL-62, CL-72)
print('=' * 20, 'S1 cache sidecars: data/cache/*_daily.provenance.json  (CL-62, CL-72)')
REQ = ['symbol', 'vendor', 'fetched_on', 'bars', 'first', 'last']
side = sorted(glob.glob(os.path.join(CACHE, '*_daily.provenance.json')))
c = Counter()
by_suffix = defaultdict(Counter)
lag = Counter()
ex = {}
for p in side:
    try:
        s = json.load(open(p, encoding='utf-8'))
    except Exception:
        c['unparseable sidecar'] += 1
        continue
    c['sidecars'] += 1
    if any(k not in s for k in REQ):
        c['C0 required field missing'] += 1
        continue
    sym = s['symbol']
    suf = sym.rsplit('.', 1)[-1] if '.' in sym else '(none)'
    csvp = p.replace('.provenance.json', '.csv')
    mt = dt.datetime.fromtimestamp(os.path.getmtime(csvp), dt.timezone.utc)
    ll = last_line(csvp).split(',')[0]
    if ll != s['last']:
        c['C1 sidecar.last != csv last row date'] += 1
        ex.setdefault('C1', (sym, s['last'], ll))
    if s['fetched_on'][:10] != mt.date().isoformat():
        c['C2 fetched_on != file mtime date (UTC)'] += 1
        ex.setdefault('C2', (sym, s['fetched_on'], mt.isoformat(timespec='minutes')))
    if len(s['fetched_on']) <= 10:
        c['C3 observed time has no time-of-day'] += 1
    if s['last'][:10] >= s['fetched_on'][:10]:
        c['C4 last bar date == fetched_on (bar not provably closed)'] += 1
        by_suffix[suf]['C4'] += 1
        ex.setdefault('C4', (sym, s))
    if ll[:10] == mt.date().isoformat():
        c['C4b csv last bar date == day the file was written (UTC)'] += 1
        by_suffix[suf]['C4b'] += 1
        # DECLARED venue closes (hand declaration, UTC): .CC 24:00, .FOREX 21:00, .US 20:00 (DST)
        close_h = {'CC': 24, 'FOREX': 21, 'US': 20}.get(suf)
        if close_h is None:
            c['C4d last==write day, suffix has NO declared close (undecidable)'] += 1
            by_suffix[suf]['C4d-undecl'] += 1
        elif mt.hour < close_h:
            c['C4d bar OPEN at write time under the declared close'] += 1
            by_suffix[suf]['C4d-open'] += 1
            ex.setdefault('C4d-' + suf, (sym, 'last', ll[:10], 'written', mt.isoformat(timespec='minutes')))
        else:
            c['C4d bar closed at write time under the declared close'] += 1
            by_suffix[suf]['C4d-closed'] += 1
    if ll[:10] == TODAY:
        c['C4c csv last bar date == today (bar open NOW for a 24h market)'] += 1
        by_suffix[suf]['C4c'] += 1
    by_suffix[suf]['n'] += 1
    d = (dt.date.fromisoformat(s['fetched_on'][:10]) - dt.date.fromisoformat(s['last'][:10])).days
    lag['0' if d <= 0 else '1' if d == 1 else '2-4' if d <= 4 else '5-30' if d <= 30 else '>30'] += 1
    age = (NOW_UTC.date() - dt.date.fromisoformat(ll[:10])).days
    fa = (NOW_UTC.date() - dt.date.fromisoformat(s['fetched_on'][:10])).days
    if fa <= 1 and age > 4:
        c['C5 fresh by fetched_on (<=1d) but data last bar >4d old'] += 1
        ex.setdefault('C5', (sym, s['fetched_on'], ll))
    if 'observed_at' not in s and 'event_time' not in s:
        c['C6 no field distinguishing origin time from observed time by NAME'] += 1
n = c['sidecars']
for k, v in c.items():
    print(f'   {k:<70} {v:>5}  ({v / n:.3f})')
print('   by symbol suffix (n, C4 last==fetched_on, C4b last==write day, C4c last==today):')
for suf, v in sorted(by_suffix.items(), key=lambda x: -x[1]['n']):
    if v['C4'] or v['C4b'] or v['C4c'] or v['n'] > 30:
        print(f"      .{suf:<8} n={v['n']:<4} C4={v['C4']:<4} C4b={v['C4b']:<4} C4c={v['C4c']:<4} "
              f"open-at-write={v['C4d-open']:<4} closed-at-write={v['C4d-closed']:<4} undeclared={v['C4d-undecl']}")
print('   fetched_on - last (days):', dict(lag))
for k, v in ex.items():
    print('   sample', k, v)
csvs = glob.glob(os.path.join(CACHE, '*.csv'))
nos = [p for p in csvs if not os.path.exists(p[:-4] + '.provenance.json')]
print(f'   cache csv files: {len(csvs)}; without a sidecar: {len(nos)} {[os.path.basename(x) for x in nos[:5]]}')

# intraday: last bar open + interval vs write time
print('-- intraday sidecars: is the last cached bar still open at write time?')
for iv, mins in (('1h', 60), ('15m', 15)):
    cc = Counter()
    for p in glob.glob(os.path.join(CACHE, f'*_{iv}.provenance.json')):
        s = json.load(open(p, encoding='utf-8'))
        csvp = p.replace('.provenance.json', '.csv')
        mt = dt.datetime.fromtimestamp(os.path.getmtime(csvp), dt.timezone.utc)
        cc['n'] += 1
        try:
            lb = dt.datetime.strptime(s['last'][:16], '%Y-%m-%d %H:%M').replace(tzinfo=dt.timezone.utc)
        except Exception:
            cc['last not parseable as a UTC minute stamp'] += 1
            continue
        if lb + dt.timedelta(minutes=mins) > mt:
            cc['last bar open+interval > file write time (bar still open when cached)'] += 1
            sfx = s['symbol'].rsplit('.', 1)[-1]
            cc['  open, suffix .' + sfx] += 1
            if cc['  open, suffix .' + sfx] <= 1:
                print(f"      sample {iv} {s['symbol']}: last bar stamp {s['last']} UTC, vendor {s.get('vendor')}, file written {mt.isoformat(timespec='minutes')}")
        if lb > mt:
            cc['last bar stamp AFTER the write time'] += 1
        if len(s.get('fetched_on', '')) <= 10:
            cc['observed time is a date only'] += 1
    print(f'   {iv}:', dict(cc))

# ------------------------------------------------------------ S2 bg_progress (CL-69)
print('=' * 20, 'S2 bg_progress.jsonl (CL-69)')
TIMEY = re.compile(r'(^|_)(ts|t|time|date|at|on|when|stamp)($|_)', re.I)
c = Counter()
n = 0
for r in jl(os.path.join(SNAP, 'bg_progress.jsonl')):
    n += 1
    keys = set(r)
    if not any(TIMEY.search(k) for k in keys):
        c['E1 no event-time field'] += 1
    if not any(k in keys for k in ('observed_at', 'recorded_at', 'written_at')):
        c['E2 no observed-time field'] += 1
    if not any(k in keys for k in ('strategy_id', 'trial_id', 'batch_id', 'run_id', 'seq')):
        c['E3 no join key (strategy_id / trial_id / batch_id / run_id / seq)'] += 1
    if re.search(r'\d{4}-\d{2}-\d{2}', r['cell']):
        c['(info) a date is embedded in the cell id string'] += 1
    if re.search(r'S-BG-\d+', json.dumps(r)):
        c['(info) a strategy id appears anywhere in the row'] += 1
print('   rows', n)
for k, v in c.items():
    print(f'   {k:<70} {v:>6}  ({v / n:.3f})')

# ------------------------------------------------------------ S3 bg_run.log (CL-69)
print('=' * 20, 'S3 bg_run.log (CL-69)')
c = Counter()
n = 0
TS = re.compile(r'\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}')
with open(os.path.join(SNAP, 'bg_run.log'), encoding='utf-8', errors='replace') as f:
    for line in f:
        if not line.strip():
            continue
        n += 1
        if TS.match(line.strip()[:20]):
            c['line starts with a timestamp'] += 1
        elif TS.search(line):
            c['a timestamp appears somewhere in the line'] += 1
        elif re.search(r'\d{4}-\d{2}-\d{2}', line):
            c['a bare date appears somewhere in the line'] += 1
        else:
            c['E1 no time on the line at all'] += 1
        if re.search(r'S-BG-\d+', line):
            c['(info) carries a strategy id'] += 1
print('   non-blank lines', n)
for k, v in c.items():
    print(f'   {k:<70} {v:>6}  ({v / n:.3f})')

# ------------------------------------------------------------ S4 judged rows (CL-49)
print('=' * 20, 'S4 judged rows bg_passes+bg_failures (CL-49)')
WANT = {'sharpe': r'sharpe', 'n': r'^(n|n_obs|observations|n_bars)$', 'skew': r'skew', 'kurtosis': r'kurt',
        'max_dd': r'max_?dd|max_drawdown', 'time_under_water': r'under_water|tuw', 'hit_ratio': r'hit_ratio|win_rate|^win$',
        'avg_win': r'avg_win', 'avg_loss': r'avg_loss', 'holding_period': r'holding|hold_bars|median_hold'}


def flat(d, pre='', out=None):
    out = {} if out is None else out
    for k, v in d.items():
        p = f'{pre}.{k}' if pre else k
        if isinstance(v, dict) and v:
            flat(v, p, out)
        else:
            out[p] = v
    return out


have = Counter()
n = 0
runon = Counter()
ssv = 0
for nm in ('bg_passes.jsonl', 'bg_failures.jsonl'):
    for r in jl(os.path.join(SNAP, nm)):
        n += 1
        f = flat(r)
        for w, pat in WANT.items():
            if any(re.search(pat, k.rsplit('.', 1)[-1], re.I) for k in f):
                have[w] += 1
        if f.get('g1_door_values.sample_sufficiency.value') is not None:
            ssv += 1
        ro = str(r.get('run_on'))
        runon['date' if re.fullmatch(r'\d{4}-\d{2}-\d{2}', ro) else 'date hh:mm' if re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', ro) else 'other'] += 1
print('   rows', n)
for w in WANT:
    print(f'   required field {w:<18} present on {have[w]:>5} rows ({have[w] / n:.3f})')
print(f'   (n is recoverable as g1_door_values.sample_sufficiency.value on {ssv} rows ({ssv / n:.3f}) -- under another name)')
print('   run_on format mix (the only time field):', dict(runon))

# ------------------------------------------------------------ S5 aux series (CL-10)
print('=' * 20, 'S5 aux series under artifacts/ (CL-10)')
for nm in ('onchain_series_raw.csv', 'breadth_series_raw.csv', 'etf_volume_raw.csv', 'leader_prices_raw.csv'):
    p = os.path.join(R, 'artifacts', nm)
    ll = last_line(p).split(',')[0]
    age = (NOW_UTC.date() - dt.date.fromisoformat(ll[:10])).days
    mt = dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc).date()
    sidecar = any(os.path.exists(p[:-4] + e) for e in ('.provenance.json', '.csv.provenance.json', '.meta.json'))
    writers = []
    for root in ('scripts', 'tools', 'adaptive_apex'):
        for dp, dn, fn in os.walk(os.path.join(R, root)):
            for f in fn:
                if f.endswith('.py'):
                    try:
                        t = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
                    except Exception:
                        continue
                    if nm in t or nm[:-4] in t:
                        mode = 'WRITES?' if re.search(r'to_csv|open\([^)]*["\']w|write_text', t) else 'reads'
                        writers.append(f'{root}/{f}:{mode}')
    print(f'   {nm:<26} last data date {ll[:10]} age {age}d; file mtime {mt}; provenance sidecar: {sidecar}; files naming it: {writers[:8]}')

# ------------------------------------------------------------ time-field spelling census + undeclared stores
print('=' * 20, 'time-field spellings and store census')
spell = defaultdict(set)
for nm in ('bg_passes.jsonl', 'bg_failures.jsonl', 'kc4_pool.jsonl', 'bg_progress.jsonl', 'bg_proposals.jsonl', 'bg_hunt_allocation.jsonl'):
    i = 0
    for r in jl(os.path.join(SNAP, nm)):
        i += 1
        if i > 20000:
            break
        for k in flat(r):
            leaf = k.rsplit('.', 1)[-1]
            if TIMEY.search(leaf) and leaf not in ('n',):
                spell[leaf].add(nm)
for nm in ('targeting_table.json', 'bg_data_gate.json'):
    d = json.load(open(os.path.join(SNAP, nm), encoding='utf-8'))
    for k in d:
        if TIMEY.search(k):
            spell[k].add(nm)
for rel in ('data/tester/registry.jsonl', 'data/tester/t1_state.jsonl', 'data/runs/runs.jsonl', 'data/receipts/chain.jsonl'):
    p = os.path.join(R, rel)
    if os.path.exists(p):
        i = 0
        for r in jl(p):
            i += 1
            if i > 2000:
                break
            for k in r:
                if TIMEY.search(k):
                    spell[k].add(os.path.basename(rel))
print('   time-like field names (first 20,000 rows of each jsonl sampled for NAMES only):')
for k, v in sorted(spell.items()):
    print(f'      {k:<16} {sorted(v)}')
pc = Counter()
for dp, dn, fn in os.walk(os.path.join(R, 'data')):
    if os.sep + 'cache' in dp or os.sep + 'backtests' in dp:
        continue
    for f in fn:
        if f.endswith(('.json', '.jsonl', '.log', '.csv')):
            pc[os.path.relpath(dp, os.path.join(R, 'data')).split(os.sep)[0]] += 1
print('   persisted stores under data/ (excluding cache and backtests), by top directory:', dict(pc), 'total', sum(pc.values()))
print('   pool `date` format mix:')
fm = Counter()
for r in jl(os.path.join(SNAP, 'kc4_pool.jsonl')):
    d = str(r.get('date'))
    fm['date' if re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) else 'date hh:mm' if re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}', d) else 'other:' + re.sub(r'\d', 'N', d)[:24]] += 1
print('     ', dict(fm))
