"""R-CL1086-2 step 1: what (d)'s live pools hold, read-only over the live tree's
data/tester/t2_status.json. Prints each pool's rebuilt values (each member's own
fills: mean_bps x n, exact where n == 1), each member's (d) limit and (c) contain
limit, and the regime K7's rule reads. No clock, no randomness."""
import json, math, statistics, sys
from collections import defaultdict
sys.path.insert(0, ".")
from adaptive_apex.testing.containment import FLOOR_N, uniform_half_width

STATUS = sys.argv[1]
d = json.load(open(STATUS, encoding="utf-8"))
print("as_of", d["as_of"])
pools = defaultdict(list)
for sid, r in sorted(d["status"].items()):
    p = r.get("pool") or {}
    own = p.get("own") or {}
    if not p.get("pool_key"):
        continue
    u = own.get("units") or {}
    pools[tuple(p["pool_key"])].append(dict(
        sid=sid, n=own.get("n"), mean=own.get("mean_bps"), var=own.get("var_bps2"),
        rt_dial=u.get("round_trip_dial_bps"), contain=u.get("contain_limit_bps"),
        pooled_n=p.get("pooled_n")))
for key, ms in sorted(pools.items()):
    vals = [m["mean"] for m in ms for _ in range(int(m["n"] or 0))] if all((m["n"] or 0) <= 1 or m["var"] == 0 for m in ms) else None
    print("\nPOOL", key, "members", len(ms), "pooled_n", ms[0]["pooled_n"])
    if vals is None:
        print("  values not rebuildable exactly (a member with n>1 and var>0)"); continue
    n = len(vals)
    if n < 2:
        print("  n", n, "values", vals); continue
    sd = statistics.stdev(vals)
    print(f"  n {n} min {min(vals):.3f} max {max(vals):.3f} mean {statistics.mean(vals):.3f} sd {sd:.3f}")
    print("  values", [round(v, 3) for v in vals])
    cl = [m["contain"] for m in ms if m["contain"]]
    lims = sorted(0.25 * m["rt_dial"] for m in ms if m["rt_dial"])
    print(f"  (c) contain limits min {min(cl):.3f} max {max(cl):.3f}")
    print(f"  (d) limits min {lims[0]:.3f} median {lims[len(lims)//2]:.3f} max {lims[-1]:.3f}")
    if n >= FLOOR_N:
        w30 = uniform_half_width(sd * sd, FLOOR_N); wn = uniform_half_width(sd * sd, n)
        reg = {"floor": sum(l >= w30 for l in lims), "width": sum(l < w30 for l in lims)}
        print(f"  plug-in width at 30 {w30:.3f}, at n {wn:.3f}; regime per member {reg}; (d) met (plug-in) {sum(l >= wn for l in lims)}")

# --- per-venue model maxima (option Ra) and the option widths on the one width-regime pool
venue_max = defaultdict(float)
for sid, r in d["status"].items():
    p = r.get("pool") or {}
    u = ((p.get("own") or {}).get("units") or {})
    if p.get("pool_key") and u.get("contain_limit_bps"):
        venue_max[p["pool_key"][1]] = max(venue_max[p["pool_key"][1]], u["contain_limit_bps"])
print("\nRa per-venue max (c) contain limit:", dict(venue_max))
