r"""F240 / CL-895 — the trips the re-judges and the out-of-loop pilots hand, on planted worlds.

    py -3.14 scripts/mc_cl895_rejudge_trips.py                     # fixed seeds, healthy
    py -3.14 scripts/mc_cl895_rejudge_trips.py --seed YYYYMMDD      # one fresh seed (the run day)
    py -3.14 scripts/mc_cl895_rejudge_trips.py --plant flips        # RED: flips over the whole block
    py -3.14 scripts/mc_cl895_rejudge_trips.py --plant whole-span   # RED: completed trips over dev+holdout

F198's gate (`scripts/mc_f198_pilot_wiring.py`) proved the loop's wiring. This
one proves the SHIPPED functions the callers outside the loop now read:
`pilot_test.dev_trips_per_bar` (what `run_presample_rejudge`,
`run_convention_recheck` and `run_bound_rejudge` hand `judge_survivor` as
`trips`, through `presample_rejudge.fixed_rule_trips` for the first) and
`pilot_test.cell_dev_unit` (what the `loop_*` pilot callers size the window
from and hand `run_pilot` as `in_sample_positions`).

Worlds: a fixed long/flat RULE (`price > 100`) walked through the shipped
`rule_positions` over a price path built so the rule's position follows a
two-state chain (enter with probability a from flat, exit with probability b),
whose completed round trips per bar are 1 / (1/a + 1/b) in closed form. A
SHIFT world doubles a and b in the holdout only. Every bar is labelled, so the
development span is `holdout.boundary_for_dated`'s 75%.

Invariants (healthy must pass all; each plant must fail its own):
  J1  stationary worlds: median handed / closed form in [0.85, 1.15]
      -- `judge_survivor`'s cost_sr is charged in round trips, not flips
  J2  shift worlds: the same median in [0.85, 1.15] -- read on the dev span only
  J3  stationary worlds: median true completed trips in the window sized from
      `cell_dev_unit` / 30 in [0.85, 1.15], and the positions it hands count
      exactly what `round_trips` counts on the rule's own positions
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.research.pilot_test import (  # noqa: E402
    cell_dev_unit, dev_trips_per_bar, round_trips, rule_positions,
    trade_unit, window_bars_for)

R24 = {
    "red": [
        "--plant flips: position FLIPS per bar over the whole block (presample_rejudge.fixed_rule_trips "
        "before F240, and the TURNOVER tables' unit); J1 reads ~2.0",
        "--plant whole-span: completed trips over development AND holdout bars; J2 fails on shift worlds",
    ],
    "green": [
        "the shipped dev_trips_per_bar / cell_dev_unit on the SAME worlds: J1, J2 medians in [0.85, 1.15], J3 holds",
    ],
    "same_path": ("one world per draw (the chain and its price path fixed by the seed); plant and twin differ "
                  "only in which span and unit the handed trips are counted over"),
    "seeds": {"fixed": [895, 20240], "fresh": "the run day as YYYYMMDD, passed with --seed"},
}

#: Chosen a priori: the loop's own floor (loop_background.MIN_TRADES).
MIN_TRADES = 30
#: Chosen a priori: long enough that a dev span holds ~100+ trips at the slowest chain.
N_BARS = 4000
#: Chosen a priori: per kind and seed, as F198's gate.
WORLDS = 300
WARMUP = 1


def _rule(view, i, params, pos):
    return 1 if view[i][1] > 100 else 0


def world(rng, *, shift):
    a, b = rng.uniform(0.02, 0.1), rng.uniform(0.04, 0.2)
    dev_n = int((N_BARS - WARMUP) * 0.75)
    pos, chain = 0, []
    for i in range(N_BARS):
        k = 2.0 if shift and i - WARMUP >= dev_n else 1.0
        if pos == 0 and rng.random() < k * a:
            pos = 1
        elif pos == 1 and rng.random() < k * b:
            pos = 0
        chain.append(pos)
    series = [(f"d{i:05d}", 101.0 + rng.random() if c else 99.0 - rng.random())
              for i, c in enumerate(chain)]
    return series, 1.0 / (1.0 / a + 1.0 / b)


def handed(series, plant):
    labels = {d: ("x", "FILTERED") for d, _ in series}
    if plant == "flips":
        pm = rule_positions(series, _rule, {}, warmup=WARMUP)
        seq = [pm[i] for i in sorted(pm)]
        return trade_unit(seq).flips / len(seq)
    if plant == "whole-span":
        pm = rule_positions(series, _rule, {}, warmup=WARMUP)
        return trade_unit([pm[i] for i in sorted(pm)]).trips_per_bar
    return dev_trips_per_bar(series, _rule, {}, warmup=WARMUP, labels=labels)


def run(seed, plant):
    rng = random.Random(seed)
    j1, j2, j3, j3_bad = [], [], [], 0
    for shift, sink in ((False, j1), (True, j2)):
        for _ in range(WORLDS):
            series, truth = world(rng, shift=shift)
            sink.append(handed(series, plant) / truth)
            if shift:
                continue
            dated = [(series[i][0], 0.0) for i in range(WARMUP, len(series))]
            dev_n = boundary_for_dated(dated).index
            dev_dates = [d for d, _ in dated[:dev_n]]
            dpos, unit = cell_dev_unit(series, _rule, {}, dev_dates, warmup=WARMUP)
            own = [1 if series[WARMUP + k][1] > 100 else 0 for k in range(dev_n)]
            if dpos != own or unit.completed != round_trips(own, prior=0)[1]:
                j3_bad += 1
            rate = unit.trips_per_bar if plant is None else handed(series, plant)
            if rate <= 0:
                continue
            need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=rate)
            if need <= dev_n:
                win = own[dev_n - need:dev_n]
                j3.append(round_trips(win, prior=own[dev_n - need - 1] if dev_n > need else 0)[1]
                          / MIN_TRADES)
    m1, m2 = statistics.median(j1), statistics.median(j2)
    m3 = statistics.median(j3) if j3 else None
    checks = {"J1": 0.85 <= m1 <= 1.15, "J2": 0.85 <= m2 <= 1.15,
              "J3": m3 is not None and 0.85 <= m3 <= 1.15 and j3_bad == 0}
    print(f"seed {seed} plant {plant or 'none'}: J1 median {m1:.3f}; J2 median {m2:.3f}; "
          f"J3 median {m3 if m3 is None else round(m3, 3)} (n {len(j3)}, misaligned {j3_bad}) -> "
          + " ".join(f"{k} {'OK' if v else 'FAIL'}" for k, v in checks.items()))
    return checks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=("flips", "whole-span"))
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    results = [run(s, a.plant) for s in seeds]
    ok = all(all(c.values()) for c in results)
    print("GATE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
