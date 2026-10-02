"""CL-08 from records: published T1 running_score vs the distinct bar-dates behind it."""
import sys, json, io, os
from collections import defaultdict, Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
R = r'C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod'
rows = defaultdict(int)
dates = defaultdict(set)
for line in open(os.path.join(R, 'data', 'tester', 't1_state.jsonl'), encoding='utf-8'):
    if line.strip():
        r = json.loads(line)
        rows[r['strategy_id']] += 1
        if r.get('last_date'):
            dates[r['strategy_id']].add(r['last_date'])
latest = {}
keys = Counter()
nper = 0
for line in open(os.path.join(R, 'data', 'tester', 'telemetry.jsonl'), encoding='utf-8'):
    if not line.strip():
        continue
    r = json.loads(line)
    if r.get('shape') == 'period' and r.get('stage') == 'T1':
        nper += 1
        latest[r['strategy_id']] = r
        for k in r:
            keys[k] += 1
print('T1 period rows:', nper, 'keys:', dict(keys))
bad = 0
for sid, r in latest.items():
    rs = r.get('running_score')
    numeric = isinstance(rs, (int, float))
    nd = len(dates.get(sid, ()))
    flag = numeric and nd < 20
    bad += flag
    comp = r.get('composition')
    print(f"  {sid:<12} period_end {r.get('period_end')} running_score {'%.4f' % rs if numeric else 'refused':<9} state rows {rows.get(sid, 0):<4} distinct bar-dates {nd:<3}"
          f"{'  <-- score published on <20 bar-dates' if flag else ''}  n-like fields on the score row: {[k for k in r if k in ('n', 'n_points', 'points', 'observations')]}")
print(f'strategies whose latest published score rests on <20 distinct bar-dates: {bad} of {len(latest)}')
