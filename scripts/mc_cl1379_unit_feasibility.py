"""F317 / CL-1379 gate: the capital framework sizes only legs the venue can hold.

Runs random IBKR books through the SHIPPED `testing.framework_deployment.deploy` on a synthetic cache
(a temp dir; no live store is read). Each world draws its members, their prices and vols, an opening
unit per leg (or none declared) and a set of route absences. The R24 literal governs. Pre-registered
in research/R-CL1379-framework-unit-feasibility.md, section "Simulation pre-registration".

    py -3.14 scripts/mc_cl1379_unit_feasibility.py --fresh 20261224 [--out PATH]
    add --plant-no-route or --plant-no-unit to run that RED plant
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import tempfile
from datetime import date, timedelta

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import live_route as LR                # noqa: E402
from adaptive_apex.execution import venue_units as VU               # noqa: E402
from adaptive_apex.testing import capital_framework as CF           # noqa: E402
from adaptive_apex.testing import framework_deployment as FD        # noqa: E402

R24 = {
    "red": [
        "--plant-no-route: deploy reads no route absence (the pre-CL-1379 framework); MUST breach G2",
        "--plant-no-unit: deploy reads no opening unit (the pre-CL-1379 framework); MUST breach G1"],
    "green": [
        "G1 no SIZED leg carries a MEASURED unit reading below one opening unit: count == 0",
        "G2 no SIZED leg has a recorded route absence: count == 0",
        "G3 the SIZED legs are the book: re-deploying exactly the SIZED members with the same world "
        "gives each the same deployed_gbp within GBP 0.05, and their total <= the venue capital",
        "G4 no over-drop: every NOT_FUNDABLE leg, added alone back to the final SIZED set and "
        "solved, still buys below one opening unit: count of fundable-on-return == 0",
        "G5 a world with no declared unit and no route absence sizes every priced, measured leg "
        "(no NOT_ROUTABLE and no NOT_FUNDABLE record)"],
    "reported_not_gated": ["legs per state", "drops per world", "worlds where the HKD band priced a leg"],
    "same_path": "testing.framework_deployment.deploy, venue ibkr, limits_for on the run day",
    "seeds": {"fixed": [1379], "fresh": "the run day"},
    "replicates": {"worlds_per_seed": 120, "legs_per_world": [3, 14]},
}

ON = "2026-12-24"
#: The pool: IBKR listings the registry prices, each with its listing currency's anchor file.
POOL = ["AAPL.US", "MSFT.US", "COST.US", "WM.US", "TJX.US", "AZO.US", "ASML.AS", "AI.PA",
        "BHP.AU", "PME.AU", "DPLM.LSE", "1308.HK", "CHFZAR.FOREX", "CHFSGD.FOREX"]
#: USD per unit of each currency (a priori, near the 2026-12 cache), written as daily fx files.
FX_FILES = {"GBPUSD_FOREX": 1.30, "EURUSD_FOREX": 1.17, "AUDUSD_FOREX": 0.66,
            "USDZAR_FOREX": 17.5}
UNITS = [None, None, 1.0, 10.0, 100.0, 1000.0]


def _days(n):
    d, out = date(2026, 12, 24), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out[::-1]


DAYS = _days(520)


def _write(cache, stem, last, rnd, vol):
    px = [last]
    for _ in DAYS[1:]:
        px.append(px[-1] / math.exp(rnd.gauss(0, vol)))
    (cache / f"{stem}_daily.csv").write_text(
        "date,close\n" + "".join(f"{d},{p:.6f}\n" for d, p in zip(DAYS, px[::-1])), encoding="utf-8")


def world(rnd, cache):
    n = rnd.randint(*R24["replicates"]["legs_per_world"])
    members = rnd.sample(POOL, min(n, len(POOL)))
    price = {m: math.exp(rnd.uniform(math.log(1.0), math.log(1500.0))) for m in members}
    for m in members:
        _write(cache, m.replace(".", "_"), price[m], rnd, rnd.uniform(0.006, 0.03))
    for stem, v in FX_FILES.items():
        _write(cache, stem, v, rnd, 0.004)
    bare = rnd.random() < 0.2               # G5's worlds: nothing declared, no route absence
    units = {} if bare else {("ibkr", m): (u, "gate world") for m in members
                             if (u := rnd.choice(UNITS)) is not None}
    routeless = {} if bare else {m: "gate world: no route" for m in members if rnd.random() < 0.12}
    return members, price, units, routeless, bare


def deploy(members, price):
    s = [{"strategy_id": f"S-{m}", "instrument": m} for m in members]
    return FD.deploy(s, as_of=ON, venue_of=lambda x: "ibkr", instrument_of=lambda x: x["instrument"],
                     f28_of=lambda sid: None, price_of=lambda i, on: price.get(i), gbp_usd=1.0)


def run(seed, worlds, plant):
    rnd = random.Random(seed)
    tallies = {"G1": 0, "G2": 0, "G3": 0, "G4": 0, "G5": 0}
    states, drops, band = {}, [], 0
    real_units, real_routes, real_reader = dict(VU.MIN_OPEN_UNIT), dict(LR.NO_LIVE_ROUTE), FD.unit_reading
    real_cache = CF.CACHE
    try:
        for _ in range(worlds):
            with tempfile.TemporaryDirectory() as tmp:
                cache = pathlib.Path(tmp)
                CF.CACHE = cache
                members, price, units, routeless, bare = world(rnd, cache)
                VU.MIN_OPEN_UNIT.clear(); VU.MIN_OPEN_UNIT.update(units)
                LR.NO_LIVE_ROUTE.clear()
                if plant != "no-route":
                    LR.NO_LIVE_ROUTE.update(routeless)
                if plant == "no-unit":
                    FD.unit_reading = lambda *a, **k: {"state": "UNDECLARED", "why": "plant"}
                out = deploy(members, price)
                FD.unit_reading = real_reader
                LR.NO_LIVE_ROUTE.clear(); LR.NO_LIVE_ROUTE.update(routeless)
                recs = out["strategies"]
                sized = [k for k, r in recs.items() if r.get("state") == "SIZED"]
                for r in recs.values():
                    states[r.get("state")] = states.get(r.get("state"), 0) + 1
                drops.append(sum(1 for r in recs.values() if r.get("state") == FD.NOT_FUNDABLE))
                for k in sized:
                    inst = k[2:]
                    rd = FD.unit_reading(inst, "ibkr", recs[k]["deployed_gbp"], as_of=ON,
                                         price_of=lambda i, on: price.get(i))
                    if rd["state"] == "MEASURED" and rd["units_of_one"] < 1.0:
                        tallies["G1"] += 1
                    if "weak side" in str(rd.get("rate_basis", "")):
                        band += 1
                    if inst in routeless:
                        tallies["G2"] += 1
                if sized:
                    again = deploy([k[2:] for k in sized], price)["strategies"]
                    total = sum(recs[k]["deployed_gbp"] for k in sized)
                    if total > CF.limits_for("ibkr", ON).capital_gbp + 0.05 or any(
                            abs(again[k].get("deployed_gbp", -1e9) - recs[k]["deployed_gbp"]) > 0.05
                            for k in sized):
                        tallies["G3"] += 1
                for k, r in recs.items():
                    if r.get("state") != FD.NOT_FUNDABLE:
                        continue
                    back = deploy([x[2:] for x in sized] + [k[2:]], price)["strategies"].get(k, {})
                    if back.get("state") == "SIZED":
                        tallies["G4"] += 1
                if bare and any(r.get("state") in (FD.NOT_ROUTABLE, FD.NOT_FUNDABLE)
                                for r in recs.values()):
                    tallies["G5"] += 1
    finally:
        CF.CACHE = real_cache
        FD.unit_reading = real_reader
        VU.MIN_OPEN_UNIT.clear(); VU.MIN_OPEN_UNIT.update(real_units)
        LR.NO_LIVE_ROUTE.clear(); LR.NO_LIVE_ROUTE.update(real_routes)
    return {"seed": seed, "plant": plant, "worlds": worlds, "tallies": tallies, "states": states,
            "drops_mean": round(sum(drops) / max(1, len(drops)), 3), "band_priced_legs": band,
            "green": all(v == 0 for v in tallies.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, default=R24["replicates"]["worlds_per_seed"])
    ap.add_argument("--plant-no-route", action="store_true")
    ap.add_argument("--plant-no-unit", action="store_true")
    a = ap.parse_args()
    plant = "no-route" if a.plant_no_route else "no-unit" if a.plant_no_unit else None
    res = {"R24": R24, "runs": [run(s, a.worlds, plant) for s in (1379, int(a.fresh))]}
    res["green"] = all(r["green"] for r in res["runs"])
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    for r in res["runs"]:
        print(r["seed"], r["plant"], r["tallies"], r["states"], "drops/world", r["drops_mean"],
              "band-priced", r["band_priced_legs"])
    print("GREEN" if res["green"] else "NOT GREEN")


if __name__ == "__main__":
    main()
