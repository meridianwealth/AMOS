"""CL-1363 research simulation: the shipped fixed-margin fall test against an
SE-aware candidate, on A7's plant (audit A7_R03 i48a_d1_decay_plant.py, same
worlds: weekday calendar, daily vol 1.5%, the estate's own score_from_path).

Candidate: fell iff late < early - max(0.10, Z * sd), sd^2 = c^2 (1/n_e - 1/n_l),
the variance of the difference of two NESTED expanding-window means (the later
window contains the earlier, so Var(m_l - m_e) = s^2 (1/n_e - 1/n_l), not the
sum of the two variances). c^2 = w^2 q (1 + SR_p^2 / 2) from the latest row's
own basis (Lo 2002's IID se). Early rows carry no se on the live store (49 of 49
strategies), so n at a period without a basis is derived from the latest row's
n_returns less the periods after it, at the strategy's own returns-per-period.

Usage: py -3.14 research/cl1239/sim_fall_se.py N SEED [--early-basis-dropped]
"""
import sys, random, math, datetime as dt, json
sys.path.insert(0, '.')
from adaptive_apex.testing.forward_exposure import score_from_path
from adaptive_apex.research.family_fade import member_trends
from adaptive_apex.testing.t1_paper import PAPER_WEIGHT

Z = 1.645
FALL = 0.10

def days(n, start=dt.date(2026, 1, 5)):
    out = []; d = start
    while len(out) < n:
        if d.weekday() < 5: out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out

def candidate(rows, window=5, z=Z):
    rows = sorted(rows, key=lambda r: r['period_end'])
    if len(rows) < 2 * window: return None
    vals = [r['running_score'] for r in rows]
    early = sum(vals[:window]) / window; late = sum(vals[-window:]) / window
    ref = rows[-1]['running_score_basis']
    q, n_ref = ref['returns_per_year'], ref['n_returns']
    sr_p = rows[-1]['running_score'] / (PAPER_WEIGHT * math.sqrt(q))
    c2 = PAPER_WEIGHT ** 2 * q * (1 + sr_p ** 2 / 2)
    def n_at(i):
        b = rows[i].get('running_score_basis')
        if b: return b['n_returns']
        return n_ref - (len(rows) - 1 - i)
    n_e, n_l = n_at(window // 2), n_at(len(rows) - 1 - window // 2)
    sd = math.sqrt(max(c2 * (1 / max(n_e, 1) - 1 / max(n_l, 1)), 0.0))
    return late < early - max(FALL, z * sd)

def world(sr_fn, T, rng, drop_early, vol=0.015):
    ds = days(T + 1); eq = [1.0]
    for t in range(T):
        eq.append(eq[-1] * (1 + rng.gauss(sr_fn(t, T) * vol / math.sqrt(252), vol)))
    path = list(zip(ds, eq)); rows = []
    for k in range(1, T + 1):
        rec = score_from_path(path[:k + 1], weight=PAPER_WEIGHT)
        if rec.get('score') is None: continue
        b = {kk: rec[kk] for kk in ('n_returns', 'returns_per_year', 'se')}
        rows.append({'shape': 'period', 'strategy_id': 'X', 'period_end': ds[k],
                     'running_score': float(rec['score']), 'running_score_basis': b})
    if drop_early:   # the live store: no basis on the earliest rows
        for r in rows[: len(rows) // 2]: r.pop('running_score_basis')
    return member_trends(rows)['X'].fell, candidate(rows)

def main():
    N, seed = int(sys.argv[1]), int(sys.argv[2]); drop = '--early-basis-dropped' in sys.argv
    rng = random.Random(seed); out = {'N': N, 'seed': seed, 'early_basis_dropped': drop, 'cells': []}
    cells = [('stationary SR0', lambda t, T: 0.0), ('stationary SR1', lambda t, T: 1.0),
             ('stationary SR2', lambda t, T: 2.0),
             ('decay SR2->0 at half', lambda t, T: 2.0 if t < T / 2 else 0.0),
             ('decay SR2->-1 at half', lambda t, T: 2.0 if t < T / 2 else -1.0),
             ('decay SR2->-3 at half', lambda t, T: 2.0 if t < T / 2 else -3.0)]
    for T in (40, 63, 126, 252):
        for label, fn in cells:
            res = [world(fn, T, rng, drop) for _ in range(N)]
            old = sum(1 for a, _ in res if a) / N; new = sum(1 for _, b in res if b) / N
            out['cells'].append({'T': T, 'cell': label, 'shipped': round(old, 3), 'candidate': round(new, 3)})
            print(f"T={T:4d} {label:24s} shipped {old:.3f}  candidate {new:.3f}")
    print(json.dumps(out)[:200])
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(out, indent=1), f"research/cl1239/sim_fall_se_s{seed}{'_drop' if drop else ''}.json")

main()
