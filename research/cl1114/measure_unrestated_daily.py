"""R-CL1114-1 section 22 (a finding outside the row): cached `<sym>_daily.csv` files whose
`adjusted_close` history was NOT restated after a corporate action, read against the same vendor's
`<sym>_ohlcv.csv` `adjusted_close` column. Read-only on the live cache.

A break = consecutive common dates where daily/ohlcv_adj moves by more than BREAK (log), chosen a
priori at 0.04 (above a year of dividend drift between two fetches, below the smallest split ratio
in the records, 1.128 -> 0.12); reported with the split record (if any) on that date.
argv: live cache dir, out json."""
import csv, json, math, sys
from pathlib import Path
BREAK = 0.04
cache = Path(sys.argv[1])
rows, n_pairs = [], 0
for dp in sorted(cache.glob("*_daily.csv")):
    sym = dp.name[:-len("_daily.csv")]
    op = cache / f"{sym}_ohlcv.csv"
    if not op.exists():
        continue
    try:
        d = {r["date"][:10]: float(r["value"]) for r in csv.DictReader(open(dp, encoding="utf-8"))
             if r.get("value")}
        o = {r["date"][:10]: float(r["adjusted_close"]) for r in csv.DictReader(open(op, encoding="utf-8"))
             if r.get("adjusted_close")}
    except (KeyError, ValueError):
        continue
    common = sorted(k for k in set(d) & set(o) if d[k] > 0 and o[k] > 0)
    if len(common) < 2:
        continue
    n_pairs += 1
    splits = {}
    sp = cache / "splits" / f"{sym}_splits.csv"
    if sp.exists():
        splits = {r["date"]: r["split"] for r in csv.DictReader(open(sp, encoding="utf-8"))}
    for a, b in zip(common, common[1:]):
        jump = math.log(d[b] / o[b]) - math.log(d[a] / o[a])
        if abs(jump) > BREAK:
            rows.append({"symbol": sym, "date": b, "log_break": round(jump, 4),
                         "ratio_before": round(d[a] / o[a], 4), "ratio_after": round(d[b] / o[b], 4),
                         "split_record": splits.get(b)})
out = {"pairs_read": n_pairs, "break": BREAK, "breaks": rows,
       "symbols_with_break": sorted({r["symbol"] for r in rows})}
print("pairs", n_pairs, "breaks", len(rows), "symbols", len(out["symbols_with_break"]))
for r in rows[:40]:
    print(r)
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
write_record(json.dumps(out, indent=1) + "\n", sys.argv[2])
