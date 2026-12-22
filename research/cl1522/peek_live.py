"""CL-1522 step 1: the raw prices around each step-only live deletion (read-only). argv: sym iv from to."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
md.CACHE = LIVE / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
sym, iv, lo, hi = sys.argv[1:5]
safe = sym.replace(".", "_")
raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv", lambda rr: [(x["date"], float(x["value"])) for x in rr])
_, recs = sr.records_for(sym)
print([(r.effective_date, r.factor) for r in recs])
for d, p in raw:
    if lo <= d <= hi:
        print(d, p)
