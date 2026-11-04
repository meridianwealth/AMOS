"""M11 (CL-559's break test, research only, session prod-92). Recommendation under test: measure the
station against the book per family at registered costs on the wider set, because only that can say
whether M2c's flat 20 bps moved the sign.

PRE-REGISTERED 2026-11-04, before the first run:
 PLANTED, the statistic alone (STN-book gap, per-bar Sharpe by instrument-year, pooled):
   FLIP  object A turns often with a higher gross return, object B rarely. The rule must read B ahead at
         flat 20 bps and A ahead at a 2 bps charge: if it cannot, the measurement cannot see what it is for.
   HOLD  the same at equal charge in both readings: the sign must not move.
   ABSENT half the instruments have no schedule: they must be read as unpriced and named, never at zero.
 REAL, the same instruments as M2c, station against book at flat 0, 5, 20, 80 bps round trip, and at
   each instrument's REGISTERED all-in round trip at USD 1,000 (`cell_cost.registry_cost`) on the subset
   the registry prices, the unpriced counted by name.
 READING: the recommendation stands if FLIP and HOLD behave and ABSENT names; it is UNDERCUT if the
   registry prices too little of the set to read any family (fewer than 8 priced instruments in every
   family), and then says so. "Cost moved the sign" is read per family only where the sign at 0 and at 80
   differ. Family-years share years, so each t overstates.
"""
import collections
import concurrent.futures as cf
import datetime as dt
import json
import math
import os
import random
import sys

sys.path.insert(0, "C:/t/f17")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/scripts")
from m2b_persistence import PER_FAMILY, YEARS, load, sharpe, tried, tstat  # noqa: E402

OUT = "C:/t/f17/m11"
FLATS = (0.0, 0.0005, 0.0020, 0.0080)


def by_year_scores(dates, rets, turns, cost):
    by = collections.defaultdict(list)
    for d, r, t in zip(dates, rets, turns):
        by[int(d[:4])].append(r - cost / 2 * t)
    return {y: s for y, s in ((y, sharpe(v)) for y, v in by.items()) if s is not None}


def gaps(per_inst, costs_of):
    """per_inst: {sym: (dates, ra, ta, rb, tb)}; costs_of(sym) a cost or None. Mean over year of pooled
    (A - B) per-bar Sharpe; returns (t, mean, years, priced, unpriced)."""
    a, b = collections.defaultdict(list), collections.defaultdict(list)
    priced, unpriced = 0, []
    for s, (d, ra, ta, rb, tb) in per_inst.items():
        c = costs_of(s)
        if c is None:
            unpriced.append(s)
            continue
        priced += 1
        for y, v in by_year_scores(d, ra, ta, c).items():
            a[y].append(v)
        for y, v in by_year_scores(d, rb, tb, c).items():
            b[y].append(v)
    diffs = [sum(a[y]) / len(a[y]) - sum(b[y]) / len(b[y]) for y in sorted(a)
             if y in b and len(a[y]) >= 8 and len(b[y]) >= 8]
    t, m, n = tstat(diffs) if diffs else (None, None, 0)
    return {"t": t, "mean": m, "years": n, "priced": priced, "unpriced": len(unpriced)}


def planted():
    rng = random.Random(20261159)
    insts = {}
    for i in range(30):
        d0 = dt.date(2010, 1, 4)
        dates, ra, ta, rb, tb = [], [], [], [], []
        for k in range(252 * 10):
            dates.append(f"{2010 + k // 252}-{(k % 252) // 21 + 1:02d}-{(k % 252) % 21 + 1:02d}")
            z = rng.gauss(0, 0.01)
            ra.append(z + 0.0004 + rng.gauss(0, 0.002))
            ta.append(1 if k % 2 == 0 else 0)      # turns every other bar
            rb.append(z + 0.0002 + rng.gauss(0, 0.002))
            tb.append(1 if k % 60 == 0 else 0)     # turns rarely
        insts[f"S{i}"] = (dates, ra, ta, rb, tb)
    syms = sorted(insts)
    half = set(syms[:15])
    return {"FLIP_flat_20bps": gaps(insts, lambda s: 0.0020),
            "FLIP_charge_2bps": gaps(insts, lambda s: 0.0002),
            "HOLD_flat": gaps(insts, lambda s: 0.0010),
            "HOLD_same_charge_again": gaps(insts, lambda s: 0.0010),
            "ABSENT": gaps(insts, lambda s: 0.0002 if s in half else None)}


def one_family(args):
    family, names = args
    path = os.path.join(OUT, family + ".json")
    if os.path.exists(path):
        return family, "cached"
    import run_specifications as rs
    from adaptive_apex.research.cell_cost import registry_cost
    grid, book = rs.GRIDS[family]
    fn = rs.SINGLE[family]
    per = {}
    for s in names:
        ser = load(s)
        if not ser or len(ser) < 1500:
            continue
        try:
            n = len(ser) - rs.WARMUP
            pos = []
            for p in grid:
                q, cur = [], 0
                for i in range(rs.WARMUP, len(ser)):
                    q.append(cur)
                    cur = fn(ser, i, p, cur)
                pos.append(q)
            bi = grid.index(book)
        except Exception as exc:
            return family, f"skipped {type(exc).__name__}"
        dates, rs_s, ts_s, rb, tb = [], [], [], [], []
        prev_bar, prev_b = 0.0, 0
        for j in range(n):
            i = rs.WARMUP + j
            r = math.log(ser[i][1] / ser[i - 1][1])
            pbar = sum(1.0 if q[j] else 0.0 for q in pos) / len(pos)
            pb = 1 if pos[bi][j] else 0
            dates.append(ser[i][0]); rs_s.append(pbar * r); ts_s.append(abs(pbar - prev_bar))
            rb.append(pb * r); tb.append(1 if pb != prev_b else 0)
            prev_bar, prev_b = pbar, pb
        per[s] = (dates, rs_s, ts_s, rb, tb)
        if len(per) >= PER_FAMILY:
            break
    reg = {}
    for s in per:
        rc = registry_cost(s, as_of="2026-11-04")
        reg[s] = rc.round_trip if rc.priced else None
    res = {"family": family, "instruments": len(per), "registered": {s: v for s, v in reg.items() if v is not None},
           "unpriced": sorted(s for s, v in reg.items() if v is None)}
    if len(per) >= 8:
        for c in FLATS:
            res[f"flat_{int(c * 1e4)}bps"] = gaps(per, lambda s, c=c: c)
        res["registered_subset"] = gaps(per, lambda s: reg[s])
    tmp = path + ".tmp"
    json.dump(res, open(tmp, "w"))
    os.replace(tmp, path)
    return family, f"{len(per)} instruments, {sum(v is not None for v in reg.values())} priced"


def main():
    import run_specifications as rs
    os.makedirs(OUT, exist_ok=True)
    print("PLANTED", json.dumps(planted()), flush=True)
    work = [(f, n) for f, n in sorted(tried().items()) if f in rs.SINGLE and f in rs.GRIDS]
    with cf.ProcessPoolExecutor(max_workers=4) as ex:
        for fam, what in ex.map(one_family, work):
            print(fam, what, flush=True)
    rows = []
    for f, _ in work:
        r = json.load(open(os.path.join(OUT, f + ".json"))) if os.path.exists(os.path.join(OUT, f + ".json")) else None
        if not r or "flat_0bps" not in r:
            print(f, "no reading", flush=True)
            continue
        line = {k: (None if r[k]["t"] is None else round(r[k]["t"], 2)) for k in ("flat_0bps", "flat_5bps", "flat_20bps", "flat_80bps")}
        rs_ = r["registered_subset"]
        print(f, "STN-book t", line, "registered", None if rs_["t"] is None else round(rs_["t"], 2), "priced", rs_["priced"], "of", r["instruments"], flush=True)
        rows.append(r)
    for k in ("flat_0bps", "flat_5bps", "flat_20bps", "flat_80bps"):
        m = [x[k]["mean"] for x in rows if x[k]["mean"] is not None]
        print("MEAN over families", k, round(sum(m) / len(m), 5), "families", len(m), "negative", sum(v < 0 for v in m), flush=True)
    print("FAMILIES READABLE at registered costs", sum(1 for x in rows if x["registered_subset"]["years"] > 0), "of", len(rows), flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
