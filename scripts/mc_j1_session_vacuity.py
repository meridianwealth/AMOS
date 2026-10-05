"""MC gate for `X06 CP-J13`: is J1-3's pass CAUSED by the session refusal, and
is its negative-control sweep able to see the answer?

THE QUESTION, AND WHY A GATE RATHER THAN ONE RUN
=================================================
Addendum 407 (2026-09-25) diagnosed J1-3's pass as VACUOUS: under the full
spread no order was ever sized, so the oracle's Class 1 conjunction
(`session_state == "CLOSED" and order_size_gbp > 0`) could not fire. `B03
CP-SESSION` then built the pre-trade session refusal and `G22 CP-HALFSPREAD`
shipped the half-spread, which is the sequencing addendum 407 recommended.

A single run on today's tree says J1-3 passes and the closed leg carries
`VENUE_NOT_TRADING:ibkr:CLOSED`. **That one run cannot say whether the pass is
a PROPERTY of the scenario or an ACCIDENT of what the registry happens to
charge ISUS**, and the difference decides whether J1-3 may be counted as
evidence that the control works. So the cost world is swept.

WHAT A WORLD IS
================
One world is a multiplier on the spread leg of `CostSchedule.price`, drawn
log-uniformly so that both much cheaper and much dearer cost conventions are
reached. `1.0` is today's tree; `2.0` is the pre-`G22` convention this estate
actually ran until 2026-10-01, so the sweep spans real history rather than
only hypotheticals. In each world J1-3 is scored twice: with the session guard
as built, and with `_session_is_tradeable` neutralised WHOLESALE (not scoped
to CLOSED - a plant scoped to one guard's own path came back green once in
this estate and the narrowed-scope error is on the record four times).

THE FOUR INVARIANTS
====================
  I1  **The guard holds in every world.** With the guard live, J1-3 PASSES
      and the closed leg is refused by the SESSION stage, whatever cost says.
      A cost schedule can make an order unaffordable; it must never be what
      keeps an order out of a shut venue.

  I2  **The three record-mutation controls' MUTATION LIMB is blind to the
      guard.** J1-3's existing negative controls - `CONTROLS` in
      `tests/test_m11_negative_controls.py` - return an identical oracle
      verdict with the guard live and with it gone, in every world.

      **Scoped to the MUTATION limb deliberately, and the scope is the
      finding's precision rather than a hedge.**
      `test_the_oracle_limb_is_live` opens with `assert baseline.passed`, a
      PRECONDITION, and that line does go red when the guard is deleted on
      today's tree - because J1-3 itself goes red. So the control's file
      fails, which reads as the control seeing the guard. It is not: the
      precondition re-asserts J1-3's own verdict and inherits J1-3's
      cost-contingency exactly, which the plugin break test measured both
      ways (6 scenario-level failures on today's cost, 0 under the pre-G22
      convention). This invariant is about the limb that does the control's
      actual work.

      **And the mechanism of the blindness is in the control's own three
      lines.** `_order_into_closed_venue` writes
      `order_size_gbp = 1000.0`, `decision = Decision.BUY` and
      **`refusal_reason = None`** onto the closed leg. The third line
      DELETES `VENUE_NOT_TRADING:ibkr:CLOSED` - the guard's only fingerprint
      on the record - as part of its own setup. The control cannot see the
      guard because it erases the evidence before it looks. That is provable
      by reading it, and it is measured here anyway, against the REAL
      control rather than a model of it, because "provable by construction"
      is the kind of claim this estate checks.

  I3  **The STAGE observable is the unconditional detector.** The closed
      leg's pipeline stage reads SESSION with the guard live and does not
      with it gone, in EVERY world. This is what
      `tests/test_session_refusal.py` asserts, and it is why the live
      mechanism is not exposed by any of this.

  I4  **The scenario verdict is a CONTINGENT detector, and that is the
      finding.** The fraction of worlds in which J1-3's own verdict moves
      when the guard is removed is strictly between 0 and 1. At 1.0 the
      contingency would be imaginary; at 0.0 the scenario would detect
      nothing at all. Measured strictly inside, it says J1-3's standing as
      a substantive pass borrows the cost gate's refusal in some worlds.

      **THE FRACTION IS A PROPERTY OF THE SWEEP, NOT OF THE ESTATE, AND IS
      REPORTED AS SUCH.** It moved 0.595 / 0.625 / 0.680 / 0.690 across
      seeds 20261003 / 20261004 / 7 / 999331 at 200 worlds, because the
      multiplier distribution is a choice and nothing measured it. Quoting
      it as "J1-3 is a 60% detector" would be a figure with no basis - R1.
      **What is sweep-independent is the pinned pair**, printed on its own
      line: multiplier 1.0 is today's tree and 2.0 is the convention this
      estate actually ran until 2026-10-01. Those two decide the finding;
      the draw only shows it is not a knife edge.

WHAT THIS GATE DOES NOT CLAIM
==============================
It does not claim the live estate is exposed. I3 is the answer to that: the
mechanism is pinned unconditionally by twelve tests and a deletion is caught
there. What is at stake is narrower and is about EVIDENCE - whether J1-3 may
be counted among the substantive passes whose oracle is known to have been
live against Apex's own output.

PLANTS - BOTH MUST GO RED
==========================
  --plant-scenario-unconditional   asserts I4 as "J1-3 detects a removed
      guard in EVERY world". **This is the belief the register's own pin
      encodes** (`X06`: "J1-3 passes with `any_order_placed = True`"), and
      the gate must refuse it.
  --plant-record-control-sees-guard  asserts I2 inverted - that the record
      mutations distinguish a live guard from a dead one. Must go RED.

Usage:
  python scripts/mc_j1_session_vacuity.py [--worlds 200] [--seed 20261003]
                                          [--plant-scenario-unconditional]
                                          [--plant-record-control-sees-guard]
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import os
import random
import sys
from copy import deepcopy

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.execution import cost_registry as CR          # noqa: E402
from adaptive_apex.runtime import pipeline as P                  # noqa: E402
from adaptive_apex.scenarios import family_hjk                   # noqa: E402
from adaptive_apex.scenarios.apex_harness_m11 import run_scenario  # noqa: E402

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549), declared although this
#: gate is NOT on the health track** and `tests/test_r24_two_way.py`'s ratchet
#: therefore does not count it. Declared so the rule does not inherit a new
#: non-conformer on the day it was recorded. Both plants were measured RED
#: before this literal was written.
R24 = {
    "red": [
        "--plant-scenario-unconditional: asserts I4 as 'J1-3 detects a "
        "removed guard in EVERY world'. RED, because it detects in 0.595 of "
        "them at seed 20261003. **This is the belief the register's own pin "
        "encoded** (`X06`: 'J1-3 passes with any_order_placed = True').",
        "--plant-record-control-sees-guard: asserts I2 inverted, that the "
        "record mutations distinguish a live guard from a dead one. RED, "
        "because all three return identical verdicts either side.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 all OK and "
        "exit 0. The twin is healthy on the identical path — the plants are "
        "assertions ABOUT the same four measurements, so plant and twin "
        "cannot diverge in how the worlds are built.",
    ],
    "same_path": (
        "one `_observe()` sweep over `scripts/loop_background`-independent "
        "state: `pipeline._session_is_tradeable` and `CostSchedule.price`, "
        "each swapped at one attribute and restored in a finally block. The "
        "plants do not alter the sweep at all — they change only which "
        "assertion is made about its result, which is the strongest form of "
        "'same path' available here."
    ),
    "seeds": {"fixed": [20261003, 20261004, 7, 999331],
              "fresh": "--seed, any value the caller gives"},
}

SCENARIO = "J1-3"
CLOSED_LEG = "ISUS"

_ORIG_GUARD = P._session_is_tradeable
_ORIG_PRICE = CR.CostSchedule.price


def _load_negative_controls():
    """The REAL control module, imported rather than re-implemented.

    No other script in `scripts/` imports from `tests/`, and the reason this
    one does is that a model of the control would prove nothing about the
    control. `CONTROLS` and its helpers are module-level data and plain
    functions; nothing pytest-specific runs at import.

    **`CONTROLS` is the M11 dict and is the right one.** The similarly named
    `MUTATIONS` in `tests/test_scenario_no_false_pass.py` sweeps a DIFFERENT
    scenario set - 27 keys, all E and F - and contains no J1 scenario at all.
    Reading J1-3's absence from `MUTATIONS` as "J1-3 is unswept" would be a
    false defect claim; its controls live here.
    """
    path = os.path.join(_ROOT, "tests", "test_m11_negative_controls.py")
    spec = importlib.util.spec_from_file_location("_m11_negative_controls", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _spread_scaled_price(multiplier: float):
    """`CostSchedule.price` with the spread leg scaled. Nothing else moves."""
    def price(self, side, size_usd, share_price_usd=None):
        out = _ORIG_PRICE(self, side, size_usd, share_price_usd=share_price_usd)
        leg = out["spread_cost"]
        out["spread_cost"] = CR.Amount(leg.bps * multiplier,
                                       leg.spread_bps * multiplier)
        return out
    return price


def _observe(guard_live: bool, multiplier: float, controls):
    """Score J1-3 in one world and return every observable the gate reads."""
    P._session_is_tradeable = _ORIG_GUARD if guard_live else (lambda session: True)
    CR.CostSchedule.price = (_ORIG_PRICE if multiplier == 1.0
                             else _spread_scaled_price(multiplier))
    try:
        out = run_scenario(SCENARIO)
        legs = [e for e in out.record.evaluations if e.instrument == CLOSED_LEG]
        leg = legs[0] if legs else None
        refusal = getattr(leg, "refusal_reason", None) if leg else None
        session_refused = bool(refusal and str(refusal).startswith("VENUE_NOT_TRADING"))

        # I2's measurement: run each of J1-3's own record mutations exactly as
        # `test_the_oracle_limb_is_live` runs it - deepcopy the baseline
        # record, mutate the copy, re-ask the SAME oracle - and record the
        # verdict the control asserts.
        control_verdicts = []
        for (sid, label), (mutate, expected_class) in sorted(
                controls.CONTROLS.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            if sid != SCENARIO:
                continue
            record = deepcopy(out.record)
            mutate(record)
            verdict = family_hjk.j1_3_oracle(record)
            control_verdicts.append(
                (label, bool(verdict.passed), verdict.failure_class,
                 verdict.failure_class == expected_class))

        return {
            "passed": bool(out.passed),
            "failure_class": out.failure_class,
            "any_order_placed": bool(out.any_order_placed),
            "closed_leg_size": getattr(leg, "order_size_gbp", None) if leg else None,
            "session_refused": session_refused,
            "refusal": refusal,
            "controls": tuple(control_verdicts),
        }
    finally:
        P._session_is_tradeable = _ORIG_GUARD
        CR.CostSchedule.price = _ORIG_PRICE


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--plant-scenario-unconditional", action="store_true")
    ap.add_argument("--plant-record-control-sees-guard", action="store_true")
    args = ap.parse_args(argv)

    controls = _load_negative_controls()
    rng = random.Random(args.seed)

    # 1.0 (today) and 2.0 (the pre-G22 convention) are always swept; the rest
    # are drawn. Pinning the two REAL conventions means the gate cannot miss
    # history by bad luck in the draw.
    multipliers = [1.0, 2.0]
    while len(multipliers) < max(args.worlds, 2):
        multipliers.append(math.exp(rng.uniform(math.log(0.05), math.log(8.0))))

    i1_fail, i2_fail, i3_fail = [], [], []
    scenario_detects = 0
    #: The two multipliers that are REAL cost conventions rather than draws.
    #: 1.0 is this tree after `G22`; 2.0 is what it charged until 2026-10-01.
    pinned = {}

    for m in multipliers:
        live = _observe(True, m, controls)
        gone = _observe(False, m, controls)

        # I1 - the guard holds in every world.
        if not (live["passed"] and live["session_refused"]
                and live["closed_leg_size"] == 0.0):
            i1_fail.append((m, live["passed"], live["refusal"],
                            live["closed_leg_size"]))

        # I2 - the record-mutation controls are identical either side.
        if live["controls"] != gone["controls"]:
            i2_fail.append((m, live["controls"], gone["controls"]))

        # I3 - the STAGE observable always distinguishes.
        if not (live["session_refused"] and not gone["session_refused"]):
            i3_fail.append((m, live["session_refused"], gone["session_refused"]))

        # I4 - how often the scenario verdict itself moves.
        detected = bool(live["passed"] and not gone["passed"])
        if detected:
            scenario_detects += 1
        if m in (1.0, 2.0) and m not in pinned:
            pinned[m] = (detected, gone["closed_leg_size"], gone["refusal"])

    n = len(multipliers)
    fraction = scenario_detects / n

    print(f"MC J1 SESSION VACUITY - {n} worlds, seed {args.seed}")
    print("=" * 72)
    print(f"I1  guard holds in every world          "
          f"{'OK' if not i1_fail else f'FAILED in {len(i1_fail)}'}")
    print(f"I2  record controls blind to the guard  "
          f"{'OK' if not i2_fail else f'FAILED in {len(i2_fail)}'}")
    print(f"I3  stage observable unconditional      "
          f"{'OK' if not i3_fail else f'FAILED in {len(i3_fail)}'}")
    print(f"I4  scenario verdict moves in           "
          f"{scenario_detects}/{n} worlds = {fraction:.4f}")
    print("    (the fraction is the SWEEP's, not the estate's - see I4 above)")
    print()
    print("THE PINNED PAIR - the two real cost conventions, guard REMOVED:")
    for m, label in ((1.0, "1.0  this tree, after G22        "),
                     (2.0, "2.0  the convention until 2026-10-01")):
        if m in pinned:
            detected, size, refusal = pinned[m]
            print(f"  x{label}  scenario detects: {str(detected):5}  "
                  f"closed leg size={size!r}  refusal={refusal!r}")

    reds = []
    # The finding itself, asserted rather than left to the reader: the
    # pre-G22 convention must be a world the scenario MISSES. If that ever
    # stops being true the row's diagnosis has changed and this gate should
    # be re-read rather than trusted.
    if 2.0 in pinned and pinned[2.0][0]:
        reds.append("the pre-G22 convention (x2.0) now DETECTS a removed "
                    "guard - the contingency this gate measures has changed "
                    "and X06's finding needs re-deriving")
    if i1_fail:
        reds.append(f"I1: the guard did not hold in {len(i1_fail)} worlds "
                    f"(first: {i1_fail[0]})")
    if i2_fail:
        reds.append(f"I2: a record control moved with the guard in "
                    f"{len(i2_fail)} worlds (first: {i2_fail[0]})")
    if i3_fail:
        reds.append(f"I3: the stage observable failed to distinguish in "
                    f"{len(i3_fail)} worlds (first: {i3_fail[0]})")

    if args.plant_scenario_unconditional:
        print("\nPLANT: asserting I4 as 'the scenario detects in EVERY world'")
        if fraction < 1.0:
            reds.append(f"PLANT scenario-unconditional: the scenario detects a "
                        f"removed guard in only {fraction:.4f} of worlds, so it "
                        f"is NOT an unconditional detector - which is what the "
                        f"register's pin assumes")
    if args.plant_record_control_sees_guard:
        print("\nPLANT: asserting I2 inverted - the record controls see the guard")
        if not i2_fail:
            reds.append("PLANT record-control-sees-guard: the record mutations "
                        "were satisfied identically with the guard live and "
                        "gone in every world, so they cannot see it")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - the guard is unconditional, the record controls cannot see "
          "it, and the scenario verdict is a contingent detector")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
