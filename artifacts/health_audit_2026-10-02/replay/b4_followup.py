"""B4 follow-up: the conditional shapes the four invariant kinds cannot express."""
import sys, json, io, os
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, 'snap')
rows = []
for nm in ['bg_passes.jsonl', 'bg_failures.jsonl']:
    with open(os.path.join(SNAP, nm), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                r['_src'] = nm
                rows.append(r)
print('judged rows', len(rows), 'with g1_door_values', sum(1 for r in rows if 'g1_door_values' in r))

# (a) drawdown value vs threshold
dd = [r for r in rows if 'g1_door_values' in r]
c = Counter()
neq = []
for r in dd:
    d = r['g1_door_values']['drawdown_envelope']
    v, t, s = d['value'], d['threshold'], d['state']
    if v is None or t is None:
        c[(s, 'value_or_threshold_null', 'v' if v is None else '', 't' if t is None else '')] += 1
    else:
        rel = 'EQ' if v == t else ('LT' if v < t else 'GT')
        c[(s, rel)] += 1
        if rel != 'EQ':
            neq.append((r['strategy_id'], v, t))
print('(a) drawdown_envelope state x relation:', dict(c))
print('    sample non-equal:', neq[:3])

# (b) per door: state x relation(value,threshold)
print('(b) door state x relation(value, threshold)  [rows with g1_door_values]')
doors = ['sample_sufficiency', 'parameter_plateau', 'regime_lag', 'drawdown_envelope',
         'cost_speed_limit', 'kc1_risk_gate', 'kc2_return_floor', 'kc3_fragility']
samples = defaultdict(list)
for door in doors:
    c = Counter()
    for r in dd:
        d = r['g1_door_values'][door]
        v, t, s = d['value'], d['threshold'], d['state']
        if v is None and t is None:
            rel = 'both_null'
        elif v is None:
            rel = 'value_null'
        elif t is None:
            rel = 'thr_null'
        else:
            rel = 'v==t' if v == t else ('v<t' if v < t else 'v>t')
        c[(s, rel)] += 1
        if len(samples[(door, s, rel)]) < 2:
            samples[(door, s, rel)].append((r['strategy_id'], r['family'], r['instrument'], v, t, d['reason'][:70]))
    print('   ', door, {f'{k[0]}|{k[1]}': v for k, v in sorted(c.items())})
for k in [('kc1_risk_gate', 'PASSED', 'v<t'), ('kc2_return_floor', 'PASSED', 'v<t'),
          ('kc1_risk_gate', 'FAILED', 'v>t'), ('kc2_return_floor', 'FAILED', 'v>t'),
          ('cost_speed_limit', 'PASSED', 'v>t'), ('cost_speed_limit', 'FAILED', 'v<t'),
          ('sample_sufficiency', 'PASSED', 'v<t'), ('sample_sufficiency', 'FAILED', 'v>t'),
          ('regime_lag', 'PASSED', 'v>t')]:
    if samples.get(k):
        print('    sample', k, samples[k])

# (c) CL-36: FAILED + "not evaluated" + value present
print('(c) CL-36 contradiction counts')
for door in ['kc1_risk_gate', 'kc2_return_floor', 'kc3_fragility']:
    c = Counter()
    for r in dd:
        d = r['g1_door_values'][door]
        ne = 'not evaluated' in (d['reason'] or '')
        c[(d['state'], 'reason:not-evaluated' if ne else ('reason:blank' if not d['reason'] else 'reason:other'),
           'value:present' if d['value'] is not None else 'value:null')] += 1
    print('   ', door, {'|'.join(k): v for k, v in sorted(c.items())})

# (e) regime lag
c = Counter(); th = Counter()
for r in dd:
    d = r['g1_door_values']['regime_lag']
    c[d['value']] += 1; th[d['threshold']] += 1
print('(e) regime_lag.value dist', dict(c), ' threshold distinct', len(th), 'min/max', min(th), max(th))
# old rows without door values
c = Counter((r['_src'], 'g1_door_values' in r) for r in rows)
print('    rows by (file, has door values):', dict(c))
c = Counter(r['run_on'] for r in rows if 'g1_door_values' in r)
print('    door-value rows first/last run_on', min(c), max(c))
c = Counter(r['g1_doors']['regime_lag'] for r in rows); print('    g1_doors.regime_lag', dict(c))
c = Counter(r['g1_doors']['drawdown_envelope'] for r in rows); print('    g1_doors.drawdown_envelope', dict(c))
