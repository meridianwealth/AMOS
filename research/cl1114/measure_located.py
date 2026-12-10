"""CL-1114 step-1 feasibility: on every non-US AND .US intraday series with a
record below WITNESS_MIN_LOG (|log factor| < 0.1) in span, the per-day ratio
q_d = log(last bar of day d / witness close d): the step at the record's
first witnessed session D (q_D - q_prev), the robust sd of the SIGMA_BARS
daily q steps before D, and the largest other |step| within +-5 sessions.
Read-only; argv[1] = live root, argv[2] = 'nonus' or 'us'."""
import json, sys, pathlib, math, statistics
root = pathlib.Path(sys.argv[1]); which = sys.argv[2]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as sa
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
out = []
for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
    safe = sp.name[:-len("_splits.csv")]
    us = safe.endswith("_US")
    if (which == "us") != us:
        continue
    sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
    if not sr.applies_to(sym):
        continue
    _, recs = sr.records_for(sym)
    small = [r for r in recs if abs(math.log(r.factor)) < sa.WITNESS_MIN_LOG]
    if not small:
        continue
    for iv in ("1h",):
        p = md.CACHE / f"{safe}_{iv}.csv"
        if not p.exists():
            continue
        raw = md._read_cached(p, lambda rows: [(x["date"], float(x["value"])) for x in rows])
        w = sr.adjusted_daily_witness(sym, raw)
        if not w:
            continue
        a = sa.adjust(sym, raw, recs, witness=w)
        verdict = {rd.effective_date: (rd.verdict, rd.by) for rd in a.readings}
        last = {}
        for t, v in raw:
            last[str(t)[:10]] = v
        days = sorted(d for d in last if (w.get(d) or 0) > 0 and last[d] > 0)
        q = [math.log(last[d] / w[d]) for d in days]
        for r in small:
            i = next((k for k, d in enumerate(days) if d >= r.effective_date), None)
            if i is None or i < 12:
                continue
            steps = [q[k] - q[k - 1] for k in range(max(1, i - sa.SIGMA_BARS), i)]
            m = statistics.median(steps)
            sd = 1.4826 * statistics.median(abs(s - m) for s in steps)
            e = math.log(r.factor)
            st = q[i] - q[i - 1]
            others = [abs(q[k] - q[k - 1]) for k in range(max(1, i - 5), min(len(q), i + 6)) if k != i]
            out.append({"sym": sym, "date": r.effective_date, "D": days[i], "e": round(e, 4),
                        "step": round(st, 4), "sd": round(sd, 5),
                        "e_over_sd": round(abs(e) / sd, 1) if sd else None,
                        "max_other": round(max(others), 4) if others else None,
                        "head": verdict.get(r.effective_date)})
print(json.dumps(out, indent=1))
