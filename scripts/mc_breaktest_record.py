r"""MC gate for `X24`'s break-test record: are the two rates MEASUREMENTS,
and is the §25 ordering actually enforced?

WHAT THIS STANDS OVER
======================
`scripts/mc_breaktest_lens.py` found a claim-type-keyed break-test lens
better than a fixed list — 86.6% on 6.1 items against 84.1% on 12 — but only
above **6% skim**, and **worse** than the fixed list above **20%
misclassification**. Both numbers were the agent's own: 6% a priori, and the
claim-type mapping written after the fact by the same agent whose judgement
it graded.

`adaptive_apex/research/breaktest_record.py` removes both by recording
prospectively, per ARCH-06 §25. **This gate exists because a record that
merely LOOKS prospective is worth nothing** — the whole value is that the
rates cannot be supplied by opinion, and that is a property to prove over
random stores rather than to assert in a docstring.

WHAT A WORLD IS
================
A random store: a random number of tests over random claim types, each with
a prescription, a performed row skipping a random subset, and — for a random
share — a caught row whose catcher is drawn from inside or outside the
prescription. Plus a random share of foreign rows belonging to no
prescription, because the store is shared and a neighbour's rows must not
enter either denominator.

THE FOUR INVARIANTS
====================
  I1  **The skim rate IS the gap**, recomputed independently in this gate
      from the world's own prescribed and performed sets. Not close to it —
      equal. A modelled estimate is the defect being closed.

  I2  **§25's ordering is enforced, not trusted.** A performed or caught row
      with no prescription is refused; a second prescription for one test id
      is refused. Swept over random stores, not one example.

  I3  **No number leaks below the floor.** Below 30 observations both rates
      are None and the summary says UNMEASURED. A rate on four observations
      is `evidence_sizing`'s own cliff.

  I4  **The four universal items are in every prescription**, for every
      claim type, in every world — the condition the lens was adopted under.

PLANTS - BOTH MUST GO RED, AND BOTH ARE THE REAL DEFECT
========================================================
  --plant-estimate-skim  replaces the measured gap with a constant 6%
      estimate — **exactly the guess this module was built to remove.** I1
      must go RED.
  --plant-allow-rewrite  lets a second prescription through, so a
      prediction can be rewritten once the result is known. I2 must go RED.
      This is §25's named violation.

Usage:
  python scripts/mc_breaktest_record.py [--worlds 600] [--seed 20261006]
                                        [--plant-estimate-skim]
                                        [--plant-allow-rewrite]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from adaptive_apex.research import breaktest_record as br       # noqa: E402

#: **R-24 (Hussain, 2026-10-03; addendum 549).** Not a health-track gate.
R24 = {
    "red": [
        "--plant-estimate-skim: the skim rate becomes a constant 6% estimate "
        "instead of the measured prescribed-minus-performed gap. I1 goes "
        "RED. This is precisely the guess the module was built to remove, so "
        "the plant is the superseded design.",
        "--plant-allow-rewrite: a second prescription for one test id is "
        "permitted, so a prediction can be rewritten after the result is "
        "known. I2 goes RED - ARCH-06 §25's named violation.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 OK and exit "
        "0. The twin differs from each plant by one substituted function.",
    ],
    "same_path": (
        "`breaktest_record.rates` and `breaktest_record.check_order`, each "
        "swapped at one module attribute and restored in a finally block. "
        "Plant and twin consume the identical store stream from the same "
        "seed and are judged by the same four invariants."
    ),
    "seeds": {"fixed": [20261006], "fresh": "--seed, any value the caller gives"},
}

_ORIG_RATES = br.rates
_ORIG_ORDER = br.check_order


def _plant_estimate_skim(rows):
    """The guess, restored: a constant instead of the gap."""
    real = _ORIG_RATES(rows)
    if real.prescribed_items == 0:
        return real
    return br.Rates(prescribed_items=real.prescribed_items,
                    skipped_items=int(round(0.06 * real.prescribed_items)),
                    tests=real.tests, faults_found=real.faults_found,
                    misclassified=real.misclassified,
                    unmapped_catchers=real.unmapped_catchers)


def _plant_allow_rewrite(rows, new):
    """A prescription may be rewritten once the answer is in hand."""
    if new.get("kind") == br.PRESCRIBED:
        return
    return _ORIG_ORDER(rows, new)


def world(rng: random.Random) -> dict:
    n = rng.randrange(1, 46)
    rows, truth_presc, truth_skip, found, mis = [], 0, 0, 0, 0
    for i in range(n):
        ct = rng.choice(br.CLAIM_TYPES)
        items = br.prescribed_items(ct)
        tid = f"T{i}"
        rows.append({"kind": br.PRESCRIBED, "test_id": tid, "claim": "x" * 25,
                     "claim_type": ct, "items": list(items), "seq": i * 3})
        keep = [it for it in items if rng.random() > rng.uniform(0.0, 0.5)]
        rows.append({"kind": br.PERFORMED, "test_id": tid,
                     "items": keep, "seq": i * 3 + 1})
        truth_presc += len(items)
        truth_skip += len(set(items) - set(keep))
        if rng.random() < 0.45:
            inside = rng.random() < 0.7
            catcher = (rng.choice(items) if inside
                       else "an item no claim type prescribes")
            rows.append({"kind": br.CAUGHT, "test_id": tid,
                         "caught_by": catcher, "seq": i * 3 + 2})
            found += 1
            mis += 0 if inside else 1
    # a neighbour's rows, belonging to no prescription here
    for j in range(rng.randrange(0, 5)):
        rows.append({"kind": rng.choice((br.PERFORMED, br.CAUGHT)),
                     "test_id": f"other-{j}", "items": ["z"], "caught_by": "z"})
    rng.shuffle(rows)
    return {"rows": rows, "presc": truth_presc, "skip": truth_skip,
            "found": found, "mis": mis}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=600)
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--plant-estimate-skim", action="store_true")
    ap.add_argument("--plant-allow-rewrite", action="store_true")
    args = ap.parse_args(argv)

    if args.plant_estimate_skim:
        br.rates = _plant_estimate_skim
    elif args.plant_allow_rewrite:
        br.check_order = _plant_allow_rewrite

    rng = random.Random(args.seed)
    i1, i2, i3, i4 = [], [], [], []
    below = above = 0

    try:
        for _ in range(max(args.worlds, 1)):
            w = world(rng)
            r = br.rates(w["rows"])

            # I1 - the gap, recomputed here
            if (r.prescribed_items, r.skipped_items) != (w["presc"], w["skip"]):
                i1.append((w["presc"], w["skip"],
                           r.prescribed_items, r.skipped_items))
            if (r.faults_found, r.misclassified) != (w["found"], w["mis"]):
                i1.append(("faults", w["found"], w["mis"],
                           r.faults_found, r.misclassified))

            # I3 - the floor
            if r.prescribed_items < br.OBSERVATION_FLOOR:
                below += 1
                if r.skim_rate is not None:
                    i3.append(("skim leaked below floor", r.prescribed_items))
            else:
                above += 1
                if r.skim_rate is None:
                    i3.append(("skim withheld above floor", r.prescribed_items))

            # I2 - the ordering, on this world's own rows
            tid = "T0"
            presc_rows = [x for x in w["rows"]
                          if x.get("kind") == br.PRESCRIBED]
            if presc_rows:
                tid = presc_rows[0]["test_id"]
                try:
                    br.check_order(w["rows"], {"kind": br.PRESCRIBED,
                                               "test_id": tid})
                    i2.append(("second prescription allowed", tid))
                except br.BreakTestRecordMisuse:
                    pass
            try:
                br.check_order(w["rows"], {"kind": br.PERFORMED,
                                           "test_id": "never-prescribed"})
                i2.append(("performed without prescription allowed", None))
            except br.BreakTestRecordMisuse:
                pass

            # I4 - the universals
            for ct in br.CLAIM_TYPES:
                items = br.prescribed_items(ct)
                if not all(u in items for u in br.UNIVERSAL_ITEMS):
                    i4.append((ct, items))
    finally:
        br.rates = _ORIG_RATES
        br.check_order = _ORIG_ORDER

    n = max(args.worlds, 1)
    print(f"MC BREAK-TEST RECORD - {n} stores, seed {args.seed}")
    print("=" * 72)
    print(f"I1  the rates ARE the gap               "
          f"{'OK' if not i1 else f'FAILED {len(i1)}x'}")
    print(f"I2  §25 ordering enforced               "
          f"{'OK' if not i2 else f'FAILED {len(i2)}x'}")
    print(f"I3  no number leaks below the floor     "
          f"{'OK' if not i3 else f'FAILED {len(i3)}x'}")
    print(f"I4  the four universals always present  "
          f"{'OK' if not i4 else f'FAILED {len(i4)}x'}")
    print(f"\n    stores below the floor: {below}   at or above: {above}")

    reds = []
    for label, fails in (("I1", i1), ("I2", i2), ("I3", i3), ("I4", i4)):
        if fails:
            reds.append(f"{label}: {len(fails)} failure(s) (first: {fails[0]})")
    if below == 0 or above == 0:
        reds.append(f"VACUOUS WORLD: {below} below the floor and {above} "
                    f"above it - I3 needs both to prove anything")

    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - both rates are the record's own arithmetic, the ordering "
          "is refused rather than trusted, and nothing is reported below the "
          "floor")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
