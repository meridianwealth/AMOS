"""MC gate — the POWER CEILING of gate 1's first door at the estate's sample
size: what share of planted real edges CAN pass `sample_sufficiency` (the
ruled MinTRL, Bailey & López de Prado) at 3,300 development bars, by planted
Sharpe and by how much of the edge the strategy captures.

THE QUESTION (R-I48, 2026-10-05). The sealed-plant harness reads power 0.00
against H2's 0.80 and the reading was taken as "the gates are too strict".
H2 says power is owed "at MinTRL lengths" (v10 master, planted_truth). So
before any door is loosened: at the lengths the estate actually has, what
power is ARITHMETICALLY available to a door that applies the ruled MinTRL at
95% confidence? If a planted Sharpe cannot be certified in 3,300 bars by any
honest rule, a door that refuses it is calibrated, not strict, and the
harness is asking a question the spec does not.

WORLDS. For each annualised Sharpe in the planted set (0.25, 0.5, 1.0) and
two more above it, `--worlds` daily return paths of length `--bars` with that
drift (sigma 1%/day, a priori — MinTRL is scale-free in sigma). The strategy
captures a fraction c of the drift (c = 1.0 is a strategy that is always in;
c = 0.5 is in half the time — the realistic case for a timing family, which
also halves its variance). The observed Sharpe is computed on the captured
path; the door passes when bars >= MinTRL(observed SR, threshold 0,
observed skew/kurt). NULL worlds (drift 0) give the false-pass rate.

PLANTS (R-24 (a), two-way on the same path):
  --plant-ignore-mintrl   a door that passes any positive observed Sharpe:
                          the NULL false-pass rate must leave the 5% that a
                          95%-confidence rule allows -> RED.
  --plant-length-blind    MinTRL computed and then not compared to the bars
                          (a door that always says sufficient) -> RED.
The unplanted run is the green side: NULL false pass <= 5% (binomial
tolerance), and the power curve is REPORTED, not graded — the figure is the
finding.

Determinism: seeded; no clock. Exit 1 on a RED plant seen or a false-pass
breach; 0 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    DeflatedSharpeMisuse, minimum_track_record_length)

#: R-24 (addendum 549): the two directions this gate tests, declared.
R24 = {
    "red": ["--plant-ignore-mintrl: NULL false-pass rate leaves the 5% band -> RED (plant seen)",
            "--plant-length-blind: every world passes, NULL included -> RED (plant seen)"],
    "green": ["the unplanted run: NULL false pass within the 95%-confidence rule's 5% (binomial band); "
              "power per Sharpe and capture reported, exit 0"],
    "same_path": "the same planted worlds under the as-built door and the planted door",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

ANN = 252
SIGMA = 0.01
SHARPES = (0.25, 0.5, 1.0, 1.5, 2.0)
CAPTURES = (1.0, 0.5)
OUT = os.path.join("artifacts", "mc_gate_power_ceiling.json")


def _moments(xs):
    n = len(xs)
    m = sum(xs) / n
    v = sum((x - m) ** 2 for x in xs) / (n - 1)
    sd = math.sqrt(v) if v > 0 else 0.0
    if sd == 0:
        return m, sd, 0.0, 3.0
    skew = sum(((x - m) / sd) ** 3 for x in xs) / n
    kurt = sum(((x - m) / sd) ** 4 for x in xs) / n
    return m, sd, skew, kurt


def door_passes(returns, bars, *, ignore_mintrl=False, length_blind=False):
    m, sd, skew, kurt = _moments(returns)
    if sd == 0:
        return False
    sr = m / sd
    if ignore_mintrl:
        return sr > 0
    try:
        mintrl = minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=skew, kurtosis=kurt)
    except (ValueError, DeflatedSharpeMisuse):
        return False          # the module REFUSES a non-positive Sharpe: never sufficient
    if length_blind:
        return True
    return bars >= mintrl


def world(rng, bars, sharpe_ann, capture):
    mu = sharpe_ann * SIGMA / math.sqrt(ANN)
    out = []
    for _ in range(bars):
        r = rng.gauss(mu, SIGMA)
        # in the market a fraction `capture` of bars; out of it the return is 0
        out.append(r if rng.random() < capture else 0.0)
    return out


def run(seed, worlds, bars, **plant):
    rng = random.Random(seed)
    table = {}
    for c in CAPTURES:
        for s in (0.0,) + SHARPES:
            passes = sum(1 for _ in range(worlds)
                         if door_passes(world(rng, bars, s, c), bars, **plant))
            table[f"c{c}_sr{s}"] = passes / worlds
    return table


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--bars", type=int, default=3300)
    ap.add_argument("--plant-ignore-mintrl", action="store_true")
    ap.add_argument("--plant-length-blind", action="store_true")
    args = ap.parse_args()
    plant = {"ignore_mintrl": args.plant_ignore_mintrl, "length_blind": args.plant_length_blind}
    t = run(args.seed, args.worlds, args.bars, **plant)
    # a 95%-confidence rule may false-pass up to 5% of NULL worlds; the
    # binomial band at `worlds` draws (two-sided, ~2.6 sd) is the tolerance
    tol = 0.05 + 2.6 * math.sqrt(0.05 * 0.95 / args.worlds)
    red = False
    print(f"seed {args.seed}, {args.worlds} worlds x {args.bars} bars; MinTRL at 95% against 0")
    print(f"{'capture':>8} {'SR_ann':>7} {'pass':>7}")
    for c in CAPTURES:
        for s in (0.0,) + SHARPES:
            p = t[f"c{c}_sr{s}"]
            flag = ""
            if s == 0.0 and p > tol:
                flag = "  <- NULL false pass beyond the 5% band"
                red = True
            print(f"{c:>8} {s:>7} {p:>7.3f}{flag}")
    # the ceiling: the smallest planted Sharpe at which power >= 0.80, per capture
    ceiling = {}
    for c in CAPTURES:
        ok = [s for s in SHARPES if t[f"c{c}_sr{s}"] >= 0.80]
        ceiling[str(c)] = min(ok) if ok else None
    print("smallest annualised Sharpe with power >= 0.80 (H2's figure):", ceiling)
    if plant["ignore_mintrl"] or plant["length_blind"]:
        print("PLANT" + (" RED (plant seen)" if red else " MISSED — the planted door was not caught"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    rec = {"seed": args.seed, "worlds": args.worlds, "bars": args.bars, "plant": plant,
           "table": t, "ceiling_sharpe_for_power_0_80": ceiling, "null_tolerance": tol,
           "basis": "MinTRL (Bailey & Lopez de Prado), 95% against 0, observed skew/kurt; "
                    "sigma 1%/day a priori (scale-free); capture halves bars in market"}
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [rec], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
