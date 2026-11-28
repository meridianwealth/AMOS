r"""F198 / CL-37, CL-38, CL-786 — the cell pipeline's trade unit, on planted worlds.

    py -3.14 scripts/mc_f198_pilot_wiring.py                    # fixed seeds, healthy
    py -3.14 scripts/mc_f198_pilot_wiring.py --seed YYYYMMDD     # one fresh seed (the run day)
    py -3.14 scripts/mc_f198_pilot_wiring.py --plant flips      # RED: sized in flips
    py -3.14 scripts/mc_f198_pilot_wiring.py --plant whole-span # RED: turnover over dev+holdout
    py -3.14 scripts/mc_f198_pilot_wiring.py --plant halve      # RED: flips into capture_per_trip

L01's gate (`scripts/mc_pilot_trade_unit.py`) proved the COUNTER. This one
proves the WIRING `run_cell_pipeline` now does, through the SHIPPED functions:
`pilot_test.trade_unit` over the development span's positions,
`pilot_test.window_bars_for`, `pilot_test.round_trips` on the window with the
bar before it as `prior` (what `run_pilot(in_sample_positions=)` counts), and
`fold_refit.capture_per_trip`.

Worlds: a two-state long-only position chain (enter with probability a from
flat, exit with probability b when held), whose completed round trips per bar
are known in closed form, 1 / (1/a + 1/b). A SHIFT world doubles a and b in
the holdout only, the case where turnover measured over the whole series is
not the development span's.

Invariants (healthy must pass all; each plant must fail its own):
  I1  stationary worlds: median (true completed trips in the sized window) / 30
      lies in [0.85, 1.15]                              -- the window holds the minimum
  I2  shift worlds: the same median lies in [0.85, 1.15] -- sized on dev turnover only
  I3  every world: capture_per_trip(dev, unit) == dev gross / dev completed, to 1e-12
  I4  every 0/1 world: flips == opened + completed (the K08 relation holds), and
      every SCALED world with a size change breaks it   -- the record SEES over-counting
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

from adaptive_apex.research import fold_refit as fr                          # noqa: E402
from adaptive_apex.research.pilot_test import (                               # noqa: E402
    round_trips, trade_unit, window_bars_for)

R24 = {
    "red": [
        "--plant flips: the window sized from position FLIPS per bar (the loop before F198); I1 reads ~0.5",
        "--plant whole-span: turnover read over development AND holdout bars; I2 fails on shift worlds",
        "--plant halve: flips handed to capture_per_trip as before; I3 fails by a factor of two",
    ],
    "green": [
        "the shipped wiring on the SAME worlds: I1 and I2 medians in [0.85, 1.15], I3 exact, I4 exact",
    ],
    "same_path": ("one world per draw (positions and prices fixed by the seed); plant and twin differ only in the "
                  "turnover handed to the SHIPPED window_bars_for / capture_per_trip"),
    "seeds": {"fixed": [198, 3738], "fresh": "the run day as YYYYMMDD, passed with --seed"},
}

#: Chosen a priori: the loop's own floor (loop_background.MIN_TRADES, "the 30-trade CLT rule of thumb").
MIN_TRADES = 30
#: Chosen a priori: ~16 years of daily bars, the order of the loop's longest daily cells.
N_BARS = 4000
#: The loop's boundary arithmetic, int(n * (1 - 0.25)) (holdout.boundary_for_dated).
DEV_FRACTION = 0.75
#: Chosen a priori: 400 worlds per kind gives a median's standard error well under 0.05.
WORLDS = 400


def chain(rng, n, a, b, *, shift_at=None, levels=(1,)):
    pos, out = 0, []
    for i in range(n):
        aa, bb = (2 * a, 2 * b) if shift_at is not None and i >= shift_at else (a, b)
        if pos == 0:
            if rng.random() < aa:
                pos = rng.choice(levels)
        else:
            if rng.random() < bb:
                pos = 0
            elif len(levels) > 1 and rng.random() < 0.2:
                pos = rng.choice([v for v in levels if v != pos])     # a size change, not a trade
        out.append(pos)
    return out


def prices(rng, n):
    px, out = 100.0, []
    for i in range(n):
        px *= math.exp(rng.gauss(0.0002, 0.01))
        out.append((f"d{i:05d}", px))
    return out


def one(rng, plant, *, shift):
    a, b = rng.uniform(0.02, 0.1), rng.uniform(0.04, 0.2)
    dev_n = int(N_BARS * DEV_FRACTION)
    pos = chain(rng, N_BARS, a, b, shift_at=dev_n if shift else None)
    series = prices(rng, N_BARS)
    u = trade_unit(pos[:dev_n], prior=0)
    if not u.completed:
        return None
    rate = u.trips_per_bar
    if plant == "flips":
        rate = u.flips / u.bars
    elif plant == "whole-span":
        rate = trade_unit(pos, prior=0).trips_per_bar
    need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=rate)
    held = None
    if need <= dev_n:
        _o, held = round_trips(pos[dev_n - need:dev_n], prior=pos[dev_n - need - 1] if dev_n > need else 0)
    posmap = dict(enumerate(pos))
    iidx = {d: i for i, (d, _) in enumerate(series)}
    dates = [d for d, _ in series[:dev_n]]
    cap_rate = (u.flips / u.bars) if plant == "halve" else u.trips_per_bar
    cap = fr.capture_per_trip(series, posmap, iidx, dates, warmup=0, trips_per_bar=cap_rate)
    gross = sum(math.log(series[i][1] / series[i - 1][1]) for i in range(1, dev_n) if pos[i - 1])
    return {"held": held, "cap": cap, "truth": gross / u.completed}


def run(seed, plant):
    rng = random.Random(seed)
    res = {"I1": [], "I2": [], "I3": 0, "I3_bad": 0, "I4_ok": 0, "I4_seen": 0, "I4_bad": 0}
    for shift, key in ((False, "I1"), (True, "I2")):
        for _ in range(WORLDS):
            w = one(rng, plant, shift=shift)
            if w is None:
                continue
            if w["held"] is not None:
                res[key].append(w["held"] / MIN_TRADES)
            res["I3"] += 1
            if abs(w["cap"] - w["truth"]) > 1e-12 * max(1.0, abs(w["truth"])):
                res["I3_bad"] += 1
    for _ in range(WORLDS):
        p01 = chain(rng, 1500, 0.05, 0.1)
        u = trade_unit(p01)
        res["I4_ok"] += u.flips == u.opened + u.completed
        ps = chain(rng, 1500, 0.05, 0.1, levels=(0.5, 1.0))
        us = trade_unit(ps)
        changed = any(x and y and x != y for x, y in zip(ps, ps[1:]))
        if changed:
            res["I4_seen"] += 1
            res["I4_bad"] += us.flips == us.opened + us.completed
    m1 = statistics.median(res["I1"]) if res["I1"] else None
    m2 = statistics.median(res["I2"]) if res["I2"] else None
    checks = {
        "I1": m1 is not None and 0.85 <= m1 <= 1.15,
        "I2": m2 is not None and 0.85 <= m2 <= 1.15,
        "I3": res["I3_bad"] == 0,
        "I4": res["I4_ok"] == WORLDS and res["I4_bad"] == 0 and res["I4_seen"] > 0,
    }
    print(f"seed {seed} plant {plant or 'none'}: I1 median {m1:.3f} (n {len(res['I1'])}); "
          f"I2 median {m2:.3f} (n {len(res['I2'])}); I3 bad {res['I3_bad']}/{res['I3']}; "
          f"I4 0/1 ok {res['I4_ok']}/{WORLDS}, scaled seen {res['I4_seen']} hidden {res['I4_bad']} -> "
          + " ".join(f"{k} {'OK' if v else 'FAIL'}" for k, v in checks.items()))
    return checks


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant", choices=("flips", "whole-span", "halve"))
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        ok &= all(run(s, a.plant).values())
    print("GATE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
