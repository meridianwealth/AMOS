"""CL-1114 step-1 measurement: reach of the no-witness noise rule on the LIVE
cache. Read-only. argv[1] = live repo root. Writes JSON to stdout."""
import json, sys, pathlib, collections
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as sa
md.CACHE = root / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"
out = {"files": {}, "tally": collections.Counter(), "records": []}
for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
    safe = sp.name[:-len("_splits.csv")]
    if safe.endswith("_US"):
        continue
    sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
    if not sr.applies_to(sym):
        continue
    st, recs = sr.records_for(sym)
    d = md.CACHE / f"{safe}_daily.csv"
    side = d.with_suffix(".provenance.json")
    fld = None
    if side.exists():
        try: fld = json.loads(side.read_text(encoding="utf-8")).get("field")
        except Exception: fld = "unreadable"
    info = {"records": len(recs), "daily": d.exists(), "daily_field": fld,
            "default": md.default_field(sym)}
    out["tally"][f"daily_field={fld}"] += 1
    for iv in ("1h", "15m"):
        p = md.CACHE / f"{safe}_{iv}.csv"
        if not p.exists() or not recs:
            continue
        rows = md._read_cached(p, lambda rows: [(r["date"], float(r["value"])) for r in rows])
        w = sr.adjusted_daily_witness(sym, rows)
        a = sa.adjust(sym, rows, recs, witness=w)
        for r in a.readings:
            out["records"].append({"sym": sym, "iv": iv, "date": r.effective_date,
                "ratio": r.ratio, "verdict": r.verdict, "by": getattr(r, "by", None),
                "witness": w is not None, "daily_field": fld})
            out["tally"][f"{iv}:{r.verdict}:{getattr(r,'by',None)}:w={w is not None}"] += 1
    if d.exists() and recs and fld == "close":
        rows = md._read_cached(d, lambda rows: [(r["date"], float(r["value"])) for r in rows])
        a = sa.adjust(sym, rows, recs, witness=None)
        for r in a.readings:
            out["records"].append({"sym": sym, "iv": "1d-close", "date": r.effective_date,
                "ratio": r.ratio, "verdict": r.verdict, "by": getattr(r, "by", None)})
            out["tally"][f"1d-close:{r.verdict}"] += 1
    out["files"][sym] = info
out["tally"] = dict(sorted(out["tally"].items()))
print(json.dumps(out, indent=1, default=str))
