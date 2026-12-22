"""CL-1549 store leg, all live intraday series with split records and a witness (as
research/cl1522/measure_live_drops.py walks them), LOCATED_STEP on:
 (1) bars deleted by misplaced_prints as on HEAD and under variant A (research/cl1549/proto.py);
 (2) for each record, whether witness_step's round-5d stale-close skip fires on the record's
     session D or D-1 under its rule as built (a trailing print equal to ANY price of the session
     before) and under the narrow rule (equal to the session before's LAST print).
Read-only on the live cache. argv: out json."""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "cl1549"))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
from adaptive_apex.series import split_adjust as sa  # noqa: E402
import proto  # noqa: E402
md.CACHE = LIVE / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"


def stale_days(dates, px, narrow):
    by_day = {}
    for d, p in zip(dates, px):
        by_day.setdefault(d[:10], []).append(p)
    out, prev = set(), []
    for d in sorted(by_day):
        v = by_day[d]
        ref = prev[-1:] if narrow else prev
        if len(v) > 1 and any(abs(v[-1] - x) <= 1e-9 * abs(x) for x in ref):
            out.add(d)
        prev = v
    return out


n = 0
dele = {"head": {}, "A": {}}
skip = {"any": 0, "narrow": 0, "records": 0}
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
        for v in ("head", "A"):
            sa.misplaced_prints = proto.make(v)
            n0 = len(proto.TRACE)
            sa.adjust(sym, raw, recs, witness=w, located_step=True)
            if len(proto.TRACE) > n0:
                dele[v][f"{sym} {iv}"] = proto.TRACE[n0:]
        dates = [d for d, _ in raw]; px = [x for _, x in raw]
        days = sorted({d[:10] for d in dates})
        s_any, s_nar = stale_days(dates, px, False), stale_days(dates, px, True)
        for r in recs:
            i = next((k for k, d in enumerate(days) if d >= r.effective_date), None)
            if i is None or i < 1:
                continue
            skip["records"] += 1
            skip["any"] += bool({days[i], days[i - 1]} & s_any)
            skip["narrow"] += bool({days[i], days[i - 1]} & s_nar)
out = {"series": n, "deleted": {v: {k: len(x) for k, x in d.items()} for v, d in dele.items()},
       "detail": dele, "witness_step_skip": skip}
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
write_record(json.dumps(out, indent=1, default=str) + "\n", sys.argv[1])
print(json.dumps({k: v for k, v in out.items() if k != "detail"}))
