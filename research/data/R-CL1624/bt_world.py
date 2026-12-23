"""Break test F17#2, 'vary the world size' and 'try the obvious fix': a synthetic record of THREE
versions over many days, against the build's in_force/convention, and against the obvious fix
(filter once at process start on the start day). No clock, no randomness."""
import sys, pathlib, json, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
import scripts.run_specifications as rs
from adaptive_apex.research import family_convention as fc
book = rs.GRIDS["stoch_rsi"]
V = {"stoch_rsi": [
    {"version": 2, "candidate": {"v": 2}, "grid": [{"v": 2}], "ruling": "ADD-1", "effective": "2027-01-10"},
    {"version": 3, "candidate": {"v": 3}, "grid": [{"v": 3}], "ruling": "ADD-2", "effective": "2027-03-01"}]}
def truth(day):
    return 3 if day >= "2027-03-01" else 2 if day >= "2027-01-10" else 1
days = [(dt.date(2026, 12, 1) + dt.timedelta(d)).isoformat() for d in range(150)]
build_wrong = [d for d in days if fc.convention("stoch_rsi", {"stoch_rsi": book}, V, on=d).version != truth(d)]
# the obvious fix: read the record once, as of the PROCESS START day, and keep it all run
starts = days[::7]
obvious_wrong = 0; obvious_total = 0
for s in starts:
    frozen = fc.in_force(V, s)
    for d in days:
        if d < s or d > (dt.date.fromisoformat(s) + dt.timedelta(30)).isoformat():
            continue          # a process lives at most 30 days in this world
        obvious_total += 1
        obvious_wrong += fc.convention("stoch_rsi", {"stoch_rsi": book}, frozen).version != truth(d)
undated_wrong = sum(fc.convention("stoch_rsi", {"stoch_rsi": book}, V).version != truth(d) for d in days)
print(json.dumps({"days": len(days), "build_wrong_days": len(build_wrong),
                  "base_undated_wrong_days": undated_wrong,
                  "obvious_fix_process_start": {"process_days": obvious_total, "wrong": obvious_wrong}}, indent=1))
