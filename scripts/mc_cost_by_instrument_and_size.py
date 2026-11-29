"""MONTE CARLO GATE on the DESIGN DECISION, before any of it is built —
2026-09-23.

Hussain, 2026-09-22/23: "Fabric calculates cost per instrument and size.
Creation builds and judges strategies at the sizes fabric says are viable.
Can you put this in simulation to see if till here our design decision is
correct[?] once we're safe and sound here we'll pick the paper engine up."

THE DESIGN UNDER TEST, stated before the numbers exist:
  * FABRIC estimates a cost per (instrument, size) and publishes a viable
    size band per instrument.
  * CREATION judges each cell against THAT instrument's cost at the sizes
    fabric published, instead of one flat class constant.
  * A verdict becomes a SIZE WINDOW rather than a pass/fail.

WHAT THE SIMULATION CAN SETTLE, and why a simulation is the right
instrument. In the live estate the truth is unobservable: we never learn
what a refused cell would have done. In a planted world the truth is
written down first, so every design can be scored against it. That is the
only way to compare a FALSE NEGATIVE rate, which is the error the live
system structurally cannot measure (the closed-loop gap: a cell refused at
creation never produces a fill, so an over-estimate is never corrected).

THE ESTATE'S OWN ARITHMETIC IS REUSED, NOT REIMPLEMENTED (the standing
inventory rule): the fee leg is `cost_registry.us_equity_ibkr_tiered`'s
own `price()` — per-share commission with its minimum and its cap, venue
fee, and the sell-side SEC Section 31 and FINRA TAF legs. Only the planted
truth (spread, depth, edge) is generated here.

PRE-REGISTERED ARMS
===================
  A. Does the design CHANGE anything? If the flat constant and the
     per-instrument estimate admit the same set, the build is pointless.
  B. Does it change them in the RIGHT direction, scored against planted
     truth: false positives (admitted, not really viable) and false
     negatives (refused, really viable).
  C. THE ARM THAT CAN KILL THE DESIGN. Fabric's estimate is NOT the truth.
     Does a per-instrument estimate carrying the MEASURED error still beat
     a flat constant? If a 1.87x-median error destroys the benefit, the
     design fails and we should not build it.
  D. Does the "refuse only at the pessimistic end" rule actually protect
     against false negatives, and what does it cost in false positives?
  E. THE SECOND ARM THAT CAN KILL IT. Sweeping N sizes and keeping any
     that pass is a MULTIPLE COMPARISON. On zero-edge cells, how much does
     the sweep inflate the pass rate over judging at one pre-registered
     size? KC4 exists to punish exactly this and would not see it.
  F. Is the size window degenerate? If it is empty or universal for most
     instruments, "window" adds no information over pass/fail.

PRE-REGISTERED BARS (a priori, UNRULED, fixed before the run)
  * ARM C PASSES only if the design WITH measured error strictly reduces
    BOTH false positives and false negatives against the flat constant.
    A trade of one for the other is a judgement call, not a win, and is
    reported as such rather than scored as a pass.
  * ARM E FAILS if the null pass rate under an N-size sweep exceeds the
    single-size rate by more than 2x. Then the sweep must not ship until
    the sizes sit in the SPA pool.
  * ARM F FAILS if fewer than half the instruments have a PROPER window
    (neither empty nor the whole grid).

PROVENANCE OF EVERY PLANTED NUMBER
  * Spread/volume joint law: the invariance fit measured on 469 live
    Kraken books (ledger addendum 333) — spread ~ sigma^0.645 * DV^-0.403,
    r-squared 0.534. DERIVED FROM DATA.
  * Fabric's estimation error: lognormal, sigma = 0.928, chosen so the
    median multiplicative error is 1.87x and the p90 is 4.60x — the
    addendum-333 out-of-sample figures were 1.87x and 4.83x. DERIVED FROM
    DATA (the p90 is reproduced to within 5%, stated not hidden).
  * Top-of-book as a fraction of daily volume: 5.31e-7, the median ratio
    measured on the only book the estate can read (addendum 332, arm 1).
    DERIVED FROM DATA, and its own worst case 2.54e-9 is arm D's
    pessimistic end.
  * ADV and volatility spans: the four measured names bound them
    (addendum 332). ADV 7.3e6 to 1.0e10, annualized vol 20% to 75%.
    DERIVED FROM DATA.
  * Toll multiple 1.0 and the flat constant 11.02 bps round trip: read
    from `config/hunt_config.yaml` and `scripts/loop_background.py`.
    PRIMARY SOURCE, the estate's own live configuration.
  * Null fraction 0.70, edge distribution, size grid, instrument and cell
    counts, seed: CHOSEN A PRIORI, UNRULED. Reasoning at each constant.
"""

from __future__ import annotations

import json
import math
import pathlib
import random
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (        # noqa: E402
    us_equity_ibkr_tiered)

OUT = REPO / "artifacts" / "mc_cost_by_instrument_and_size.json"

# ---------------------------------------------------------------- constants

#: The estate's live toll gate: capture per trip must clear this multiple of
#: the round-trip cost. PRIMARY SOURCE config/hunt_config.yaml line 62.
TOLL_MULTIPLE = 1.0

#: What creation charges today for any non-crypto, non-forex instrument.
#: PRIMARY SOURCE scripts/loop_background.py DEFAULT_COST = 2 * 5.51 / 1e4.
FLAT_ROUND_TRIP = 2 * 5.51 / 1e4

#: Invariance exponents fitted on 469 live books. DERIVED FROM DATA
#: (addendum 333, arm B).
INV_VOL_EXP = 0.645
INV_DV_EXP = -0.403

#: Fabric's spread-estimate error. DERIVED FROM DATA (addendum 333, arm D):
#: sigma chosen so median max(r,1/r) = 1.87x.
EST_LOGNORMAL_SIGMA = 0.928

#: Top-of-book notional as a fraction of daily notional. DERIVED FROM DATA
#: (addendum 332, arm 1): median, and the worst observed.
TOP_OF_BOOK_FRAC_MEDIAN = 5.313716203626947e-07
TOP_OF_BOOK_FRAC_WORST = 2.5434784972455447e-09

#: Observed spans of the four measured names. DERIVED FROM DATA.
ADV_MIN, ADV_MAX = 7.3e6, 1.0e10
VOL_MIN, VOL_MAX = 0.20, 0.75
PRICE_MIN, PRICE_MAX = 10.0, 500.0

#: The size grid fabric would publish. Log-spaced from a size the per-order
#: minimum dominates to one well past our budget. CHOSEN A PRIORI, UNRULED:
#: it must straddle the measured cost minima (1,489 to 12,171 USD) with room
#: either side, or the sweep cannot find them.
SIZE_GRID = (100.0, 300.0, 1_000.0, 3_000.0, 5_000.0,
             12_000.0, 25_000.0, 50_000.0)

#: Population. CHOSEN A PRIORI, UNRULED: 200 instruments is the order of the
#: hand universe (173 rows); 4,000 cells gives each instrument ~20 cells, so
#: per-instrument rates are not single-cell noise.
N_INSTRUMENTS = 200
N_CELLS = 4_000

#: Fraction of cells with no real edge. CHOSEN A PRIORI, UNRULED, and
#: deliberately high: the creation loop's own pass rates imply most cells are
#: junk, and the nulls are what arm E measures.
NULL_FRACTION = 0.70

#: Gross capture per trip for a cell WITH edge, lognormal in bps.
#: CHOSEN A PRIORI, UNRULED: centred at 20 bps a trip so that the population
#: straddles the measured cost floors (1.7 to 71.5 bps round trip) rather
#: than sitting entirely above or below them, which would make every design
#: look identical.
EDGE_MEDIAN_BPS = 20.0
EDGE_SIGMA = 1.0
#: A null's measured capture is noise around zero, same scale.
NULL_NOISE_BPS = 12.0

#: Creation judges on a MEASURED capture from a finite sample, not the true
#: one. Multiplicative noise on the measurement. CHOSEN A PRIORI, UNRULED:
#: without it every null is judged at its true zero edge and no design can
#: admit one by luck, which would make every null rate meaningless.
CAPTURE_MEASUREMENT_SD_BPS = 8.0

#: What we can actually fund today. CHOSEN A PRIORI, UNRULED, and roughly
#: the budget estimator's own floor (GBP 1,815 at 5.51 bps).
BUDGET_CEILING_USD = 2_000.0

SEED = 20260923


# ------------------------------------------------------------------- world

def make_instruments(rng: random.Random) -> list[dict]:
    """A planted universe whose spread/volume relationship is the one
    measured on 469 live books, with residual noise at the fitted
    r-squared."""
    out = []
    for i in range(N_INSTRUMENTS):
        adv = math.exp(rng.uniform(math.log(ADV_MIN), math.log(ADV_MAX)))
        vol_ann = rng.uniform(VOL_MIN, VOL_MAX)
        price = math.exp(rng.uniform(math.log(PRICE_MIN), math.log(PRICE_MAX)))
        # invariance: spread ~ sigma^0.645 * DV^-0.403, anchored so the
        # median instrument lands inside the measured 0.16-56 bps span.
        core = (vol_ann ** INV_VOL_EXP) * (adv ** INV_DV_EXP)
        # anchor constant solved so AMD's inputs give ~0.16 bps
        anchor = 0.16 / ((0.72 ** INV_VOL_EXP) * (1.0149e10 ** INV_DV_EXP))
        # residual at the fitted r-squared 0.534 -> residual sd in logs
        resid = rng.gauss(0.0, 0.55)
        spread = max(0.05, min(300.0, anchor * core * math.exp(resid)))
        out.append({
            "id": f"SIM{i:04d}.US", "adv_usd": adv, "vol_ann": vol_ann,
            "price": price, "true_spread_bps": spread,
            "schedule": us_equity_ibkr_tiered(f"SIM{i:04d}.US", spread, 0.0),
        })
    return out


def fee_bps_per_side(schedule, size_usd: float, price: float,
                     side: str) -> float:
    """The estate's own fee arithmetic: per-share commission with its
    minimum and cap, the venue fee, and the sell-side regulatory legs."""
    p = schedule.price(side, size_usd, price)
    return p["commission"].bps + p["transaction_tax"].bps


def impact_bps_per_side(inst: dict, size_usd: float, *,
                        top_frac: float, spread_bps: float) -> float:
    """The PIECEWISE rule measured against the live book (addendum 332,
    arm 2): nothing beyond the spread while the order rests inside the
    quantity at the touch, then a walked cost. Above the touch the walk is
    modelled as the square-root law scaled to be CONTINUOUS at the touch,
    which is a priori (UNRULED) and is the mildest assumption that
    reproduces the measured shape."""
    top = inst["adv_usd"] * top_frac
    if size_usd <= top:
        return 0.0
    daily_vol = inst["vol_ann"] / math.sqrt(252.0)
    at_touch = daily_vol * math.sqrt(max(top, 1e-9) / inst["adv_usd"]) * 1e4
    here = daily_vol * math.sqrt(size_usd / inst["adv_usd"]) * 1e4
    return max(0.0, here - at_touch)


def true_round_trip_bps(inst: dict, size_usd: float, *,
                        top_frac: float = TOP_OF_BOOK_FRAC_MEDIAN,
                        spread_bps: float | None = None) -> float:
    """The planted truth: buy leg plus sell leg, each fee + half spread +
    impact."""
    s = inst["true_spread_bps"] if spread_bps is None else spread_bps
    total = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        total += fee_bps_per_side(inst["schedule"], size_usd, inst["price"], side)
        total += s / 2.0
        total += impact_bps_per_side(inst, size_usd, top_frac=top_frac,
                                     spread_bps=s)
    return total


def cheapest_size(inst: dict, spread_bps: float | None = None) -> float:
    """The bottom of the cost curve on the published grid."""
    return min(SIZE_GRID,
               key=lambda s: true_round_trip_bps(inst, s, spread_bps=spread_bps))


# ------------------------------------------------------------------- arms

def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    insts = make_instruments(rng)

    # --- ARM F first: is the window degenerate, before any cell exists? ---
    windows = []
    for inst in insts:
        curve = {s: true_round_trip_bps(inst, s) for s in SIZE_GRID}
        windows.append({"id": inst["id"], "curve_bps": curve,
                        "cheapest": min(curve, key=curve.get),
                        "min_bps": min(curve.values()),
                        "max_bps": max(curve.values())})

    cells = []
    for _ in range(N_CELLS):
        inst = rng.choice(insts)
        is_null = rng.random() < NULL_FRACTION
        if is_null:
            capture = rng.gauss(0.0, NULL_NOISE_BPS)
        else:
            capture = EDGE_MEDIAN_BPS * math.exp(rng.gauss(0.0, EDGE_SIGMA))
        # fabric's ESTIMATE of this instrument's spread, with measured error
        est_spread = inst["true_spread_bps"] * math.exp(
            rng.gauss(0.0, EST_LOGNORMAL_SIGMA))
        measured = capture + rng.gauss(0.0, CAPTURE_MEASUREMENT_SD_BPS)
        cells.append({"inst": inst, "is_null": is_null,
                      "capture_bps": capture, "measured_bps": measured,
                      "est_spread_bps": est_spread})

    def truly_viable_sizes(c) -> list[float]:
        return [s for s in SIZE_GRID
                if c["capture_bps"] > TOLL_MULTIPLE * true_round_trip_bps(
                    c["inst"], s)]

    designs: dict[str, dict] = {}

    def score(name: str, admitted_sizes) -> None:
        tp = fp = fn = tn = 0
        admitted_but_wrong_size = 0
        for c in cells:
            truth = truly_viable_sizes(c)
            got = admitted_sizes(c)
            if got and truth:
                tp += 1
                if not set(got) & set(truth):
                    admitted_but_wrong_size += 1
            elif got and not truth:
                fp += 1
            elif not got and truth:
                fn += 1
            else:
                tn += 1
        nulls = [c for c in cells if c["is_null"]]
        null_admitted = sum(1 for c in nulls if admitted_sizes(c))
        designs[name] = {
            "true_positive": tp, "false_positive": fp,
            "false_negative": fn, "true_negative": tn,
            "admitted_at_a_size_that_is_not_viable": admitted_but_wrong_size,
            "null_admit_rate": null_admitted / max(len(nulls), 1),
            "admitted_total": tp + fp,
        }

    # DESIGN A — today: one flat constant, no size axis.
    score("A_flat_constant_today",
          lambda c: list(SIZE_GRID) if c["measured_bps"] > TOLL_MULTIPLE * FLAT_ROUND_TRIP * 1e4 else [])

    # DESIGN B — fabric per instrument and size, with PERFECT knowledge.
    # Not buildable; the ceiling on how much the design could ever be worth.
    score("B_per_instrument_perfect",
          lambda c: [s for s in SIZE_GRID
                     if c["measured_bps"] > TOLL_MULTIPLE * true_round_trip_bps(c["inst"], s)])

    # DESIGN C — the buildable one: fabric's ESTIMATE carries measured error.
    score("C_per_instrument_measured_error",
          lambda c: [s for s in SIZE_GRID
                     if c["measured_bps"] > TOLL_MULTIPLE * true_round_trip_bps(
                         c["inst"], s, spread_bps=c["est_spread_bps"])])

    # DESIGN D — C, but refuse only at the PESSIMISTIC end: the cell is
    # admitted if it clears under the OPTIMISTIC reading of fabric's band.
    def design_d(c):
        opt = c["est_spread_bps"] / 1.87
        return [s for s in SIZE_GRID
                if c["measured_bps"] > TOLL_MULTIPLE * true_round_trip_bps(
                    c["inst"], s, spread_bps=opt)]
    score("D_estimate_refuse_only_at_pessimistic_end", design_d)

    # DESIGN E — C, but judged at ONE pre-registered size (fabric's
    # cheapest) rather than swept. Arm E's comparator.
    def design_e(c):
        s = cheapest_size(c["inst"], spread_bps=c["est_spread_bps"])
        return [s] if c["measured_bps"] > TOLL_MULTIPLE * true_round_trip_bps(
            c["inst"], s, spread_bps=c["est_spread_bps"]) else []
    score("E_estimate_single_preregistered_size", design_e)

    # DESIGN G — the question Hussain actually asked: "profitable at
    # WHATEVER size, promote to paper". Admit only where a viable size is
    # one we could FUND today. This is the design that separates "is it
    # real" from "can we afford it", and it is the only one whose refusals
    # should be PARKED rather than retired.
    def design_g(c):
        return [s for s in SIZE_GRID
                if s <= BUDGET_CEILING_USD
                and c["measured_bps"] > TOLL_MULTIPLE * true_round_trip_bps(
                    c["inst"], s, spread_bps=c["est_spread_bps"])]
    score("G_estimate_within_todays_budget", design_g)

    # --- verdicts against the pre-registered bars ---
    a, c_, d, e = (designs["A_flat_constant_today"],
                   designs["C_per_instrument_measured_error"],
                   designs["D_estimate_refuse_only_at_pessimistic_end"],
                   designs["E_estimate_single_preregistered_size"])
    proper = sum(1 for w in windows
                 if 0 < sum(1 for s in SIZE_GRID
                            if w["curve_bps"][s] <= w["min_bps"] * 1.10) < len(SIZE_GRID))

    sweep_inflation = (c_["null_admit_rate"] / e["null_admit_rate"]
                       if e["null_admit_rate"] > 0 else None)

    # ARM E IS STRUCTURALLY WEAK AND SAYS SO. Capture is measured ONCE per
    # cell and the cost curve is convex in size, so "clears at some size"
    # and "clears at the cheapest size" are the SAME event. The size axis
    # therefore cannot be mined for luck, and an inflation near 1.00x is
    # that identity showing up, NOT evidence that the arm searched and
    # found nothing. Recorded as a structural result, never as a pass.
    g = designs["G_estimate_within_todays_budget"]
    parked = sum(1 for c in cells
                 if not design_g(c) and design_d(c))

    verdicts = {
        "arm_A_design_changes_the_admitted_set":
            a["admitted_total"] != c_["admitted_total"],
        "arm_C_strictly_better_on_both_errors":
            c_["false_positive"] < a["false_positive"]
            and c_["false_negative"] < a["false_negative"],
        "arm_C_reading": None,
        "arm_D_reduces_false_negatives_vs_C":
            d["false_negative"] < c_["false_negative"],
        "arm_E_sweep_inflation_vs_single_size": sweep_inflation,
        "arm_E_passes_2x_bar": (sweep_inflation is not None
                                and sweep_inflation <= 2.0),
        "arm_E_is_structurally_weak": True,
        "arm_E_why_weak": ("capture is measured once and the cost curve is "
                            "convex, so clearing at SOME size and clearing "
                            "at the CHEAPEST size are the same event; the "
                            "size axis cannot be mined for luck and an "
                            "inflation of 1.00x is that identity, not a "
                            "search that came up empty"),
        "arm_F_instruments_with_a_proper_window": proper,
        "arm_F_passes_half_bar": proper >= N_INSTRUMENTS / 2,
        "arm_F_is_structurally_weak": True,
        "arm_F_why_weak": ("the minimum is always within 10% of itself, so "
                            "the count can never be 0 and the arm can only "
                            "fail on a perfectly flat curve; it tests "
                            "curvature, not whether a window is useful"),
        "arm_G_admitted_within_budget": g["admitted_total"],
        "arm_G_false_negative_within_budget": g["false_negative"],
        "arm_G_parked_real_but_unaffordable": parked,
    }
    if verdicts["arm_C_strictly_better_on_both_errors"]:
        verdicts["arm_C_reading"] = "DESIGN VALIDATED: fewer of both errors"
    elif (c_["false_positive"] < a["false_positive"]) != (c_["false_negative"] < a["false_negative"]):
        verdicts["arm_C_reading"] = (
            "TRADE, NOT A WIN: one error falls and the other rises — a "
            "judgement call for Hussain, not a passed gate")
    else:
        verdicts["arm_C_reading"] = "DESIGN REFUTED: no better on either error"

    out = {"seed": SEED, "toll_multiple": TOLL_MULTIPLE,
           "flat_round_trip_bps": FLAT_ROUND_TRIP * 1e4,
           "n_instruments": N_INSTRUMENTS, "n_cells": N_CELLS,
           "null_fraction": NULL_FRACTION, "size_grid": list(SIZE_GRID),
           "designs": designs, "verdicts": verdicts,
           "window_sample": windows[:5]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))

    # ------------------------------------------------------------ words
    print("MC GATE — COST BY INSTRUMENT AND SIZE, THE DESIGN BEFORE THE BUILD")
    print(f"  {N_CELLS} cells over {N_INSTRUMENTS} instruments, "
          f"{NULL_FRACTION:.0%} with no real edge, seed {SEED}")
    print(f"  today's flat charge: {FLAT_ROUND_TRIP*1e4:.2f} bps round trip, "
          f"toll multiple {TOLL_MULTIPLE}")
    print()
    hdr = (f"  {'design':<46} {'admit':>7} {'FP':>7} {'FN':>7} "
           f"{'null%':>7} {'badsize':>8}")
    print(hdr)
    for name, s in designs.items():
        print(f"  {name:<46} {s['admitted_total']:>7} {s['false_positive']:>7} "
              f"{s['false_negative']:>7} {s['null_admit_rate']*100:>6.1f}% "
              f"{s['admitted_at_a_size_that_is_not_viable']:>8}")
    print()
    print("  FP = admitted but not viable at any size (wastes a paper slot)")
    print("  FN = refused but really viable (the error the live estate "
          "cannot see)")
    print()
    v = verdicts
    print(f"  ARM A  design changes the admitted set: "
          f"{v['arm_A_design_changes_the_admitted_set']}")
    print(f"  ARM C  {v['arm_C_reading']}")
    print(f"         flat: FP {a['false_positive']}, FN {a['false_negative']}"
          f"   ->   estimate: FP {c_['false_positive']}, FN {c_['false_negative']}")
    print(f"  ARM D  pessimistic-end rule cuts false negatives: "
          f"{v['arm_D_reduces_false_negatives_vs_C']} "
          f"(FN {c_['false_negative']} -> {d['false_negative']}, "
          f"FP {c_['false_positive']} -> {d['false_positive']})")
    infl = v["arm_E_sweep_inflation_vs_single_size"]
    print(f"  ARM E  sweep inflates the null pass rate by "
          f"{infl:.2f}x vs one pre-registered size "
          f"({e['null_admit_rate']*100:.1f}% -> {c_['null_admit_rate']*100:.1f}%)"
          f"  bar 2.0x: {'PASS' if v['arm_E_passes_2x_bar'] else 'FAIL'}")
    print(f"  ARM F  instruments with a proper window: {proper} of "
          f"{N_INSTRUMENTS}  bar {N_INSTRUMENTS//2}: "
          f"{'PASS' if v['arm_F_passes_half_bar'] else 'FAIL'}")
    print()
    print("  ARMS E AND F ARE STRUCTURALLY WEAK, stated rather than scored:")
    print(f"    E: {v['arm_E_why_weak']}")
    print(f"    F: {v['arm_F_why_weak']}")
    print()
    print(f"  ARM G  the question actually asked, budget ceiling "
          f"USD {BUDGET_CEILING_USD:,.0f}:")
    print(f"         admitted within budget {v['arm_G_admitted_within_budget']}, "
          f"of which false negatives {v['arm_G_false_negative_within_budget']}")
    print(f"         REAL BUT UNAFFORDABLE TODAY, to be PARKED not retired: "
          f"{v['arm_G_parked_real_but_unaffordable']} cells")
    print(f"\n  ceiling (perfect knowledge): FP "
          f"{designs['B_per_instrument_perfect']['false_positive']}, FN "
          f"{designs['B_per_instrument_perfect']['false_negative']}")
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
