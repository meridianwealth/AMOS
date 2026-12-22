"""CL-1171 step 1 measurement: each T1/T2 strategy's paper fill count against
the trade rate its family plan states (t2_status sesoi.N, round trips a year),
over the paper span read from data/forward/telemetry.jsonl. Read-only; argv[1]
is the live root. Prints JSON. Expected fills over the span = 2 * N * years
(a round trip is two fills); the Poisson 99% interval is taken from the
expected count (chosen a priori for this census, not proposed as a threshold)."""
import collections, datetime as dt, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.runtime import durable_replace as dr

root = sys.argv[1]
st = json.loads(dr.read_shared_text(os.path.join(root, "data", "tester", "t2_status.json")))
as_of = st["as_of"]
first = {}
for line in dr.read_shared_text(os.path.join(root, "data", "forward", "telemetry.jsonl")).splitlines():
    try:
        r = json.loads(line)
    except ValueError:
        continue
    sid = r.get("strategy_id")
    ts = str(r.get("date") or r.get("ts") or r.get("bar") or r.get("on") or r.get("decided_on") or "")[:10]
    if sid and len(ts) == 10 and ts[:2] == "20":
        first[sid] = min(first.get(sid, ts), ts)

def pois_cdf(k, lam):
    s, t = 0.0, math.exp(-lam)
    for i in range(k + 1):
        s += t; t *= lam / (i + 1)
    return s

rows = []
for sid, v in sorted(st["status"].items()):
    ses = v.get("sesoi") or {}
    N = ses.get("N"); n = v.get("n_fills")
    f = first.get(sid)
    if not (N and n is not None and f):
        rows.append({"sid": sid, "state": v.get("state"), "skip": f"N={N} n={n} first={f}"}); continue
    yrs = max((dt.date.fromisoformat(as_of) - dt.date.fromisoformat(f)).days, 1) / 365.25
    lam = 2 * N * yrs
    lo = pois_cdf(n, lam)                      # P(X <= n)
    hi = 1 - (pois_cdf(n - 1, lam) if n else 0.0)   # P(X >= n)
    rows.append({"sid": sid, "state": v.get("state"), "family": ses.get("family"), "N_rt_per_yr": N,
                 "first": f, "years": round(yrs, 3), "fills": n, "expected_fills": round(lam, 2),
                 "fills_per_yr": round(n / yrs, 2), "ratio": round(n / lam, 2) if lam else None,
                 "p_low": round(lo, 5), "p_high": round(hi, 5),
                 "outside_99": lo < 0.005 or hi < 0.005})
ok = [r for r in rows if "skip" not in r]
print(json.dumps({"as_of": as_of, "n": len(rows), "measured": len(ok),
                  "outside_99": [r["sid"] for r in ok if r["outside_99"]],
                  "meets_current_b": sum(1 for r in ok if r["fills"] >= 1),
                  "rows": rows}, indent=1))
