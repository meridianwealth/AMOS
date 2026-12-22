"""CL-1522 step 1, the store leg: on every live intraday series with split records and a witness,
the bars split_adjust.adjust deletes (`RecordReading.dropped`) with the step off and on, and whether
the served series' missing bars (up to its last served bar) equal the declared deletions. Read-only
on the live cache. argv: out json."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
from adaptive_apex.series import split_adjust as sa  # noqa: E402
md.CACHE = LIVE / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"
n = 0
rows = []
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
        n += 1
        for step in (False, True):
            a = sa.adjust(sym, raw, recs, witness=w, located_step=step)
            dec = sorted(x for r in a.readings for x in r.dropped)
            served = {d for d, _ in a.series}
            last = a.series[-1][0] if a.series else None
            missing = sorted(d for d, _ in raw if d not in served and last is not None and d <= last)
            if dec or missing:
                rows.append({"sym": sym, "iv": iv, "step": step, "declared": dec, "missing": missing,
                             "agree": dec == missing,
                             "readings": [[r.effective_date, r.verdict, r.by, r.bar, list(r.dropped)]
                                          for r in a.readings if r.dropped]})
out = {"series": n, "rows": rows,
       "step_off_with_drop": sum(1 for r in rows if not r["step"]),
       "step_on_with_drop": sum(1 for r in rows if r["step"]),
       "missing_ne_declared": sum(1 for r in rows if not r["agree"])}
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
write_record(json.dumps(out, indent=1) + "\n", sys.argv[1])
print(json.dumps({k: v for k, v in out.items() if k != "rows"}))
for r in rows:
    print(r["sym"], r["iv"], "on" if r["step"] else "off", r["agree"], r["readings"])
