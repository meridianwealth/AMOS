"""CL-1549 differential: for each step-only deletion (live and planted k=377), which misplaced_prints
rule deleted it (stale-repeat identity or closed round trip), and for the identity rule whether the
matched pre-split raw price is the LAST print of its session (what a stale print is) or any print.
Read-only. argv: none."""
import bisect, json, math, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
from adaptive_apex.series import split_adjust as sa  # noqa: E402
md.CACHE = LIVE / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"

real_mp = sa.misplaced_prints
log = []

def traced(dates, px, bj, e):
    out = real_mp(dates, px, bj, e)
    if not out:
        return out
    pre_days = sorted({d[:10] for d in dates[:bj]})[-sa.MISPLACED_SESSIONS:]
    lo_pre = next((k for k in range(bj) if dates[k][:10] in pre_days), bj)
    raw = {k: math.log(px[k]) - e for k in range(lo_pre, bj) if px[k] > 0}
    last_of_day = {}
    for k in range(lo_pre, bj):
        last_of_day[dates[k][:10]] = k
    for j in out:
        lj = math.log(px[j])
        hits = [k for k, v in raw.items() if abs(v - lj) <= 1e-9]
        log.append({"bar": dates[j], "bj": dates[bj], "e": round(e, 5),
                    "rule": "identity" if hits else "round_trip",
                    "matched": [dates[k] for k in hits],
                    "matched_is_session_last": any(k in last_of_day.values() for k in hits),
                    "sig_at_bar": sa.robust_sigma(px, j, dates=dates),
                    "place_k_sig": None})
    return out

sa.misplaced_prints = traced
for sym, iv in (("068270.KO", "1h"), ("068270.KO", "15m"), ("CNQ.TO", "15m"), ("VWDRY.US", "1h"), ("VWDRY.US", "15m")):
    safe = sym.replace(".", "_")
    raw = md._read_cached(md.CACHE / f"{safe}_{iv}.csv", lambda rr: [(x["date"], float(x["value"])) for x in rr])
    _, recs = sr.records_for(sym)
    w = sr.adjusted_daily_witness(sym, raw)
    n0 = len(log)
    sa.adjust(sym, raw, recs, witness=w, located_step=True)
    for r in log[n0:]:
        r["series"] = f"{sym} {iv}"
# planted k=377, seed 20270303
import importlib.util, random
spec = importlib.util.spec_from_file_location("g", ROOT / "scripts" / "mc_f70_data_acts.py")
g = importlib.util.module_from_spec(spec); sys.modules["g"] = g; spec.loader.exec_module(g)
md.NON_US_ADJUSTED_DEFAULT = False
sa.LOCATED_STEP = True
n0 = len(log)
g.part_s(20270303)
for r in log[n0:]:
    r["series"] = "planted 20270303"
for r in log:
    print(json.dumps(r, default=str))
