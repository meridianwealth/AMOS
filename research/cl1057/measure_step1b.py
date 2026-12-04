"""CL-1057 step 1 again (session A3, 2026-12-04). Read-only on the live tree's held caches; writes only its .out.json.

Measures, for the ruled basket members (US: AMD, LIN, COST; fx: EURUSD, CHFZAR):
  1. the session cut: bars per session day at 1h, and at 4h / 8h as `clock_bars.cut_for` cuts them from the held 1h
     cache (the path `market_data._clock_cut_hours` takes, CL-518);
  2. pairwise correlation of the members' bar returns at 1h, 4h and 1d on their common stamps, and the share of
     stamps the members hold in common;
  3. the effective number of independent members, B / (1 + (B - 1) * mean rho), the breadth a basket buys.
Derived from data; every figure in the note's section 3 comes from here.
"""
import csv
import itertools
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from adaptive_apex.series import clock_bars as CB  # noqa: E402

LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
CACHE = LIVE / "data" / "cache"
HERE = Path(__file__).resolve().parent
LANES = {"us": ["AMD.US", "LIN.US", "COST.US"], "fx": ["EURUSD.FOREX", "CHFZAR.FOREX"]}


def read(sym, iv):
    name = sym.replace(".", "_") + ("_daily.csv" if iv == "1d" else f"_{iv}.csv")
    p = CACHE / name
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as fh:
        return [(r[0], float(r[1])) for r in csv.reader(fh) if r and r[0][:1].isdigit() and r[1]]


def series(sym, iv):
    if iv in ("1h", "1d", "15m"):
        return read(sym, iv)
    h = read(sym, "1h")
    if h is None:
        return None
    span = {"4h": 240, "8h": 480}[iv]
    return [(b[0], float(b[1])) if isinstance(b, tuple) else (b["ts"], float(b["close"]))
            for b in CB.cut_for(sym, h, span_minutes=span, step_minutes=60)]


def rets(s):
    return {s[i][0]: math.log(s[i][1] / s[i - 1][1]) for i in range(1, len(s)) if s[i - 1][1] > 0 and s[i][1] > 0}


out = {"live_root": str(LIVE)}
for lane, members in LANES.items():
    lo = out[lane] = {}
    for iv in ("15m", "1h", "4h", "8h", "1d"):
        try:
            ss = {m: series(m, iv) for m in members}
        except Exception as exc:  # noqa: BLE001 - recorded, not hidden
            lo[iv] = {"error": f"{type(exc).__name__}: {exc}"}
            continue
        if any(v is None for v in ss.values()):
            lo[iv] = {"missing": [m for m, v in ss.items() if v is None]}
            continue
        per_day = {m: Counter(str(d)[:10] for d, _ in v) for m, v in ss.items()}
        rr = {m: rets(v) for m, v in ss.items()}
        common = set.intersection(*(set(v) for v in rr.values()))
        union = set.union(*(set(v) for v in rr.values()))
        pairs = {}
        for a, b in itertools.combinations(members, 2):
            ks = sorted(set(rr[a]) & set(rr[b]))
            if len(ks) > 30:
                pairs[f"{a}~{b}"] = round(statistics.correlation([rr[a][k] for k in ks], [rr[b][k] for k in ks]), 4)
        mrho = statistics.mean(pairs.values()) if pairs else None
        B = len(members)
        lo[iv] = {"bars": {m: len(v) for m, v in ss.items()},
                  "first": {m: v[0][0] for m, v in ss.items()}, "last": {m: v[-1][0] for m, v in ss.items()},
                  "bars_per_day_mode": {m: Counter(c.values()).most_common(3) for m, c in per_day.items()},
                  "common_share_of_union": round(len(common) / len(union), 4) if union else None,
                  "pair_rho": pairs, "mean_rho": round(mrho, 4) if mrho is not None else None,
                  "effective_members": round(B / (1 + (B - 1) * mrho), 3) if mrho is not None else None}

(HERE / "measure_step1b.out.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1, default=str))
