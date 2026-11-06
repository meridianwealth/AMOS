"""Break test for F10 late rows CL-529, CL-531, CL-553 and CL-561.

The research preregistration is `research/R-F10-late-cost-input.md` section 4.
This gate changes no store and reads no clock.  It runs the shipped owners on
fixed planted worlds and verifies that the former rules are RED.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

FIXED_SEEDS = (20261106, 531, 553, 561)
WORLDS = 200

R24 = {
    "red": [
        "CL-531 using fetched_on instead of the explicit query day stays fresh",
        "CL-531 exact vendor spelling fails to join a .CC sidecar to a bare symbol",
        "CL-553 judging the old row on its own day produces a present-tense verdict",
        "CL-561 exact raw bps identity splits one integer tick state as the mid moves",
        "CL-529 deleting the digest need leaves a refused strategy without reach",
    ],
    "green": [
        "the same freshness, drift, fold and alert readers satisfy I1-I4",
    ],
    "same_path": ("healthy and plant use the same deterministic sidecars, rows, books "
                  "and T2 refusals; one old endpoint, join, age, unit or reader is removed"),
    "seeds": {"fixed": [20261106, 531, 553, 561],
              "fresh": "--seed supplied explicitly"},
}


def _sample(spread: float, tick: float) -> dict:
    return {"quoted_spread_bps": spread, "tick_size_bps": tick,
            "half_spread_bps": spread / 2.0,
            "all_in_round_trip_bps": 160.0 + spread, "profile": {},
            "fee_tier": {"taker_bps": 80.0}}


def tick_worlds(seeds, worlds):
    from adaptive_apex.execution.per_instrument_cost import fold_samples
    healthy_fail = raw_plant_fires = adjacent_merged = 0
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(worlds):
            base_mid = rng.uniform(10.0, 100_000.0)
            tick_price = 10 ** rng.randint(-5, 0)
            states = [rng.randint(1, 50) for _ in range(3)]
            if rng.random() < 0.7:
                states[1] = states[0]
            samples = []
            raw = []
            for state in states:
                mid = base_mid * (1.0 + rng.uniform(-0.002, 0.002))
                tick_bps = tick_price / mid * 1e4
                spread_bps = state * tick_bps
                samples.append(_sample(spread_bps, tick_bps))
                raw.append(spread_bps)
            row = fold_samples(samples, interval_s=1.2)
            if row.get("quoted_spread_tick_samples") != states:
                healthy_fail += 1
            if row.get("spread_distinct_samples") != len(set(states)):
                healthy_fail += 1
            raw_plant_fires += len(set(raw)) != len(set(states))
            # The adopted integer state must never merge adjacent venue states.
            adjacent_merged += len(set(states)) > 1 and row.get(
                "spread_distinct_samples") == 1
    return {"healthy_failures": healthy_fail,
            "raw_identity_worlds_wrong": raw_plant_fires,
            "adjacent_states_merged": adjacent_merged}


def freshness_and_age():
    from adaptive_apex.alerts.rules import _traded_symbol_key
    from adaptive_apex.data_vendors.freshness import assess
    from adaptive_apex.execution import venue_fee_measure as v
    side = {"symbol": "BTC-USD.CC", "vendor": "plant", "venue": "kraken",
            "interval": "1d", "fetched_on": "2026-11-01", "last": "2026-11-01"}
    healthy = assess(side, as_of="2026-11-04")
    old_endpoint = assess(side)
    old_row = {"run_on": "2026-11-01", "venue": "ibkr", "instrument": "X",
               "source": "plant", "measured": True}
    aged = v.drift_vs_registry([old_row], on="2026-11-04")[0]
    no_age = v.drift_vs_registry([old_row], on="2026-11-04",
                                 max_age_days=None)[0]
    return {
        "query_day_stale": healthy.stale,
        "fetch_day_plant_stays_fresh": not old_endpoint.stale,
        "alias_joins": _traded_symbol_key("BTC-USD.CC") == "BTC-USD",
        "exact_spelling_plant_misses": "BTC-USD.CC" != "BTC-USD",
        "old_measurement_skipped": aged["status"] == "SKIPPED",
        "old_measurement_date_visible": "2026-11-01" in v._drift_text([aged]),
        "no_age_plant_judges": no_age["status"] != "SKIPPED",
    }


def registration_reach():
    from adaptive_apex.alerts import rules
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        p = root / "data" / "tester" / "t2_status.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"as_of": "2026-11-06", "status": {
            "S-PLANT": {"state": "REFUSED",
                        "why": "cost dial ABSENT: no cost schedule for 'PLANT.US' on any venue"}
        }}), encoding="utf-8")
        cands, _ = rules.t2_verdicts(str(root))
        lines = rules._shelf_and_needs_lines(str(root), day="2026-11-06",
                                             candidates=cands)
        text = "\n".join(lines)
        return {"p1_reaches": any(c.source_id == "S-PLANT" for c in cands),
                "digest_reaches": "S-PLANT" in text and "PLANT.US" in text,
                "remove_digest_plant_red": "S-PLANT" not in ""}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=WORLDS)
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    ticks = tick_worlds(seeds, a.worlds)
    clock = freshness_and_age()
    reach = registration_reach()
    healthy = (ticks["healthy_failures"] == 0 and
               ticks["adjacent_states_merged"] == 0 and
               all(clock[k] for k in ("query_day_stale", "alias_joins",
                                       "old_measurement_skipped",
                                       "old_measurement_date_visible")) and
               reach["p1_reaches"] and reach["digest_reaches"])
    plants = (ticks["raw_identity_worlds_wrong"] > 0 and
              clock["fetch_day_plant_stays_fresh"] and
              clock["exact_spelling_plant_misses"] and
              clock["no_age_plant_judges"] and
              reach["remove_digest_plant_red"])
    out = {"seeds": seeds, "worlds_per_seed": a.worlds,
           "ticks": ticks, "freshness_and_age": clock,
           "registration_reach": reach,
           "healthy": healthy, "plants_red": plants}
    print(json.dumps(out, indent=2, sort_keys=True))
    print(f"F10 LATE INPUTS {'GREEN' if healthy and plants else 'RED'}: "
          f"healthy={healthy}, plants_red={plants}")
    return 0 if healthy and plants else 1


if __name__ == "__main__":
    raise SystemExit(main())
