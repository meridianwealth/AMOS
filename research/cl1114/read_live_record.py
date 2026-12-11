"""R-CL1114-1: one live record read bar by bar under HEAD and a candidate (read-only on the live
cache). argv: candidate path, symbol, interval, effective date."""
import importlib.util, math, sys
ROOT = r"C:\dev\AdaptiveApex\wt-A7"
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
sys.path.insert(0, ROOT)
from pathlib import Path
from adaptive_apex.data_vendors import market_data as md, split_records as sr
from adaptive_apex.series import split_adjust as HEAD
md.CACHE = Path(LIVE) / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"
spec = importlib.util.spec_from_file_location("cand", sys.argv[1])
C = importlib.util.module_from_spec(spec); sys.modules["cand"] = C; spec.loader.exec_module(C)
sym, iv, eff = sys.argv[2], sys.argv[3], sys.argv[4]
safe = sym.replace(".", "_")
raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv", lambda rr: [(x["date"], float(x["value"])) for x in rr])
w = sr.adjusted_daily_witness(sym, raw)
_, recs = sr.records_for(sym)
rec = next(r for r in recs if r.effective_date == eff)
print("record", rec.effective_date, "factor", rec.factor, "e", round(math.log(rec.factor), 5))
for name, mod in (("HEAD", HEAD), ("cand", C)):
    a = mod.adjust(sym, raw, recs, witness=w)
    r = next(x for x in a.readings if x.effective_date == eff)
    print(name, r.verdict, r.by, r.bar, "dropped", getattr(r, "dropped", ()))
days = sorted({t[:10] for t, _ in raw})
i = next(k for k, d in enumerate(days) if d >= eff)
for d in days[max(0, i - 3): i + 3]:
    bars = [(t[11:16], round(p, 4)) for t, p in raw if t[:10] == d]
    q = math.log(bars[-1][1] / w[d]) if d in w else None
    print(d, "wit", w.get(d), "q_last", None if q is None else round(q, 5), bars)
