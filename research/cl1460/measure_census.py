r"""CL-1460 measurement and simulation leg (F10, session A10, 2026-12-21).

R24 = 20261221 (fixed seed); a fresh seed is passed with --seed.

1. The census on the LIVE store, read-only, split at release r20261207-0ba5bb7.
2. NULL: 400 worlds in which every live resolved row keeps its own (n, k) and
   its reads are drawn from the EXACT null (iid uniform on [0, k], conditioned
   on min 0 and max k; for n = 3 the third value is an end with probability
   1/(2k) each and each interior value 1/k). The census must refuse at about
   alpha or less.
3. POWER: 400 excursion worlds (floor point mass, a read widens with
   probability q by a Pareto(1.2) number of ticks) at the live row count; the
   census must read REFUTED, while the old endpoint proxy fires.
Usage: py -3.14 research/cl1460/measure_census.py --store <path> [--seed N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
from adaptive_apex.execution import per_instrument_cost as pic  # noqa: E402

R24 = 20261221
NEW = "r20261207-0ba5bb7"


def _row(ticks):
    return {"quoted_spread_bps_samples": [float(t) for t in ticks],
            "quoted_spread_tick_samples": list(ticks)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--seed", type=int, default=R24)
    ap.add_argument("--worlds", type=int, default=400)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.store, encoding="utf-8") if l.strip()]
    rows = [r for r in rows if r.get("venue") == "kraken"]
    out = {"seed": a.seed, "store_rows": len(rows)}
    for label, sel in (("all", lambda r: True),
                       ("before_" + NEW, lambda r: r.get("release") != NEW),
                       (NEW, lambda r: r.get("release") == NEW)):
        c = pic.range_shape_census([r for r in rows if sel(r)])
        c.pop("alpha_basis")
        out["live_" + label] = c
    shapes = []
    for r in rows:
        v, unit = pic._state_values(r)
        if v and unit == "tick" and v[-1] > v[0]:
            shapes.append((len(v), v[-1] - v[0]))
    rng = random.Random(a.seed)
    refused = 0
    for _ in range(a.worlds):
        world = []
        for n, k in shapes:
            assert n == 3, "the exact sampler below is the n = 3 form"
            u = rng.random() * k
            x = 0 if u < 0.5 else (k if u < 1.0 else int(u))
            if 1.0 <= u:
                x = 1 + int((u - 1.0) / (k - 1.0) * (k - 1)) if k > 1 else 0
            world.append(_row([0, k, x]))
        refused += pic.range_shape_census(world)["verdict"] == "REFUTED"
    out["null_worlds"] = a.worlds
    out["null_refused"] = refused
    caught = proxy_fired = 0
    for _ in range(a.worlds):
        q = rng.choice((0.1, 0.2, 0.3))
        world = []
        for _ in range(len(shapes) or 1):
            floor = rng.choice((1, 1, 2, 5))
            world.append(_row([floor + (min(400, int(rng.paretovariate(1.2) * 3))
                                        if rng.random() < q else 0)
                               for _ in range(3)]))
        c = pic.range_shape_census(world)
        caught += c["verdict"] == "REFUTED"
        proxy_fired += c["interior_medians"] > 0
    out["excursion_worlds"] = a.worlds
    out["excursion_refuted"] = caught
    out["excursion_proxy_fired"] = proxy_fired
    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
