"""CL-1114 step 1 for the refinement section 11 adds (A7, 2026-12-11): O2''
= O2 consulted on DISAGREES too, and guarded by the STEP itself: no step-apply
on a series where any record with |e| >= WITNESS_MIN_LOG reads ADJUSTED by
`witness_step`. split_adjust as at the prereg ca64c03e and witness_step from
the committed gate 3844c205 (imported, not re-derived). Read-only on the live
cache; argv[1] = live repo root."""
import json, math, sys, pathlib
from dataclasses import replace
root = pathlib.Path(sys.argv[1])
here = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "scripts"))
import mc_r_cl1114_1_located_witness as g
SA = g.load_shipped()
from adaptive_apex.data_vendors import market_data as md, split_records as sr
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
CONSULT = (SA.UNDISCRIMINATED, SA.NOT_THE_RATIO, SA.DISAGREES)
out = {"guarded_series": [], "rows": []}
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
        raw = md._read_cached(p, lambda rr: [(x["date"], float(x["value"])) for x in rr])
        w = sr.adjusted_daily_witness(sym, raw)
        if not raw or not w:
            continue
        head = SA.adjust(sym, raw, recs, witness=w)
        dates = [t for t, _ in raw]; px = [v for _, v in raw]
        guard = [r.effective_date for r in recs
                 if abs(math.log(r.factor)) >= SA.WITNESS_MIN_LOG
                 and g.witness_step(dates, px, w, r.effective_date, math.log(r.factor))[0] == "ADJUSTED"]
        if guard:
            out["guarded_series"].append([sym, iv, guard])
        for hr in head.readings:
            if hr.verdict not in CONSULT:
                continue
            rec = next(x for x in recs if x.effective_date == hr.effective_date)
            v, j = g.witness_step(dates, px, w, rec.effective_date, math.log(rec.factor))
            out["rows"].append([sym, iv, hr.effective_date, round(1 / rec.factor, 4), hr.verdict, v,
                                bool(guard)])
print(json.dumps(out, indent=1))
