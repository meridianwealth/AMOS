"""CL-1346 measurement leg, step 1: the population.

Reads a COPY of data/loop_state/bg_failures.jsonl (research/cl1346_runs/store/),
selects judged rows with judged_on >= 2026-11-16 that carry door_p, and reports
counts and the distribution of the stored door moments (n, skew, kurtosis,
door_p). The stored door moments: n = sample_reading.observations; the
holdout moments (performance.holdout) are the door's moments only where
oos_bars == 0; for rows with walk-forward bars the door series' own skew and
kurtosis are not stored, so they are reported for the holdout only and
labelled so. Also re-derives door_p from 1 - PSR(sharpe_per_bar, n, skew, kurt)
with the holdout moments on oos_bars == 0 rows as a consistency check.
Writes population.json (the row keys used downstream). No randomness; no seed.
"""
import hashlib
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from adaptive_apex.research.batch_control import door_p as door_p_fn  # noqa

STORE = HERE / "store" / "bg_failures.jsonl"
raw = STORE.read_bytes()
print("store", STORE.name, "bytes", len(raw), "sha256", hashlib.sha256(raw).hexdigest())
rows = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
print("rows in store", len(rows))
with_dp = [r for r in rows if r.get("door_p") is not None]
print("rows carrying door_p (any date)", len(with_dp))
pop = [r for r in with_dp if str(r.get("judged_on") or "")[:10] >= "2026-11-16"]
print("population judged_on >= 2026-11-16 with door_p", len(pop))
print("rows with judged_on >= 2026-11-16 (any door_p)",
      sum(1 for r in rows if str(r.get("judged_on") or "")[:10] >= "2026-11-16"))
print("judged_on range", min(r["judged_on"] for r in pop), max(r["judged_on"] for r in pop))
print("pending store: data/loop_state/bg_pending.jsonl absent in live tree at read (ls)")


def q(xs, ps=(0, .01, .05, .1, .25, .5, .75, .9, .95, .99, 1)):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "none"
    out = []
    for p in ps:
        i = min(len(xs) - 1, max(0, int(round(p * (len(xs) - 1)))))
        out.append(f"q{p:g}={xs[i]:.4g}")
    return " ".join(out)


def grp(r):
    return "daily" if r["interval"] == "1d" else "intraday"


out = []
for g in ("daily", "intraday", "all"):
    sel = [r for r in pop if g == "all" or grp(r) == g]
    n = [r["sample_reading"]["observations"] for r in sel]
    dp = [r["door_p"] for r in sel]
    hk = [r["performance"]["holdout"]["kurtosis"] for r in sel]
    print(" rows with holdout kurtosis None:", sum(1 for k in hk if k is None))
    hs = [r["performance"]["holdout"]["skewness"] for r in sel]
    oos = [r["sample_reading"].get("oos_bars", 0) for r in sel]
    print(f"\n== {g}: rows {len(sel)}")
    print(" n (door observations):", q(n))
    print(" oos_bars:", q(oos), " rows with oos_bars>0:", sum(1 for o in oos if o > 0))
    print(" holdout skew:", q(hs))
    print(" holdout raw kurtosis:", q(hk))
    print(" holdout kurt>10/20/50/100:", [sum(1 for k in hk if k is not None and k > K) for K in (10, 20, 50, 100)])
    print(" door_p:", q(dp))
    print(" door_p <= 1e-2/1e-3/1e-4/2e-5:", [sum(1 for p in dp if p <= a) for a in (1e-2, 1e-3, 1e-4, 2e-5)])
    print(" min door_p", min(dp))

# consistency on holdout-only rows
chk = []
for r in pop:
    sr = r["sample_reading"]
    if sr.get("oos_bars", 0) == 0:
        h = r["performance"]["holdout"]
        if h.get("kurtosis") is None:
            continue
        p = door_p_fn(sharpe=sr["sharpe_per_bar"], observations=sr["observations"],
                      skewness=h["skewness"], kurtosis=h["kurtosis"])
        chk.append(abs((p or 0) - r["door_p"]))
print("\nholdout-only rows:", len(chk), "max |door_p rederived - stored| with performance.holdout moments:",
      max(chk) if chk else None)

for r in pop:
    out.append({"strategy_id": r.get("strategy_id"), "batch_id": r.get("batch_id"),
                "instrument": r["instrument"], "interval": r["interval"],
                "family": r["family"], "judged_on": r["judged_on"], "run_on": r["run_on"],
                "door_p": r["door_p"], "observations": r["sample_reading"]["observations"],
                "oos_bars": r["sample_reading"].get("oos_bars", 0),
                "holdout_bars": r["sample_reading"].get("holdout_bars"),
                "sharpe_per_bar": r["sample_reading"].get("sharpe_per_bar"),
                "purge": r["sample_reading"].get("purge"),
                "embargo": r["sample_reading"].get("embargo"),
                "steps": r["sample_reading"].get("steps"),
                "folds": r["sample_reading"].get("folds"),
                "holdout": r["performance"]["holdout"],
                "development": r["performance"].get("development"),
                "judged_object": r["judged_object"],
                "inputs_labels": (r.get("inputs") or {}).get("labels"),
                "inputs_cost": (r.get("inputs") or {}).get("cost"),
                "candidate": (r.get("inputs") or {}).get("candidate"),
                "data": r.get("data"),
                "fill_convention": r.get("fill_convention")})
(HERE / "population.json").write_text(json.dumps(out), encoding="utf-8")
print("wrote population.json", len(out))
