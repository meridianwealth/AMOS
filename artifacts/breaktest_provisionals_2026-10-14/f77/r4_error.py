"""Admitted error: how much does a record measured on a series k days stale differ
from the record measured on fresh data? The record's own statistics, the record's
own membership (the five price-computable hunted families), and the full pool."""
import sys, os, pickle, json, datetime as dt
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research import breadth_admission as ba
HERE = os.path.dirname(os.path.abspath(__file__))
REAL5 = ["breakout", "rsi_reversion", "seasonality", "stretch_reversion", "ts_momentum"]


def stats(pkl, mem):
    d = pickle.load(open(os.path.join(HERE, pkl), "rb"))
    out = {}
    for lab, v in d.items():
        p = ba.prepare({k: s for k, s in v["streams"].items() if (mem is None or k in mem)})
        out[lab] = (ba.effective_rank(p.streams), ba.representative_rank(p.streams), v["through"])
    return out


res = {}
for D, ks in (("2026-10-13", ["2026-10-10", "2026-10-08", "2026-10-06", "2026-10-03", "2026-09-29", "2026-09-13", "2026-09-01"]),
              ("2025-10-13", ["2025-10-06", "2025-09-29", "2025-09-01"]),
              ("2024-10-13", ["2024-10-06"])):
    for mname, mem in (("real5", REAL5), ("full", None)):
        base = stats(f"streams_d_{D}.pkl", mem)
        for c in ks:
            if not os.path.exists(os.path.join(HERE, f"streams_d_{c}.pkl")):
                continue
            k = (dt.date.fromisoformat(D) - dt.date.fromisoformat(c)).days
            st = stats(f"streams_d_{c}.pkl", mem)
            res[f"{D}/{mname}/k={k}"] = {lab: {"dER": round(st[lab][0] - base[lab][0], 4),
                                               "dREP": round(st[lab][1] - base[lab][1], 4),
                                               "stale_through": st[lab][2], "fresh_through": base[lab][2]}
                                         for lab in base}
for k, v in res.items():
    print(k, {lab: (x["dER"], x["dREP"]) for lab, x in v.items()})
json.dump(res, open(os.path.join(HERE, "r4_error.json"), "w"), indent=1)

# CL-259's own cost: the first record's reader (ohlcv frozen 2026-09-01/02) vs the fresh daily file
extra = {}
for mname, mem in (("real5", REAL5), ("full", None)):
    a = stats("streams_2026-10-13.pkl", mem); b = stats("streams_d_2026-10-13.pkl", mem)
    extra[f"CL259/{mname}"] = {lab: {"dER": round(a[lab][0] - b[lab][0], 4), "dREP": round(a[lab][1] - b[lab][1], 4),
                                     "reader_through": a[lab][2]} for lab in a}
    if os.path.exists(os.path.join(HERE, "streams_d_2025-10-13.pkl")):
        c = stats("streams_d_2025-10-13.pkl", mem)
        extra[f"year/{mname}"] = {lab: {"dER": round(c[lab][0] - b[lab][0], 4), "dREP": round(c[lab][1] - b[lab][1], 4)} for lab in b}
for k, v in extra.items():
    print(k, {lab: (x["dER"], x["dREP"]) for lab, x in v.items()})
res.update(extra)
json.dump(res, open(os.path.join(HERE, "r4_error.json"), "w"), indent=1)
