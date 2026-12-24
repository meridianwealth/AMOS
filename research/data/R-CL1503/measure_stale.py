"""F357 / CL-1503 measurement (session A15, 2026-12-24), read-only: for every non-void leg S1-1 books,
count the leg intervals (prev, d] in which an instrument's comparator close(<= d) is dated on or
before prev (no close inside the interval: carried), and how many of those carried the leg a
nonzero return. Usage: py -3.14 measure_stale.py ROOT RUN_ON"""
import bisect, json, os, sys
sys.path.insert(0, os.getcwd())
from adaptive_apex.health import milestone_score as M
from adaptive_apex.testing.forward_exposure import bar_path, bar_returns
from adaptive_apex.testing.forward_holds import voided
root, run_on = sys.argv[1], sys.argv[2]
state = [r for r in M._jsonl(os.path.join(root, M.T1_STATE_REL))]
void = voided(root)
seen = set(); tot = dict(legs=0, intervals=0, carried=0, carried_nonzero=0)
per = []
for reg in M._jsonl(os.path.join(root, M.REGISTRY_REL)):
    sid = str(reg.get("strategy_id", ""))
    if not sid or sid in void or sid in seen: continue
    seen.add(sid)
    rets = dict(bar_returns(state, sid))
    if not rets: continue
    syms = list(reg.get("instruments") or []) or [reg.get("instrument")]
    series = [M._closes(root, M._scored_symbol(str(s)), run_on) for s in syms if s]
    if not series or any(c is None for c in series): continue
    dates = [d for d, _ in bar_path(state, sid)]
    tot["legs"] += 1
    n = c = cz = 0; worst = 0; ex = []
    for p, d in zip(dates, dates[1:]):
        n += 1
        for cl in series:
            ks = sorted(cl); i = bisect.bisect_right(ks, d)
            if i and ks[i-1] <= p:
                c += 1
                r = rets.get(d)
                if r: cz += 1; ex.append((d, ks[i-1], r))
                break
    tot["intervals"] += n; tot["carried"] += c; tot["carried_nonzero"] += cz
    last = max(max(cl) for cl in series)
    per.append(dict(sid=sid, syms=syms, intervals=n, carried=c, carried_nonzero=cz,
                    last_bar=dates[-1] if dates else None, last_close=last, examples=ex[:3]))
print(json.dumps(dict(root=root, run_on=run_on, totals=tot, legs=per), indent=1, default=str))
