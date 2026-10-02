"""B5 two-owner agreement -- prototype over a snapshot + read-only tester stores."""
import sys, json, io, os, re, ast, statistics
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')


def jl(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


# ---------------------------------------------------------------- PAIR 1: family label (CL-30)
print('=' * 30, 'PAIR 1  family: kc4_pool vs judged rows vs tester registry (CL-30)')
pool_fam = {}
pool_dupe = 0
pilot_n = Counter()
pilot_kinds = Counter()
for r in jl(os.path.join(SNAP, 'kc4_pool.jsonl')):
    if r['event'] == 'REGISTERED' and r.get('strategy_id') and r['trial_id'] == r['strategy_id']:
        if r['trial_id'] in pool_fam:
            pool_dupe += 1
        pool_fam[r['trial_id']] = r.get('family')
    rs = r.get('result_summary')
    if r['event'] == 'RESOLVED' and rs and rs.startswith('pilot'):
        m = re.match(r'pilot kill: (\d+) completed trades against a minimum of (\d+)', rs)
        if m:
            pilot_n[int(m.group(1))] += 1
            pilot_kinds['kill: completed < minimum'] += 1
        elif rs.startswith('pilot continue'):
            pilot_kinds['continue'] += 1
        elif rs.startswith('pilot REFUSED'):
            pilot_kinds['refused'] += 1
        else:
            pilot_kinds['kill: other'] += 1
print('pool spawn registrations (trial_id == strategy_id):', len(pool_fam), 'duplicates', pool_dupe)
judged = {}
for nm in ['bg_passes.jsonl', 'bg_failures.jsonl']:
    for r in jl(os.path.join(SNAP, nm)):
        judged[r['strategy_id']] = (r['family'], nm, r['instrument'], r.get('interval'), r['run_on'])
cov = sum(1 for s in judged if s in pool_fam)
print(f'judged rows {len(judged)}; join key strategy_id; found in pool: {cov} ({cov / len(judged):.4f})')
dis = Counter()
fam_tot = Counter()
fam_dis = Counter()
for s, (fam, nm, *_r) in judged.items():
    if s not in pool_fam:
        continue
    fam_tot[fam] += 1
    if pool_fam[s] != fam:
        dis[(fam, pool_fam[s])] += 1
        fam_dis[fam] += 1
tot = sum(fam_tot.values())
print(f'disagreeing rows: {sum(dis.values())} of {tot} joined ({sum(dis.values()) / tot:.4f})')
print(f'judged families: {len(fam_tot)}; families with ANY disagreement: {len(fam_dis)}; '
      f'families disagreeing on EVERY joined row: {sum(1 for f in fam_dis if fam_dis[f] == fam_tot[f])}')
for (a, b), n in sorted(dis.items(), key=lambda x: -x[1]):
    print(f'   judged family {a:<18} -> pool family {b!s:<18} rows {n} of {fam_tot[a]}')
print('   families agreeing on every row:', sorted(f for f in fam_tot if f not in fam_dis))
reg = {r['strategy_id']: r for r in jl(os.path.join(R, 'data', 'tester', 'registry.jsonl'))}
t0 = {r['strategy_id']: r for r in jl(os.path.join(R, 'data', 'tester', 't0_frozen.jsonl'))}
print(f'tester registry rows {len(reg)}; t0_frozen rows {len(t0)}')
n3 = 0
for s, r in reg.items():
    p = pool_fam.get(s)
    j = judged.get(s, (None,))[0]
    flag = '' if (p == r['family'] == j) else '  <-- DISAGREE'
    if flag:
        n3 += 1
    print(f"   {s:<12} pool={p!s:<18} bg_judged={j!s:<16} tester={r['family']:<16} t0={t0.get(s, {}).get('family')}{flag}")
print(f'   tester-registry strategies with a three-way disagreement: {n3} of {len(reg)}')
for s in ['S-BG-10924', 'S-BG-7903', 'S-BG-12567', 'S-BG-10696']:
    print('   fault-log example', s, 'pool', pool_fam.get(s), '/ judged', judged.get(s, (None,))[0], '/ tester', reg.get(s, {}).get('family'))

# no-join-key probe: bg_progress vs judged
print('-- bg_progress join probe')
pk = Counter()
prog_judged = 0
prog_keys = Counter()
shape = Counter()
for r in jl(os.path.join(SNAP, 'bg_progress.jsonl')):
    for k in r:
        pk[k] += 1
    shape[r['cell'].count('|')] += 1
    if str(r.get('outcome', '')).startswith('judged'):
        prog_judged += 1
        prog_keys[r['cell']] += 1
print('   progress keys:', dict(pk))
print('   cell "|"-part counts:', dict(shape))
print(f'   progress rows with outcome "judged*": {prog_judged}; distinct cell ids among them: {len(prog_keys)}; judged rows on file: {len(judged)}')
comp = Counter()
for s, (fam, nm, ins, iv, run_on) in judged.items():
    comp[(ins, fam, iv, run_on)] += 1
print(f'   composite (instrument, family, interval, run_on) over judged rows: {len(comp)} distinct for {len(judged)} rows; '
      f'collisions: {sum(v - 1 for v in comp.values() if v > 1)}')
# try the composite join: cell = sym[@iv]|family|date
hit = 0
cand = 0
jset = defaultdict(int)
for (ins, fam, iv, run_on), v in comp.items():
    d = str(run_on)[:10]
    for c in (f'{ins}|{fam}|{d}', f'{ins}@{iv}|{fam}|{d}', f'{ins}|{fam}', f'{ins}@{iv}|{fam}'):
        if c in prog_keys:
            hit += v
            break
print(f'   judged rows reachable from a progress cell id by a GUESSED composite spelling: {hit} of {len(judged)}')
print('-- pilot record (CL-37/38): what the store holds')
print('   pilot resolutions by kind:', dict(pilot_kinds))
ns = sorted(pilot_n.elements())
if ns:
    print(f'   "N completed trades against a minimum of 30": n={len(ns)} median N={statistics.median(ns)} '
          f'p25={ns[len(ns) // 4]} p75={ns[3 * len(ns) // 4]} share N in [10,23]={sum(1 for x in ns if 10 <= x <= 23) / len(ns):.3f} '
          f'share N>=15={sum(1 for x in ns if x >= 15) / len(ns):.3f}')

# ---------------------------------------------------------------- PAIR 2/3: cost (CL-17, CL-06)
print('=' * 30, 'PAIR 2/3  cost: creation constant vs registry (CL-17), passes vs priceable (CL-06)')
src = open(os.path.join(R, 'scripts', 'loop_background.py'), encoding='utf-8').read()
consts = {}
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
            and node.targets[0].id in ('CLASS_COST', 'DEFAULT_COST'):
        consts[node.targets[0].id] = eval(compile(ast.Expression(node.value), 'x', 'eval'))
print('   creation constants (AST-parsed, not imported):', {k: (v if not isinstance(v, dict) else {a: round(b * 1e4, 2) for a, b in v.items()}) for k, v in consts.items()},
      '| DEFAULT_COST bps RT =', round(consts['DEFAULT_COST'] * 1e4, 2))
sys.path.insert(0, R)
from datetime import date
from adaptive_apex.execution import cost_registry as cr
regy = cr.build_default_registry()
scheds = list(regy.schedules)
ids = Counter()
for s in scheds:
    ids[(s.instrument_id, s.venue)] += 1
print(f'   registry: {len(scheds)} schedules over {len(set(i for i, _ in ids))} instruments:', sorted(set(i for i, _ in ids)))
reg_ids = set(i for i, _ in ids)
jud_ins = Counter(v[2] for v in judged.values())
pass_ins = Counter(v[2] for v in judged.values() if v[1] == 'bg_passes.jsonl')


def norm(x):
    return re.sub(r'\.(CC|US|FOREX)$', '', x)


exact = [i for i in jud_ins if i in reg_ids]
loose = [i for i in jud_ins if i not in reg_ids and (norm(i) in reg_ids or norm(i) in {norm(q) for q in reg_ids})]
print(f'   judged instruments: {len(jud_ins)} distinct; exact id match to a registry instrument: {len(exact)} {sorted(exact)}; '
      f'match only after stripping a vendor suffix (a GUESSED key): {len(loose)} {sorted(loose)}')
print(f'   judged ROWS on an instrument with no registry schedule under either spelling: '
      f'{sum(n for i, n in jud_ins.items() if i not in exact and i not in loose)} of {sum(jud_ins.values())}')
pe = [i for i in pass_ins if i in exact or i in loose]
print(f'   PASSES: {sum(pass_ins.values())} rows over {len(pass_ins)} distinct instruments; priceable {len(pe)} {sorted(pe)}; '
      f'NOT priceable {len(pass_ins) - len(pe)} {sorted(i for i in pass_ins if i not in pe)}')
t2 = json.load(open(os.path.join(R, 'data', 'tester', 't2_status.json'), encoding='utf-8'))
ref = {k: v['why'] for k, v in t2['status'].items() if v.get('state') == 'REFUSED' and 'cost dial ABSENT' in v.get('why', '')}
print(f'   record owner 2 (t2_status.json): {len(ref)} of {len(t2["status"])} strategies REFUSED "cost dial ABSENT":',
      {k: re.search(r"for '([^']+)'", v).group(1) for k, v in ref.items()})
# registry RT bps at stated sizes
print('   registry round trip, bps, as of today, at USD 1,000 / 10,000 (share price from nothing -> ABSENT if required):')
today = date(2026, 10, 2)
for ins, ven in sorted(ids):
    out = []
    for size in (1000.0, 10000.0):
        try:
            b = regy.resolve(instrument_id=ins, venue_id=ven, account_class=[s.account_class for s in scheds if s.instrument_id == ins][0],
                             side='BUY', size_usd=size, as_of_timestamp=today)
            s_ = regy.resolve(instrument_id=ins, venue_id=ven, account_class=[s.account_class for s in scheds if s.instrument_id == ins][0],
                              side='SELL_TO_CLOSE', size_usd=size, as_of_timestamp=today)
            out.append(round(b.total_bps + s_.total_bps, 2))
        except Exception as e:
            out.append(f'{type(e).__name__}: {str(e)[:60]}')
    print(f'      {ins:<14} {ven:<7} RT@1k={out[0]}  RT@10k={out[1]}')

# ---------------------------------------------------------------- PAIR 4: n vs informative n (CL-08)
print('=' * 30, 'PAIR 4  t1_state rows vs distinct bar-dates (CL-08)')
st = defaultdict(list)
keys = Counter()
for r in jl(os.path.join(R, 'data', 'tester', 't1_state.jsonl')):
    st[r['strategy_id']].append(r)
    for k in r:
        keys[k] += 1
print('   t1_state keys:', dict(keys))
print(f'   {"strategy":<12} {"rows":>5} {"bar-dates":>9} {"eq-changes":>10} {"ratio":>6}   t2 evidence string')
tot_rows = tot_dates = 0
for s, rows in st.items():
    dates = set(r['last_date'] for r in rows if r.get('last_date'))
    eq = [r['equity'] for r in rows]
    chg = sum(1 for a, b in zip(eq, eq[1:]) if a != b)
    ev = ((t2['status'].get(s, {}).get('budget') or {}).get('evidence') or {}).get('basis', '')
    m = re.search(r'\((\d+) informative of (\d+) steps\)|(\d+) steps, (\d+) informative', ev)
    tot_rows += len(rows)
    tot_dates += len(dates)
    print(f'   {s:<12} {len(rows):>5} {len(dates):>9} {chg:>10} {len(rows) / max(1, len(dates)):>6.1f}   {m.group(0) if m else None}')
print(f'   total rows {tot_rows}, total distinct bar-dates {tot_dates}, oversampling {tot_rows / tot_dates:.1f}x')
