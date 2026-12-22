"""CL-1508 measurement (session A15, 2026-12-22): is a late event dated BEFORE
the overlap present in the live point-in-time breadth store? For each held
name, re-ask the vendor for the first OVERLAP_DAYS of the held history (the
HEAD) and the last OVERLAP_DAYS (the overlap the producer already compares),
and compare each with the held closes. A name whose head differs while its
overlap does not is an instance of CL-1508 (or vendor noise: the ratio
served/held over the head window says which: one constant ratio is a re-base).
Read-only on the store; one vendor call pair per name.
Usage: py -3.14 measure_head.py LIVE_ROOT [LIMIT]"""
import json, os, sys
from datetime import date, timedelta
sys.path.insert(0, os.getcwd())
from adaptive_apex.data_vendors import breadth_pit_feed as bp

root = sys.argv[1]
limit = int(sys.argv[2]) if len(sys.argv) > 2 else None
folder = bp.live_dir(root)
names = sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".json") and not f.startswith("_"))
adapter = bp._eodhd() if hasattr(bp, "_eodhd") else None
if adapter is None:
    from adaptive_apex.data_vendors.aux_feeds import _eodhd
    adapter = _eodhd()
out = []
for i, n in enumerate(names[:limit] if limit else names):
    with open(os.path.join(folder, n + ".json"), encoding="utf-8") as fh:
        held = json.load(fh)
    if not held:
        continue
    ticker = n.replace("_", ".")
    first, last = min(held), max(held)
    row = {"name": n, "first": first, "last": last, "bars": len(held)}
    try:
        h = bp._ask(adapter, ticker, date.fromisoformat(first), date.fromisoformat(first) + timedelta(days=bp.OVERLAP_DAYS))
        o = bp._ask(adapter, ticker, date.fromisoformat(last) - timedelta(days=bp.OVERLAP_DAYS), date.fromisoformat(last))
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {str(exc)[:80]}"
        out.append(row); continue
    hb = sorted(d for d in h if d in held); ob = sorted(d for d in o if d in held)
    row["head_compared"] = len(hb); row["head_differs"] = [d for d in hb if h[d] != held[d]]
    row["head_ratios"] = sorted({round(h[d] / held[d], 6) for d in hb if held[d]})
    row["overlap_compared"] = len(ob); row["overlap_differs"] = [d for d in ob if o[d] != held[d]]
    out.append(row)
    print(json.dumps(row), flush=True)
s = [r for r in out if "error" not in r]
late = [r for r in s if r["head_differs"] and not r["overlap_differs"]]
print("SUMMARY", json.dumps({"names": len(out), "errors": len(out) - len(s),
      "head_differs": sum(1 for r in s if r["head_differs"]),
      "overlap_differs": sum(1 for r in s if r["overlap_differs"]),
      "head_only (CL-1508 instances or noise)": len(late),
      "late_sample": [(r["name"], r["head_ratios"]) for r in late[:20]]}))
