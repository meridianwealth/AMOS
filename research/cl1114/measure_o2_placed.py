"""CL-1114 step 1, O2's placement (A7, 2026-12-11): for every record O2 reads
RAW (measure_options.out.json), apply it at the FIRST bar of D on the series
HEAD serves, then re-read q: the step at D afterwards, and the largest |step|
within +-MATCH_WIN sessions (a second seam would show there). Also the
served series' own log move at that bar before and after. Read-only;
argv[1] = live repo root, argv[2] = measure_options.out.json."""
import json, sys, pathlib, math
root = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as sa
from adaptive_apex.series.seam_repair import apply_at
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
d = json.load(open(sys.argv[2]))
out = []
for r in d["records"]:
    if r.get("O2") != "RAW":
        continue
    sym, iv = r["sym"], r["iv"]
    safe = sym.replace(".", "_")
    raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv",
                          lambda rows: [(x["date"], float(x["value"])) for x in rows])
    _, recs = sr.records_for(sym)
    w = sr.adjusted_daily_witness(sym, raw)
    served = sa.adjust(sym, raw, recs, witness=w).series
    dates = [t for t, _ in served]; px = [p for _, p in served]
    rec = next(x for x in recs if x.effective_date == r["date"])
    j = next(k for k, t in enumerate(dates) if t[:10] == r["D"])
    before_move = math.log(px[j] / px[j - 1])
    px2 = apply_at(px, j, rec.factor)
    after_move = math.log(px2[j] / px2[j - 1])
    last = {}
    for t, p in zip(dates, px2):
        last[t[:10]] = p
    days = sorted(x for x in last if (w.get(x) or 0) > 0)
    q = [math.log(last[x] / w[x]) for x in days]
    i = days.index(r["D"])
    st = q[i] - q[i - 1]
    win = [abs(q[k] - q[k - 1]) for k in range(max(1, i - sa.MATCH_WIN),
                                                 min(len(q), i + sa.MATCH_WIN + 1))]
    out.append({"sym": sym, "iv": iv, "date": r["date"], "e": r["e"],
                "bar": dates[j], "move_before": round(before_move, 5),
                "move_after": round(after_move, 5), "q_step_after": round(st, 5),
                "max_win_after": round(max(win), 5),
                "seam_gone": abs(st) <= sa.WITNESS_TOL * abs(r["e"])})
print(json.dumps({"n": len(out), "seam_gone": sum(o["seam_gone"] for o in out),
                  "rows": out}, indent=1))
