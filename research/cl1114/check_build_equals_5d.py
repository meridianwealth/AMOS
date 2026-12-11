"""R-CL1114-1 build check: `series/split_adjust.adjust(..., located_step=True)` as built equals round 5d
(research/cl1114/o5d_candidate_split_adjust.py, the module gates 4-6 scored) on every live intraday
series with records and a witness, readings AND served series; and the default (switch off) equals
HEAD's readings at the commit given. Read-only on the live cache.
argv: HEAD commit to compare the default with, out json."""
import importlib.util, json, subprocess, sys, types
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
from adaptive_apex.series import split_adjust as BUILT  # noqa: E402
md.CACHE = LIVE / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"
spec = importlib.util.spec_from_file_location("o5d", ROOT / "research/cl1114/o5d_candidate_split_adjust.py")
O5D = importlib.util.module_from_spec(spec); sys.modules["o5d"] = O5D; spec.loader.exec_module(O5D)
src = subprocess.run(["git", "-C", str(ROOT), "show", f"{sys.argv[1]}:adaptive_apex/series/split_adjust.py"],
                     capture_output=True, text=True, check=True, encoding="utf-8").stdout
HEAD = types.ModuleType("split_adjust_head"); sys.modules[HEAD.__name__] = HEAD
exec(compile(src, "split_adjust_head.py", "exec"), HEAD.__dict__)


def key(a):
    return ([(r.effective_date, r.verdict, r.by, r.bar, tuple(r.dropped or ())) for r in a.readings], a.series)


n = on_diff = off_diff = 0
diffs = []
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
        if key(BUILT.adjust(sym, raw, recs, witness=w, located_step=True)) != key(O5D.adjust(sym, raw, recs, witness=w)):
            on_diff += 1; diffs.append([sym, iv, "on"])
        if key(BUILT.adjust(sym, raw, recs, witness=w)) != key(HEAD.adjust(sym, raw, recs, witness=w)):
            off_diff += 1; diffs.append([sym, iv, "off"])
out = {"series": n, "on_differs_from_5d": on_diff, "off_differs_from_head": off_diff, "diffs": diffs[:20],
       "head": sys.argv[1]}
print(json.dumps(out))
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
write_record(json.dumps(out, indent=1) + "\n", sys.argv[2])
