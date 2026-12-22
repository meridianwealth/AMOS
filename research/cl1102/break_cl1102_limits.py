"""R-CL1102-1 step 1: each reading of condition (d)'s limit, broken alone on OUR stores. READ-ONLY.

    py -3.14 research/cl1102/break_cl1102_limits.py <LIVE_TREE>

Two bases, both reported:
  RATE    cost.dial.dial_bps against raw paper fills (telemetry explicit + implicit, CL-1086 M1's sum):
          what the CL-1102 row and CL-1086 M4 measured; the gate's basis only on a PRE-FRAMEWORK day.
  INFORCE pool.own.dial_bps (the all-in round trip at the deployed size) and pool.own.var_bps2 (the
          restated fills): what `t2_promotion_gate` hands (d) while the framework is in force
          (scripts/t2_live_run.py: `cost_dial_bps=allin`, fills restated, addendum 665 decision 3).
For every T2 strategy with a dial and two or more fills, under each limit reading:

  D0  limit = 0.25 x dial          (today: the ruled words, the dial read as the ROUND TRIP)
  D1  limit = 0.25 x dial / 2      (the words read with the PER-FILL dial; 0.125 x round trip)

the first n >= 30 at which the shipped stopping width (containment.uniform_half_width on the sample
variance) is inside the limit, capped at CAP, and the fills a year the strategy has shown, so each stop n
reads in years. Also: whether the sample's own MEAN already exceeds the limit (a sample with a flat fee in
it, against a rates-only dial). Pure reads; no clock (S8); no randomness.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(sys.argv[1])
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.testing.containment import uniform_half_width  # noqa: E402

CAP = 100_000


def stop_n(var: float, limit: float):
    if limit <= 0:
        return None
    if uniform_half_width(var, 30) <= limit:
        return 30
    if uniform_half_width(var, CAP) > limit:
        return None
    lo, hi = 30, CAP
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if uniform_half_width(var, mid) <= limit:
            hi = mid
        else:
            lo = mid
    return hi


def main() -> int:
    st = json.loads((ROOT / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    dial = {}
    for sid, r in st["status"].items():
        d = ((r.get("cost") or {}).get("dial") or {}).get("dial_bps")
        if isinstance(d, (int, float)) and d > 0:
            dial[sid] = float(d)
    by = defaultdict(list)
    for line in (ROOT / "data/tester/telemetry.jsonl").read_text(encoding="utf-8").splitlines():
        line = line.strip().strip("\x00")
        if not line or '"trade"' not in line:
            continue
        r = json.loads(line)
        if r.get("shape") != "trade" or not r.get("fills"):
            continue
        sf = r.get("shortfall") or {}
        v = sum(float(sf[k]) for k in ("explicit", "implicit") if isinstance(sf.get(k), (int, float)))
        by[r["strategy_id"]].append((str(r.get("decided_on"))[:10], v))
    inforce = {}
    for sid, r in st["status"].items():
        own = (r.get("pool") or {}).get("own") or {}
        if isinstance(own.get("dial_bps"), (int, float)) and isinstance(own.get("var_bps2"), (int, float)):
            inforce[sid] = (float(own["dial_bps"]), float(own["mean_bps"]), float(own["var_bps2"]) ** 0.5)
    rows = []
    for basis in ("RATE", "INFORCE"):
      for sid, xs in sorted(by.items()):
        if len(xs) < 2:
            continue
        if basis == "RATE":
            if sid not in dial:
                continue
            vals = [v for _, v in xs]
            dial_b, m, sd = dial[sid], statistics.fmean(vals), statistics.stdev(vals)
        else:
            if sid not in inforce:
                continue
            dial_b, m, sd = inforce[sid]
        d0 = date.fromisoformat(min(d for d, _ in xs))
        d1 = date.fromisoformat(max(d for d, _ in xs))
        per_year = len(xs) / max((d1 - d0).days, 1) * 365.25
        lim0, lim1 = 0.25 * dial_b, 0.125 * dial_b
        n0, n1 = stop_n(sd * sd, lim0), stop_n(sd * sd, lim1)
        rows.append({"basis": basis, "strategy": sid, "fills": len(xs), "fills_per_year": round(per_year, 1),
                     "dial_bps": round(dial_b, 4), "mean_bps": round(m, 4), "sd_bps": round(sd, 4),
                     "D0_limit": round(lim0, 4), "D0_stop_n": n0,
                     "D0_years": None if n0 is None else round(n0 / per_year, 1),
                     "D1_limit": round(lim1, 4), "D1_stop_n": n1,
                     "D1_years": None if n1 is None else round(n1 / per_year, 1),
                     "mean_over_D0_limit": m > lim0})
    out = {"root": str(ROOT), "as_of": st.get("as_of")}
    for b in ("RATE", "INFORCE"):
        rs = [r for r in rows if r["basis"] == b]
        out[b] = {"strategies": len(rs),
                  "D0_stop_at_floor": sum(1 for r in rs if r["D0_stop_n"] == 30),
                  "D1_stop_at_floor": sum(1 for r in rs if r["D1_stop_n"] == 30),
                  "D0_never_by_cap": sum(1 for r in rs if r["D0_stop_n"] is None),
                  "D1_never_by_cap": sum(1 for r in rs if r["D1_stop_n"] is None)}
    out["rows"] = rows
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
