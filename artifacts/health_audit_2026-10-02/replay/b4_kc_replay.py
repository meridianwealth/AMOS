"""Can a door's verdict be replayed from its own persisted (value, threshold)?"""
import sys, json, io, os
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for nm in ('bg_passes.jsonl', 'bg_failures.jsonl'):
    with open(os.path.join(HERE, 'snap', nm), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                r['_src'] = nm
                if 'g1_door_values' in r:
                    rows.append(r)
RULE = {'sample_sufficiency': lambda v, t: v >= t, 'regime_lag': lambda v, t: v < t,
        'drawdown_envelope': lambda v, t: v <= t, 'cost_speed_limit': lambda v, t: v <= t,
        'kc1_risk_gate': lambda v, t: v > t, 'kc2_return_floor': lambda v, t: v >= t}
print('rows with door values:', len(rows))
for door, rule in RULE.items():
    c = Counter()
    ex = None
    for r in rows:
        d = r['g1_door_values'][door]
        if d['value'] is None or d['threshold'] is None:
            c['not replayable (null)'] += 1
            continue
        want = 'PASSED' if rule(d['value'], d['threshold']) else 'FAILED'
        if want == d['state']:
            c['replays'] += 1
        else:
            c['REPLAY DISAGREES'] += 1
            bm = r.get('kc1_benchmark_met')
            c[f'   disagree with kc1_benchmark_met={bm}'] += 1
            c[f'   disagree in {r["_src"]}'] += 1
            if ex is None or r['_src'] == 'bg_passes.jsonl':
                ex = (r['strategy_id'], r['_src'], d)
    print(door, dict(c))
    if ex:
        print('    e.g.', ex)
c = Counter()
for r in rows:
    c[(r.get('kc1_benchmark_met'), r['g1_door_values']['kc1_risk_gate']['state'])] += 1
print('kc1_benchmark_met x kc1 state:', {str(k): v for k, v in c.items()})
