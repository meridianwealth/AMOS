"""MC gate for CL-711: does the cost drift reader compare the statistic a schedule DECLARES?

THE GAP (R3): `venue_fee_measure.drift_vs_registry` read the quote sampler's MEDIAN against every registered spread,
but AMD.US's and CHRW.US's v2 points are the sample's p90 (`cost_registry.US_EQUITY_QUOTE_STATISTIC`). A schedule
now declares `spread_statistic`; the reader reads `<statistic>_spread_bps` from the row.
research/R-F85-drift-statistic.md is the reasoning.

ONE LEG, through the SHIPPED `drift_vs_registry` against the SHIPPED default registry. A day's quotes are drawn
from a lognormal world scaled so the HEALTHY world's population p90 equals AMD.US v2's registered 9.14 bps; the
row carries the sampler's own statistics (median by `statistics.median`, p90 nearest-rank). TRUTH is the world's
POPULATION p90 (200,000 draws, its own seed) against 9.14 at the reader's own 25% tolerance: DRIFT iff outside it.
Worlds: sigma in {0.17 (the 2026-09-30 record's median/p90 0.80), 0.30, 0.45}; scenario H healthy, S every quote
x1.6, N every quote x0.6, T a 30% tail at x2.2 (p90 moves, median barely); n in {5, 17, 60} samples a day.

THE PLANT, MUST read RED: the same registry with AMD.US v2's `spread_statistic` replaced by "" (the pre-CL-711
median read), `dataclasses.replace` on one field, nothing else.

CRITERION, fixed before running: GREEN iff on EVERY seed (a) the shipped reader's wrong rate is below the plant's,
and (b) at n >= 17 the shipped reader's wrong rate is at most 0.10. The plant is RED iff its wrong rate at n >= 17
exceeds 0.10 on every seed. Wrong = the verdict (EQUAL / DRIFT) differs from truth.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.

    py -3.14 scripts/mc_cl711_spread_statistic.py --run-on 2026-11-13 [--n 3000]
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as _dt
import json
import math
import random
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution import cost_registry as CR  # noqa: E402
from adaptive_apex.execution import venue_fee_measure as VF  # noqa: E402
from adaptive_apex.execution.spread_estimate import _nearest_rank  # noqa: E402

R24 = {
    "red": ["the median read: AMD.US v2 with spread_statistic '' (undeclared), as before CL-711"],
    "green": ["venue_fee_measure.drift_vs_registry on the default registry, AMD.US v2 declaring p90, as shipped"],
    "same_path": ("both arms call drift_vs_registry with the same rows; the plant's registry differs by one field "
                  "of one schedule, set with dataclasses.replace"),
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl711_spread_statistic"
ON = "2026-11-13"
SIGMAS = (0.17, 0.30, 0.45)
SCENARIOS = ("H", "S", "N", "T")
NS = (5, 17, 60)
TOL = CR.MEASUREMENT_SPREAD_TOLERANCE_REL


def _amd_v2(reg):
    return next(s for s in reg.schedules if s.instrument_id == "AMD.US" and s.version == "2")


def draw(rng, sigma, scen, scale):
    x = scale * math.exp(rng.gauss(0.0, sigma))
    if scen == "S":
        return 1.6 * x
    if scen == "N":
        return 0.6 * x
    if scen == "T" and rng.random() < 0.30:
        return 2.2 * x
    return x


def population_p90(sigma, scen, scale, seed=20261113, m=200_000):
    rng = random.Random(seed)
    return _nearest_rank(sorted(draw(rng, sigma, scen, scale) for _ in range(m)), 0.9)


def registries():
    green = CR.build_default_registry()
    amd = _amd_v2(green)
    assert amd.spread_statistic == "p90", "the shipped registry does not declare AMD.US v2's statistic"
    red = CR.CostRegistry()
    for s in green.schedules:
        red.register(dataclasses.replace(s, spread_statistic="") if s is amd else s)
    return green, red, amd.spread_bps


def run_seed(seed, n_worlds, green, red, registered, truth_cache):
    rng = random.Random(seed)
    cells = {}
    for _ in range(n_worlds):
        sigma, scen, n = rng.choice(SIGMAS), rng.choice(SCENARIOS), rng.choice(NS)
        scale = registered / math.exp(1.2815515655 * sigma)      # healthy population p90 = registered
        truth_p90 = truth_cache[(sigma, scen)]
        truth = "EQUAL" if abs(truth_p90 - registered) <= TOL * registered else "DRIFT"
        sp = sorted(draw(rng, sigma, scen, scale) for _ in range(n))
        row = {"run_on": ON, "venue": "ibkr", "instrument": "AMD.US", "source": "quote sample",
               "measured": True, "median_spread_bps": round(statistics.median(sp), 3),
               "p90_spread_bps": round(_nearest_rank(sp, 0.9), 3), "two_sided": n, "samples": n}
        g = VF.drift_vs_registry([row], on=ON, registry=green)[0]["status"]
        r = VF.drift_vs_registry([row], on=ON, registry=red)[0]["status"]
        c = cells.setdefault((sigma, scen, n), {"n": 0, "green_wrong": 0, "red_wrong": 0, "truth": truth})
        c["n"] += 1
        c["green_wrong"] += g != truth
        c["red_wrong"] += r != truth
    return cells


def rate(cells, arm, pred=lambda k: True):
    tot = sum(c["n"] for k, c in cells.items() if pred(k))
    return sum(c[f"{arm}_wrong"] for k, c in cells.items() if pred(k)) / max(tot, 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--n", type=int, default=3000)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    seeds = [*R24["seeds"]["fixed"], fresh]
    green, red, registered = registries()
    truth_cache = {}
    for sigma in SIGMAS:
        scale = registered / math.exp(1.2815515655 * sigma)
        for scen in SCENARIOS:
            truth_cache[(sigma, scen)] = population_p90(sigma, scen, scale)
    per_seed, ok_green, red_is_red = {}, True, True
    big = lambda k: k[2] >= 17          # noqa: E731
    for sd in seeds:
        cells = run_seed(sd, a.n, green, red, registered, truth_cache)
        g_all, r_all = rate(cells, "green"), rate(cells, "red")
        g_big, r_big = rate(cells, "green", big), rate(cells, "red", big)
        ok_green &= (g_all < r_all) and g_big <= 0.10
        red_is_red &= r_big > 0.10
        per_seed[str(sd)] = {
            "green_wrong": round(g_all, 4), "red_wrong": round(r_all, 4),
            "green_wrong_n_ge_17": round(g_big, 4), "red_wrong_n_ge_17": round(r_big, 4),
            "by_scenario_n_ge_17": {sc: {"green": round(rate(cells, "green", lambda k, sc=sc: big(k) and k[1] == sc), 4),
                                         "red": round(rate(cells, "red", lambda k, sc=sc: big(k) and k[1] == sc), 4)}
                                    for sc in SCENARIOS}}
    verdict = "GREEN" if ok_green and red_is_red else "RED"
    res = {"R24": R24, "run_on": a.run_on, "seeds": seeds, "n": a.n, "registered_bps": registered,
           "tolerance_rel": TOL, "truth_p90": {f"{k[0]}/{k[1]}": round(v, 3) for k, v in truth_cache.items()},
           "per_seed": per_seed, "plant_red": red_is_red, "verdict": verdict}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_cl711_{a.run_on}.json"))
    print(json.dumps({k: res[k] for k in ("verdict", "plant_red", "per_seed", "truth_p90")}, indent=1))
    print(f"wrote {path.relative_to(REPO).as_posix()}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
