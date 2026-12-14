"""R-CL1199 step 1: the forward paths' STRUCTURE under each candidate unit (session A12, 2026-12-14).

    py -3.14 research/data/R-CL1199/step1_structure.py <live root>

Reads data/tester/t1_state.jsonl and telemetry.jsonl READ-ONLY. Only bar dates BEFORE 2026-11-16 are
used (the cohort after is held, as R15 kept it); no mean, variance, t or size is computed or printed:
counts only (steps, non-zero steps = held bars, runs of consecutive non-zero steps, trade rows).
"""
import collections, json, statistics, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
from adaptive_apex.testing.forward_exposure import bar_returns
from adaptive_apex.governance import jsonl_rows as JR

CUT = "2026-11-16"
root = pathlib.Path(sys.argv[1])
state = [r for r in JR.read_rows(root / "data/tester/t1_state.jsonl").rows if isinstance(r, dict)]
def cut(r):
    r = dict(r)
    be = r.get("bar_equity")
    if isinstance(be, list):
        r["bar_equity"] = [p for p in be if isinstance(p, list) and str(p[0]) < CUT]
        if not r["bar_equity"] and str(r.get("last_date") or "") >= CUT:
            return None
    elif str(r.get("last_date") or "") >= CUT:
        return None
    return r
state = [c for c in (cut(r) for r in state) if c is not None]
sids = sorted({str(r.get("strategy_id", "")).split("::")[0] for r in state if r.get("strategy_id")})
tele = [r for r in JR.read_rows(root / "data/tester/telemetry.jsonl").rows
        if isinstance(r, dict) and r.get("shape") == "trade" and str(r.get("decided_on", "")) < CUT]
trades = collections.Counter(str(r.get("strategy_id", "")).split("::")[0] for r in tele)

rows = []
for sid in sids:
    rets = [x for _, x in bar_returns(state, sid)]
    nz = [x != 0.0 for x in rets]
    runs = sum(1 for i, b in enumerate(nz) if b and (i == 0 or not nz[i - 1]))
    lens, cur = [], 0
    for b in nz + [False]:
        if b: cur += 1
        elif cur: lens.append(cur); cur = 0
    rows.append(dict(sid=sid, steps=len(rets), held=sum(nz), runs=runs, trade_rows=trades.get(sid, 0),
                     max_run=max(lens) if lens else 0))
act = [r for r in rows if r["runs"]]
print(f"bars before {CUT}; strategies with a path: {len(rows)}; with >= 1 run: {len(act)}")
print(f"total steps {sum(r['steps'] for r in rows)}, held bars {sum(r['held'] for r in rows)}, "
      f"runs {sum(r['runs'] for r in rows)}, trade rows {sum(r['trade_rows'] for r in rows)}")
per = [r["held"] / r["runs"] for r in act]
if per:
    print(f"held bars per run: median {statistics.median(per):.1f}, max {max(per):.1f}, "
          f"pooled {sum(r['held'] for r in act) / sum(r['runs'] for r in act):.2f}; longest run {max(r['max_run'] for r in act)}")
print(f"floor 30 met on HELD BARS (K, as shipped): {sum(r['held'] >= 30 for r in rows)}")
print(f"floor 30 met on RUNS (T/C/A): {sum(r['runs'] >= 30 for r in rows)}")
print(f"held bars >= 30 with runs < 30: {sum(r['held'] >= 30 and r['runs'] < 30 for r in rows)}")
print(f"runs vs trade rows (an entry and an exit are two rows; an open trade one): "
      f"runs*2 - trade_rows in [-1, 1] for {sum(abs(2 * r['runs'] - r['trade_rows']) <= 1 for r in act)} of {len(act)}")
print("sid steps held runs trade_rows max_run")
for r in sorted(act, key=lambda r: -r["held"]):
    print(r["sid"], r["steps"], r["held"], r["runs"], r["trade_rows"], r["max_run"])
