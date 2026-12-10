"""CL-1114: for each in-span record NOT applied on a non-US intraday series,
is the jump SERVED? The served series' last bar per day against the vendor's
adjusted daily close (the witness): median log ratio over 5 days before the
record date vs 5 days after (2 skipped each side). shift ~ log(ratio) means
the raw split jump is in what a reader gets. Read-only; argv[1] = live root."""
import json, sys, pathlib, math, statistics
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as sa
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
reach = json.load(open(pathlib.Path(__file__).with_name("measure_reach.out.json")))
rows_out = []
for r in reach["records"]:
    if r["iv"] not in ("1h", "15m") or r["verdict"] in ("APPLIED", "OUTSIDE_SPAN"):
        continue
    sym, iv = r["sym"], r["iv"]
    safe = sym.replace(".", "_")
    raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv",
                          lambda rows: [(x["date"], float(x["value"])) for x in rows])
    _, recs = sr.records_for(sym)
    w = sr.adjusted_daily_witness(sym, raw)
    served = sa.adjust(sym, raw, recs, witness=w).series
    last = {}
    for t, v in served:
        last[str(t)[:10]] = v
    days = sorted(d for d in last if d in w)
    i = next((k for k, d in enumerate(days) if d >= r["date"]), None)
    if i is None:
        continue
    before = days[max(0, i - 7): max(0, i - 2)]
    after = days[i + 2: i + 7]
    f = lambda ds: statistics.median(math.log(last[d] / w[d]) for d in ds) if ds else None
    b, a = f(before), f(after)
    shift = None if b is None or a is None else a - b
    rows_out.append({"sym": sym, "iv": iv, "date": r["date"], "ratio": r["ratio"],
                     "verdict": r["verdict"], "log_ratio": round(-math.log(r["ratio"]), 4),
                     "served_shift": None if shift is None else round(shift, 4)})
print(json.dumps(rows_out, indent=1))
