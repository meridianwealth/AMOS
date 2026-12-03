"""F118 / CL-1021 (session A7, 2026-12-03): r_bollinger_squeeze after the window memo against the rule as it
stood at 355be14d (the frozen copy in tests/test_cl1021_bollinger_window_memo.py), on CL-18's five cached series
and every grid member, through the stepping view. Prints one JSON line per member: positions equal, both times.
Read-only. Results: research/R-CL990-1-breach-cures-four-steps.md section 11."""
import json
import sys
import time

REPO = r"C:\dev\AdaptiveApex\wt-A7"
sys.path.insert(0, REPO)
import scripts.mc_fit_arms as mfa  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
from tests.test_cl1021_bollinger_window_memo import _frozen_rule, _walk  # noqa: E402

CACHE = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
grid, _ = rs.GRIDS["bollinger_squeeze"]
equal = total = 0
t_old = t_new = 0.0
for label in sorted(mfa.CL18_STEMS):
    series = mfa._cached_series(mfa.CL18_STEMS[label], CACHE)
    for p in grid:
        t = time.time(); a = _walk(_frozen_rule, series, p); to = time.time() - t
        t = time.time(); b = _walk(rs.r_bollinger_squeeze, series, p); tn = time.time() - t
        total += 1; equal += a == b; t_old += to; t_new += tn
        print(json.dumps({"series": label, "bars": len(series), "p": p, "equal": a == b, "entries": sum(a),
                          "old_s": round(to, 1), "new_s": round(tn, 1)}), flush=True)
print(json.dumps({"members": total, "equal": equal, "old_s": round(t_old, 1), "new_s": round(t_new, 1),
                  "speedup": round(t_old / t_new, 2)}))
