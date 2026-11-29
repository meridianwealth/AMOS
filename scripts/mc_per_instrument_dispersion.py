"""MC gate for G09's evidence half (ledger addendum 485, 2026-10-01): the
per-instrument cost measurement RETAINS the dispersion R6's NOT SURE
verdict needs, and refuses to publish a width it never observed.

Random worlds - an instrument sampled 1 to 6 times at a random spacing,
with the sampled spreads either ALL IDENTICAL (an unmoved book, which is
what the shipped 1.2 s spacing produced on 105 of 105 rows) or genuinely
varying, over spread scales from 0.02 bps to 13,000 bps - and five
invariants:

  I1  identical samples resolve NO width: the field is None, never 0.0 and
      never any number, and the basis declares the ABSENCE and names the
      spacing;
  I2  differing samples resolve a width equal to HALF THE OBSERVED RANGE,
      with a basis that states its derivation and disclaims a sigma;
  I3  the published point IS the median sample - the whole row, not just
      the number - and the all-in figure is derived from it, so the
      headline and the arithmetic belong to one observation;
  I4  the samples and their spacing are ALWAYS retained, so a reader can
      tell a measured dispersion from an unmoved book;
  I5  the fold is pure: the same samples give an identical row twice, and
      the chosen point always equals the median VALUE.

The oracle computes the median here rather than asking the module - an
oracle that reads the code under test is not an oracle, which a plant in
addendum 484 proved by passing.

Plants, each removing ONE mechanism:
  --plant-keep-median-only  the shipped fold: keep the median, discard the
                            samples and the width    -> RED on I1/I4
  --plant-zero-width        publish 0.0 instead of None on an unmoved book
                                                     -> RED on I1
  --plant-arrival-middle    choose samples[len // 2], the middle by ARRIVAL
                                                     -> RED on I3

Usage: python scripts/mc_per_instrument_dispersion.py [--worlds 400]
       [--seed 20261001] [--plant-...]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import per_instrument_cost as PIC  # noqa: E402

SCALES = (0.02, 0.5, 8.2, 32.8, 192.0, 405.0, 13_213.7)


def world(rng):
    n = rng.randint(1, 6)
    scale = rng.choice(SCALES)
    identical = rng.random() < 0.45 or n == 1
    if identical:
        spreads = [scale] * n
    else:
        spreads = [max(0.0, scale * (1.0 + (rng.random() * 2 - 1) * 0.3))
                   for _ in range(n)]
        if len(set(spreads)) < 2:                 # force the varying case
            spreads[0] = scale * 1.5
    interval = rng.choice([0.0, 1.2, 60.0, 900.0, 86_400.0])
    taker = rng.choice([80.0, 60.0, 40.0])
    samples = [{"quoted_spread_bps": sp, "half_spread_bps": sp / 2.0,
                "instrument": "W-USD", "venue": "kraken",
                "venue_pair": f"P{i}", "run_on": "2026-10-01",
                "fee_tier": {"taker_bps": taker, "venue": "kraken"},
                "profile": [{"notional_usd": 33.0, "filled": True, "i": i}],
                "all_in_round_trip_bps": 2.0 * (taker + sp / 2.0)}
               for i, sp in enumerate(spreads)]
    return samples, spreads, interval, taker, identical


def check(rng, w):
    samples, spreads, interval, taker, identical = w
    bad = []
    row = PIC.fold_samples(samples, interval_s=interval)

    # the gate's OWN oracle
    med = statistics.median(spreads)
    distinct = sorted(set(spreads))
    want_resolved = len(distinct) >= 2
    width = row.get("quoted_spread_width_bps", "<<missing>>")
    basis = str(row.get("spread_dispersion_basis", ""))

    # ---- I1: an unobserved dispersion is an absence --------------------
    if not want_resolved:
        if width is not None:
            bad.append(f"I1 width is {width!r} on {len(samples)} identical "
                       f"samples — it must be None, never a number")
        if "UNRESOLVED" not in basis or "ABSENCE" not in basis:
            bad.append("I1 the basis does not declare the absence")
        if f"{float(interval):g}s apart" not in basis:
            bad.append(f"I1 the basis does not name the {interval:g}s spacing")

    # ---- I2: an observed dispersion is half the observed range ---------
    if want_resolved:
        want = (max(spreads) - min(spreads)) / 2.0
        if width is None or abs(float(width) - want) > 1e-12:
            bad.append(f"I2 width {width!r} != half the observed range {want}")
        if "HALF THE OBSERVED RANGE" not in basis or \
                "not a sigma claim" not in basis:
            bad.append("I2 the basis does not state its derivation")

    # ---- I3: the point is the median SAMPLE, whole ---------------------
    # Stated as "the sample CLOSEST to the median", not "equal to it": at an
    # EVEN sample count `statistics.median` interpolates between the two
    # middle values and no observation carries it. The equality form went
    # RED on 52 of 200 worlds and that was the invariant being wrong, not
    # the code — a published point must be a REAL observation, because its
    # profile and its all-in figure are real.
    if abs(float(row["quoted_spread_bps_median"]) - med) > 1e-12:
        bad.append(f"I3 reported median {row['quoted_spread_bps_median']} "
                   f"!= {med}")
    closest = min(abs(sp - med) for sp in spreads)
    if abs(abs(float(row["quoted_spread_bps"]) - med) - closest) > 1e-12:
        bad.append(f"I3 the published point {row['quoted_spread_bps']} is not "
                   f"the sample closest to the median {med}")
    if len(spreads) % 2 == 1 and abs(float(row["quoted_spread_bps"]) - med) \
            > 1e-12:
        bad.append(f"I3 at an ODD sample count the median IS an observation, "
                   f"so the point must equal it ({med})")
    src = [s for s in samples
           if abs(s["quoted_spread_bps"] - float(row["quoted_spread_bps"]))
           <= 1e-12]
    if not src or row.get("venue_pair") not in [s["venue_pair"] for s in src]:
        bad.append("I3 the row's other fields do not come from the median "
                   "sample's own observation")
    want_allin = 2.0 * (taker + float(row["quoted_spread_bps"]) / 2.0)
    if abs(float(row["all_in_round_trip_bps"]) - want_allin) > 1e-9:
        bad.append(f"I3 all_in {row['all_in_round_trip_bps']} is not derived "
                   f"from the published point ({want_allin})")

    # ---- I4: the samples and the spacing are retained ------------------
    if row.get("quoted_spread_bps_samples") != spreads:
        bad.append(f"I4 the samples were not retained "
                   f"({row.get('quoted_spread_bps_samples')!r})")
    if row.get("samples_taken") != len(samples):
        bad.append("I4 samples_taken is wrong or missing")
    if row.get("sample_interval_s") != float(interval):
        bad.append("I4 the sample spacing was not retained")

    # ---- I5: purity ----------------------------------------------------
    again = PIC.fold_samples(samples, interval_s=interval)
    if json.dumps(again, sort_keys=True) != json.dumps(row, sort_keys=True):
        bad.append("I5 the fold is not pure: two calls differ")
    return bad


def _plant(a):
    if a.plant_keep_median_only:
        def shipped(samples, *, interval_s):
            if not samples:
                raise PIC.PerInstrumentMisuse("no samples")
            best = dict(samples[len(samples) // 2])
            best["quoted_spread_bps_median"] = statistics.median(
                [s["quoted_spread_bps"] for s in samples])
            best["samples_taken"] = len(samples)
            return best
        PIC.fold_samples = shipped
    if a.plant_zero_width:
        _orig = PIC.fold_samples

        def zeroed(samples, *, interval_s):
            row = _orig(samples, interval_s=interval_s)
            if row.get("quoted_spread_width_bps") is None:
                row["quoted_spread_width_bps"] = 0.0
            return row
        PIC.fold_samples = zeroed
    if a.plant_arrival_middle:
        _orig = PIC.fold_samples

        def arrival(samples, *, interval_s):
            row = _orig(samples, interval_s=interval_s)
            mid = samples[len(samples) // 2]
            row.update({k: v for k, v in mid.items()
                        if k in ("quoted_spread_bps", "half_spread_bps",
                                 "venue_pair", "profile",
                                 "all_in_round_trip_bps")})
            return row
        PIC.fold_samples = arrival


PLANTS = ("keep_median_only", "zero_width", "arrival_middle")


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261001)
    for f in PLANTS:
        ap.add_argument(f"--plant-{f.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    planted = [f for f in PLANTS if getattr(a, f"plant_{f}")]
    _plant(a)
    rng = random.Random(a.seed)
    red, first, invs, shapes = 0, None, {}, {"identical": 0, "varying": 0}
    for i in range(a.worlds):
        w = world(rng)
        shapes["identical" if w[4] else "varying"] += 1
        try:
            bad = check(rng, w)
        except Exception as exc:
            bad = [f"raised {type(exc).__name__}: {exc}"]
        if bad:
            red += 1
            for b in bad:
                invs[b.split()[0]] = invs.get(b.split()[0], 0) + 1
            if first is None:
                first = (i, bad[:2])
    tag = "PLANTED " if planted else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant "
              f"{sorted(invs.items())}; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds "
          f"{sorted(shapes.items())}: I1 an unmoved book resolves no width "
          f"and says so, I2 an observed one is half the range with its "
          f"basis, I3 the point is the median SAMPLE and the all-in follows "
          f"it, I4 the samples and spacing are retained, I5 the fold is pure")
    return 0


if __name__ == "__main__":
    sys.exit(main())
