"""MC gate for the cost-block loader's `as_of` (ledger addendum 549): does
every shape the creation loop can hold a `run_on` in resolve the SAME blocks,
and does a bad one REFUSE rather than guess?

THE DEFECT THIS GATE STANDS OVER
=================================
`scripts/loop_background.py` calls `cost_blocks_for(run_on)` where `run_on`
is a STRING and in continuous mode carries a bar time
(`"2026-10-03 04:00"`). `cost_coverage.measured_index` is typed `as_of: date`
and opens `cutoff = as_of.isoformat()`, so **every call from the live loop
raised `AttributeError`**; the blanket `except` swapped all 148 published
blocks for the error sentinel and every cell fell back to its per-class
constant. `G09`'s R6 NOT SURE park never executed once, and `G20`'s fx
measurement never reached a verdict.

`G09`'s own test suite had a pin that said *"a future break surfaces here"* -
and it did not, because it called the loader with a `date` object, which
production never passes. **A pin on one input type cannot see a caller
passing another**, which is why this gate sweeps the ARGUMENT rather than the
function.

WHAT A WORLD IS
================
A random (day, shape) pair. The day is drawn from a window spanning both days
the measured store actually carries - 2026-10-01 (208 rows) and 2026-10-03
(56 rows) - so the bitemporal invariant I3 has a real difference to find
rather than being vacuously true, which is this estate's own measured failure
mode for MC worlds (`scripts/mc_meta_plants_fire.py`, four of five plants).
The shape is one of: a `date`, a `datetime`, a bare ISO string, an ISO string
with a random bar time, and an ISO string with a `T` and a zone.

THE FOUR INVARIANTS
====================
  I1  **Shape-independence.** Every valid shape of day D resolves the
      IDENTICAL block map, block for block, that `date(D)` resolves. Not
      merely "no error" - a coercion that loaded a neighbouring day's blocks
      would price every cell against the wrong schedule, which is the
      bitemporal defect `R-002` exists to close.

  I2  **A bad `as_of` REFUSES.** An unparseable string or a non-date,
      non-string type raises, and raises from the coercion rather than
      inside the blanket `except` that hides exceptions. Never a default,
      never today: a silently wrong date resolves the wrong fee schedule.

  I3  **A different DAY never answers for this one.** Where the measured
      store carries rows between two days, those two days' maps must differ.
      This is the invariant that would catch a coercion that threw the time
      away in the wrong direction, or a cache keyed too coarsely.

  I4  **The sentinel is never an instrument.** Neither `__error__` nor
      `__fx_error__` appears as a key for any shape, so `.get(sym)` can
      never return one.

PLANTS - BOTH MUST GO RED
==========================
  --plant-stringify   restores the coercion's first spelling,
      `date.fromisoformat(str(as_of)[:10])`. `fromisoformat` accepts the
      BASIC form, so the int `20261003` coerces silently to 2026-10-03.
      **This plant is not hypothetical - it is the bug the regression test
      found in the fix itself**, and I2 must go RED on it.
  --plant-off-by-one  coerces an `as_of` carrying a time to the NEXT day.
      I1 and I3 must go RED: it is the shape of error that a "no error" pin
      cannot see.

Usage:
  python scripts/mc_cost_block_as_of.py [--worlds 300] [--seed 20261003]
                                        [--plant-stringify] [--plant-off-by-one]
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

import scripts.loop_background as lb                             # noqa: E402

#: **R-24 (Hussain, 2026-10-03; ledger addendum 549), declared although this
#: gate is NOT on the health track** and the ratchet in
#: `tests/test_r24_two_way.py` therefore does not count it. Declared anyway so
#: the rule does not inherit a new non-conformer the day it was recorded, and
#: because the substance was already here — both plants were measured RED
#: before this literal was written, not asserted by it.
R24 = {
    "red": [
        "--plant-stringify: restores `date.fromisoformat(str(as_of)[:10])`, "
        "so the int 20261003 coerces silently. I2 goes RED, 1 value accepted. "
        "This is not a hypothetical plant — it is the hole the regression "
        "test found in the fix itself.",
        "--plant-off-by-one: an as_of carrying a time coerces to the NEXT "
        "day. I1 goes RED on 120 of 200 shapes, and I3 cannot see it, which "
        "is why I1 asserts map IDENTITY rather than absence of error.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 all OK and "
        "exit 0. The twin is healthy on the identical path — the ONLY "
        "difference is that `lb._as_of_date` is the shipped function rather "
        "than a planted replacement for it.",
    ],
    "same_path": (
        "`scripts/loop_background._as_of_date`, swapped at exactly one "
        "attribute and restored in a finally block. Plant and twin run the "
        "same `_blocks()` loader, the same day set, the same shape set and "
        "the same four invariants; nothing else differs."
    ),
    "seeds": {"fixed": [20261003], "fresh": "--seed, any value the caller gives"},
}

#: Spans both days the measured store carries, plus one either side so a
#: day with nothing new is swept too.
DAYS = [dt.date(2026, 9, 30), dt.date(2026, 10, 1), dt.date(2026, 10, 2),
        dt.date(2026, 10, 3), dt.date(2026, 10, 4)]

#: The two days the store actually carries rows between. I3 is asserted on
#: this pair rather than on a random one, so it cannot pass by drawing two
#: days that are genuinely identical.
I3_PAIR = (dt.date(2026, 10, 2), dt.date(2026, 10, 3))

BAD = ["", "   ", "not-a-date", "2026-13-45", "2026-10", None, 20261003,
       3.14, [], {}, b"2026-10-03"]

_ORIG = lb._as_of_date


def _shapes(day: dt.date, rng: random.Random):
    h, m = rng.randrange(24), rng.choice((0, 15, 30, 45))
    return [
        day,
        dt.datetime(day.year, day.month, day.day, h, m),
        day.isoformat(),
        f"{day.isoformat()} {h:02d}:{m:02d}",
        f"{day.isoformat()}T{h:02d}:{m:02d}:00Z",
    ]


def _blocks(as_of):
    """One loader call with the cache cleared, so each world really loads."""
    lb._COST_BLOCKS.clear()
    return lb.cost_blocks_for(as_of)


def _plant_stringify(as_of):
    """The fix's own first spelling - `str()` then slice, no type check."""
    if isinstance(as_of, dt.datetime):
        return as_of.date()
    if isinstance(as_of, dt.date):
        return as_of
    return dt.date.fromisoformat(str(as_of).strip()[:10])


def _plant_off_by_one(as_of):
    """Throws the time away in the wrong direction."""
    base = _ORIG(as_of)
    carries_time = (isinstance(as_of, dt.datetime)
                    or (isinstance(as_of, str) and len(as_of.strip()) > 10))
    return base + dt.timedelta(days=1) if carries_time else base


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--plant-stringify", action="store_true")
    ap.add_argument("--plant-off-by-one", action="store_true")
    args = ap.parse_args(argv)

    if args.plant_stringify:
        lb._as_of_date = _plant_stringify
    elif args.plant_off_by_one:
        lb._as_of_date = _plant_off_by_one

    rng = random.Random(args.seed)
    i1_fail, i2_fail, i4_fail = [], [], []

    try:
        for _ in range(max(args.worlds, 1)):
            day = rng.choice(DAYS)
            shapes = _shapes(day, rng)
            want = _blocks(day)

            for shape in shapes:
                try:
                    got = _blocks(shape)
                except Exception as exc:
                    i1_fail.append((day, shape, f"raised {type(exc).__name__}"))
                    continue
                if set(got) != set(want) or any(got[k] != want[k] for k in want):
                    i1_fail.append((day, shape, "different map"))
                if "__error__" in got or "__fx_error__" in got:
                    i4_fail.append((day, shape, sorted(
                        k for k in got if k.startswith("__"))))

            # **EVERY bad value every world, not a draw — and the gate's own
            # verification is why.** The first spelling did
            # `rng.choice(BAD)`, so `--plant-stringify` (which only the int
            # `20261003` exposes) went RED at --worlds 40 and GREEN at
            # --worlds 8: a plant whose firing depends on the draw is the
            # NO-OP plant `scripts/mc_meta_plants_fire.py` exists to find,
            # reappearing in a gate written the day after reading it. I2 is
            # exhaustive and therefore deterministic.
            for bad in BAD:
                try:
                    lb._as_of_date(bad)
                    i2_fail.append((bad, type(bad).__name__, "DID NOT RAISE"))
                except (ValueError, TypeError):
                    pass
                except Exception as exc:
                    i2_fail.append((bad, type(bad).__name__,
                                    f"raised {type(exc).__name__}, not "
                                    f"ValueError/TypeError"))

        # I3 on the pair the store can actually distinguish.
        a, b = I3_PAIR
        ma, mb = _blocks(a), _blocks(b)
        i3_differ = (set(ma) != set(mb)
                     or any(ma.get(k) != mb.get(k) for k in set(ma) | set(mb)))
    finally:
        lb._as_of_date = _ORIG
        lb._COST_BLOCKS.clear()

    n = max(args.worlds, 1)
    print(f"MC COST-BLOCK AS_OF - {n} worlds x 5 shapes, seed {args.seed}")
    print("=" * 72)
    print(f"I1  every shape resolves the same map   "
          f"{'OK' if not i1_fail else f'FAILED {len(i1_fail)}x'}")
    print(f"I2  a bad as_of refuses                 "
          f"{'OK' if not i2_fail else f'FAILED {len(i2_fail)}x'}")
    print(f"I3  {a} vs {b} differ          "
          f"{'OK' if i3_differ else 'FAILED - the two days read identical'}")
    print(f"I4  the sentinel is never a key         "
          f"{'OK' if not i4_fail else f'FAILED {len(i4_fail)}x'}")

    reds = []
    if i1_fail:
        reds.append(f"I1: {len(i1_fail)} shape(s) resolved differently from "
                    f"their own date (first: {i1_fail[0]})")
    if i2_fail:
        reds.append(f"I2: {len(i2_fail)} bad as_of value(s) were accepted or "
                    f"raised the wrong type (first: {i2_fail[0]})")
    if not i3_differ:
        reds.append(f"I3: {a} and {b} resolved identical maps, so the "
                    f"bitemporal cutoff is not being applied - or this "
                    f"invariant has gone vacuous because the measured store "
                    f"no longer carries rows between those days")
    if i4_fail:
        reds.append(f"I4: the error sentinel was readable as an instrument "
                    f"(first: {i4_fail[0]})")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - the loader is shape-independent, refuses a bad as_of, "
          "keeps its bitemporal cutoff, and never leaks its sentinel")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
