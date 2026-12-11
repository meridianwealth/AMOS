"""CL-1114 step 1 (A7, 2026-12-11): every candidate option broken ALONE on the
live cache. Read-only; argv[1] = live repo root. Writes JSON to stdout.

For every intraday series (1h, 15m; .US and non-US) with split records and an
adjusted-daily witness, every record in span is read four ways:

  O0  HEAD (`split_adjust.adjust` as it stands).
  O1  HEAD with WITNESS_MIN_LOG = 0 (the witness consulted for every record,
      nothing else changed).
  O2  the LOCATED step: q_d = log(last bar of day d / witness close d); the
      step at D (first witnessed session >= the record date). Reads RAW when
      |step - e| <= WITNESS_TOL*|e|, |step| >= WITNESS_PLACE_K * robust sd of
      the SIGMA_BARS prior steps, and D's |step| is the largest within
      +-MATCH_WIN sessions; ADJUSTED when |step| <= WITNESS_TOL*|e|; else
      undecided. Consulted only where O0 leaves the record raw
      (UNDISCRIMINATED or NOT_THE_RATIO).
  O3  cut: the bars a series would lose if served only after its latest
      record O0 leaves undecided.

Also the q-steps on NON-record days that stand WITNESS_PLACE_K sd (what an O2
reading could confuse a record with: dividends, glitches), their sizes."""
import json, sys, pathlib, math, statistics
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as sa
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"

RAW_SET = (sa.UNDISCRIMINATED, sa.NOT_THE_RATIO)


def located(days, q, eff, e):
    i = next((k for k, d in enumerate(days) if d >= eff), None)
    if i is None or i < sa.MIN_RETURNS + 1:
        return None
    steps = [q[k] - q[k - 1] for k in range(max(1, i - sa.SIGMA_BARS), i)]
    m = statistics.median(steps)
    sd = 1.4826 * statistics.median(abs(s - m) for s in steps)
    st = q[i] - q[i - 1]
    win = [abs(q[k] - q[k - 1]) for k in range(max(1, i - sa.MATCH_WIN),
                                                 min(len(q), i + sa.MATCH_WIN + 1)) if k != i]
    dominant = not win or abs(st) > max(win)
    if (abs(st - e) <= sa.WITNESS_TOL * abs(e)
            and abs(st) >= sa.WITNESS_PLACE_K * sd and dominant):
        v = "RAW"
    elif abs(st) <= sa.WITNESS_TOL * abs(e):
        v = "ADJUSTED"
    else:
        v = "UNDECIDED"
    return {"D": days[i], "step": round(st, 5), "sd": round(sd, 6),
            "dominant": dominant, "max_win": round(max(win), 5) if win else None,
            "O2": v}


out = {"records": [], "nonrecord_big_steps": [], "series": []}
for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
    safe = sp.name[:-len("_splits.csv")]
    sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
    if not sr.applies_to(sym):
        continue
    _, recs = sr.records_for(sym)
    if not recs:
        continue
    for iv in ("1h", "15m"):
        p = md.CACHE / f"{safe}_{iv}.csv"
        if not p.exists():
            continue
        raw = md._read_cached(p, lambda rows: [(x["date"], float(x["value"])) for x in rows])
        if not raw:
            continue
        w = sr.adjusted_daily_witness(sym, raw)
        if not w:
            out["series"].append({"sym": sym, "iv": iv, "witness": False})
            continue
        a0 = sa.adjust(sym, raw, recs, witness=w)
        keep = sa.WITNESS_MIN_LOG
        sa.WITNESS_MIN_LOG = 0.0
        try:
            a1 = sa.adjust(sym, raw, recs, witness=w)
        finally:
            sa.WITNESS_MIN_LOG = keep
        v1 = {r.effective_date: (r.verdict, r.by) for r in a1.readings}
        last = {}
        for t, v in raw:
            last[str(t)[:10]] = v
        days = sorted(d for d in last if (w.get(d) or 0) > 0 and last[d] > 0)
        q = [math.log(last[d] / w[d]) for d in days]
        rec_days = set()
        undecided_last = None
        for r in a0.readings:
            if r.verdict == sa.OUTSIDE:
                continue
            rec = next(x for x in recs if x.effective_date == r.effective_date)
            e = math.log(rec.factor)
            row = {"sym": sym, "iv": iv, "date": r.effective_date,
                   "ratio": round(r.ratio, 4), "e": round(e, 4),
                   "O0": [r.verdict, r.by], "O1": list(v1.get(r.effective_date, ("?", None)))}
            loc = located(days, q, r.effective_date, e)
            if loc:
                rec_days.add(loc["D"])
                row.update(loc)
                if r.verdict not in RAW_SET:
                    row["O2"] = "not consulted"
            if r.verdict in RAW_SET:
                undecided_last = max(undecided_last or "", r.effective_date)
            out["records"].append(row)
        lost = sum(1 for t, _ in raw if undecided_last and str(t)[:10] < undecided_last)
        out["series"].append({"sym": sym, "iv": iv, "witness": True, "bars": len(raw),
                              "O3_bars_lost": lost, "O3_cut_at": undecided_last})
        for k in range(sa.MIN_RETURNS + 1, len(q)):
            if days[k] in rec_days:
                continue
            steps = [q[j] - q[j - 1] for j in range(max(1, k - sa.SIGMA_BARS), k)]
            m = statistics.median(steps)
            sd = 1.4826 * statistics.median(abs(s - m) for s in steps)
            st = q[k] - q[k - 1]
            if abs(st) >= 0.01 and abs(st) >= sa.WITNESS_PLACE_K * sd:
                out["nonrecord_big_steps"].append(
                    {"sym": sym, "iv": iv, "D": days[k], "step": round(st, 5),
                     "sd": round(sd, 6)})
print(json.dumps(out, indent=1))
