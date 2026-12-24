"""F357 / CL-1503 step 1 (A15, 2026-12-24), read-only: per leg, how many instruments, and the longest
calendar gap (days) between consecutive comparator closes inside the leg's own bar span, so a
fixed k-day age limit can be broken against the real calendars. Usage: py -3.14 measure_gaps.py ROOT RUN_ON"""
import json, os, sys
from datetime import date
sys.path.insert(0, os.getcwd())
from adaptive_apex.health import milestone_score as M
from adaptive_apex.testing.forward_exposure import bar_path, bar_returns
from adaptive_apex.testing.forward_holds import voided
root, run_on = sys.argv[1], sys.argv[2]
state = list(M._jsonl(os.path.join(root, M.T1_STATE_REL))); void = voided(root); seen = set(); out = []
d0 = lambda s: date.fromisoformat(str(s)[:10])
for reg in M._jsonl(os.path.join(root, M.REGISTRY_REL)):
    sid = str(reg.get("strategy_id", ""))
    if not sid or sid in void or sid in seen or not bar_returns(state, sid): continue
    seen.add(sid)
    syms = list(reg.get("instruments") or []) or [reg.get("instrument")]
    series = [M._closes(root, M._scored_symbol(str(s)), run_on) for s in syms if s]
    if not series or any(c is None for c in series): continue
    dates = [d for d, _ in bar_path(state, sid)]
    lo, hi = dates[0], dates[-1]
    gaps = []
    for cl in series:
        ks = sorted(k for k in cl if lo <= k <= hi)
        gaps.append(max([(d0(b) - d0(a)).days for a, b in zip(ks, ks[1:])] or [0]))
    bg = max([(d0(b) - d0(a)).days for a, b in zip(dates, dates[1:])] or [0])
    out.append(dict(sid=sid, syms=syms, n_instruments=len(series), max_close_gap_days=gaps, max_bar_gap_days=bg, span=[lo, hi]))
print(json.dumps(out, indent=1))
