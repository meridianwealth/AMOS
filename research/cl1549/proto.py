"""CL-1549 prototype measurement: the F70 gate and the live step-only deletions under
candidate narrowings of misplaced_prints' stale-repeat identity, with LOCATED_STEP on.

Variants (monkeypatched in-process; the module on disk is not touched):
  head   misplaced_prints as on HEAD
  A      the identity matches only the raw price of bar bj-1 (the last pre-split print)
  B      the identity matches only the last print of each of the MISPLACED_SESSIONS sessions
  A2     A, and the step into the print from the bar before is the split's size (MISPLACED_TOL)
  A0     A, and the closed round trip looked for BEFORE bj only (after bj only the identity deletes)
  R      no identity rule at all (the closed round trip alone): attributes what remains
Read-only on the live cache.  py -3.14 research/cl1549/proto.py --variant A [--seed N] [--live]
"""
from __future__ import annotations
import argparse, bisect, importlib.util, json, math, statistics, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(HERE))
from adaptive_apex.series import split_adjust as sa  # noqa: E402

HEAD_MP = sa.misplaced_prints
TRACE: list = []


def make(variant):
    def mp(dates, px, bj, e):
        if variant == "head":
            out = HEAD_MP(dates, px, bj, e)
        else:
            out = _variant(dates, px, bj, e, variant)
        for j in out:
            TRACE.append({"bar": dates[j], "bj": dates[bj], "e": round(e, 4),
                          "side": "before" if j < bj else "after"})
        return out
    return mp


def _variant(dates, px, bj, e, variant):
    if not 0 < bj < len(px) or e == 0:
        return []
    days = []
    hi = bj
    for k in range(bj, len(dates)):
        day = dates[k][:10]
        if day not in days:
            if len(days) >= sa.MISPLACED_SESSIONS:
                break
            days.append(day)
        hi = k
    out = []
    pre_days = sorted({d[:10] for d in dates[:bj]})[-sa.MISPLACED_SESSIONS:]
    lo_pre = next((k for k in range(bj) if dates[k][:10] in pre_days), bj)
    raw_pre = sorted(math.log(px[k]) - e for k in range(lo_pre, bj) if px[k] > 0)
    level_pre = statistics.median(raw_pre) if raw_pre else None
    if variant == "R":
        cand = []
    elif variant in ("A", "A2", "A0"):
        cand = [math.log(px[bj - 1]) - e] if px[bj - 1] > 0 else []
    else:
        last = {}
        for k in range(lo_pre, bj):
            if px[k] > 0:
                last[dates[k][:10]] = k
        cand = sorted(math.log(px[k]) - e for k in last.values())
    kept_post = [math.log(px[bj])] if px[bj] > 0 else []
    for j in range(bj + 1, hi + 1):
        if not px[j] > 0:
            continue
        lj = math.log(px[j])
        stale = any(abs(c - lj) <= 1e-9 for c in cand)
        if stale and variant == "A2":
            # and a split-size step INTO it from the bar before (within MISPLACED_TOL)
            stale = px[j - 1] > 0 and abs(math.log(px[j] / px[j - 1]) + e) <= sa.MISPLACED_TOL * abs(e)
        if (stale and kept_post and abs(lj - level_pre)
                < abs(lj - statistics.median(kept_post))):
            out.append(j)
        else:
            kept_post.append(lj)
    tol = sa.MISPLACED_TOL * abs(e)
    gone = set(out)
    j = max(1, bj - sa.MATCH_WIN)
    while j <= (hi if variant != "A0" else bj - 1):
        s = e if j < bj else -e
        if (j == bj or j in gone or not (px[j] > 0 and px[j - 1] > 0)
                or abs(math.log(px[j] / px[j - 1]) - s) > tol):
            j += 1
            continue
        t = j + 1
        while (t <= hi and t < len(px) and t != bj and t not in gone
               and px[t] > 0 and abs(math.log(px[t] / px[j])) <= tol):
            t += 1
        closes = (t < len(px) and t not in gone and px[t] > 0
                  and abs(math.log(px[t] / px[t - 1]) + s) <= tol)
        sig = sa.robust_sigma(px, j, dates=dates)
        if closes and sig and abs(e) >= sa.WITNESS_PLACE_K * sig:
            out.extend(range(j, t))
            j = t
        else:
            j += 1
    return sorted(set(out))


def live():
    from adaptive_apex.data_vendors import market_data as md, split_records as sr
    md.CACHE = LIVE / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
    res = {}
    for sym, iv in (("068270.KO", "1h"), ("068270.KO", "15m"), ("CNQ.TO", "15m"),
                    ("VWDRY.US", "1h"), ("VWDRY.US", "15m")):
        safe = sym.replace(".", "_")
        raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv",
                              lambda rr: [(x["date"], float(x["value"])) for x in rr])
        _, recs = sr.records_for(sym)
        w = sr.adjusted_daily_witness(sym, raw)
        n0 = len(TRACE)
        sa.adjust(sym, raw, recs, witness=w, located_step=True)
        res[f"{sym} {iv}"] = TRACE[n0:]
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True, choices=("head", "A", "A2", "A0", "B", "R"))
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--step", default="on")
    a = ap.parse_args(argv)
    sa.misplaced_prints = make(a.variant)
    out = {"variant": a.variant, "step": a.step}
    if a.live:
        out["live"] = live()
    if a.seed:
        spec = importlib.util.spec_from_file_location("g1549", HERE / "scripts" / "mc_f70_data_acts.py")
        g = importlib.util.module_from_spec(spec); sys.modules[spec.name] = g; spec.loader.exec_module(g)
        from adaptive_apex.data_vendors import market_data as md
        md.NON_US_ADJUSTED_DEFAULT = False
        sa.LOCATED_STEP = a.step == "on"
        out["gate"] = {}
        for s in a.seed:
            n0 = len(TRACE)
            r = g.run(s)
            out["gate"][s] = {"ok": r["ok"], "counts": r["counts"], "deleted": len(TRACE) - n0,
                              "deleted_after": sum(1 for t in TRACE[n0:] if t["side"] == "after")}
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
