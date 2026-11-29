r"""MC gate for `G13 CP-ASSET-CLASS`: the schedule decides, the suffix falls back.

    python scripts/mc_asset_class.py [--worlds 4000] [--seed 20260926]
    python scripts/mc_asset_class.py --plant-suffix-first
    python scripts/mc_asset_class.py --plant-two-way-ternary
    python scripts/mc_asset_class.py --plant-default-to-equity

WHY A GATE FOR A CLASSIFIER
=============================
Because the estate had two of them, of different arity, and the disagreement was
invisible until someone counted. Measured 2026-09-26 off
`data/tester/registry.jsonl`: the two-way ternary mis-classified four of the
paper book's strategy slots, charging three registered fx crosses **5.51 bps a
side against fx's 29.45** — and the four-way suffix parse it would have been
replaced by returns **None for BTC-USD, XRP-USD and ISUS**, none of which carries
a vendor suffix.

So the interesting inputs are the ones no hand-written test enumerates: a
registered instrument whose suffix says something ELSE, an unregistered one whose
suffix is all there is, and one with neither.

INVARIANTS
============
  I1  a REGISTERED instrument resolves to its SCHEDULE's declared class, whatever
      its suffix says or fails to say
  I2  an UNREGISTERED instrument resolves by suffix — the 120 targeted rows the
      registry does not cover depend on this
  I3  neither registered nor suffixed returns None, and NOTHING defaults to
      equity
  I4  a class with no entry in `SIDE_COST_BY_CLASS` yields no cost — commodity
      is the live case, and an invented fee is an invented result
  I5  the retired two-way ternary is measurably WRONG on the drawn population,
      and the gate reports by how much rather than asserting it was bad

PLANTS — each must go RED
==========================
  --plant-suffix-first       the suffix beats the schedule, so BTC-USD, XRP-USD
                             and ISUS return None and BLOCK
  --plant-two-way-ternary    the retired classifier, restored
  --plant-default-to-equity  None becomes "equity" — the ternary's real sin
"""
from __future__ import annotations

import argparse
import os
import random
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402
from adaptive_apex.testing import asset_access as aa                      # noqa: E402

REGISTERED = [(s.instrument_id, s.asset_class)
              for s in build_default_registry().schedules if s.asset_class]


def _disagreeing_registry():
    """A registry whose schedules DISAGREE with the suffix parse.

    **WITHOUT THIS, PRECEDENCE IS UNOBSERVABLE, and the gate found that out the
    hard way.** `--plant-suffix-first` did not fire on the real registry, because
    wherever a schedule and a suffix both answer they AGREE today — asserted, in
    fact, by `test_the_two_classifiers_agree_wherever_both_can_answer`. So
    "schedule first" and "suffix first" were observationally identical and the
    plant was incoherent, in the same way an earlier gate's `--plant-approx` was.

    The disagreement is not hypothetical. `PAXG-USD` and `XAUT-USD` sit on the
    live targeting table and are tokenised GOLD: the ticker looks crypto and the
    asset is a commodity. A schedule is the only thing that can say so.
    """
    from adaptive_apex.execution.cost_registry import CostRegistry, CostSchedule
    base = next(s for s in build_default_registry().schedules
                if s.instrument_id == "BTC-USD")
    reg = CostRegistry()
    cases = []
    for inst, declared in (("TGOLD.CC", "commodity"),    # tokenised gold
                           ("TEQ.CC", "equity"),          # tokenised equity
                           ("WRAP.FOREX", "crypto")):     # a wrapped stablecoin
        s = CostSchedule(**dict(base.__dict__))
        s.instrument_id = inst
        s.asset_class = declared
        reg.register(s)
        cases.append((inst, declared))
    return reg, cases


DISAGREE_REG, DISAGREE_CASES = _disagreeing_registry()
SUFFIXES = {".CC": "crypto", ".FOREX": "fx", ".COMM": "commodity",
            ".US": "equity", ".PA": "equity", ".AS": "equity", ".L": "equity"}


def world(rng: random.Random) -> dict:
    pick = rng.random()
    stem = "".join(rng.choice(string.ascii_uppercase) for _ in range(rng.randrange(2, 7)))
    if pick < 0.15:
        # THE CASE THAT MAKES PRECEDENCE OBSERVABLE: the schedule and the suffix
        # disagree, so only a resolver that prefers the schedule gets it right.
        inst, want = rng.choice(DISAGREE_CASES)
        return {"instrument": inst, "want": want, "kind": "disagreeing"}
    if pick < 0.45:
        inst, want = rng.choice(REGISTERED)
        return {"instrument": inst, "want": want, "kind": "registered"}
    if pick < 0.80:
        suffix = rng.choice(list(SUFFIXES))
        return {"instrument": stem + suffix, "want": SUFFIXES[suffix],
                "kind": "suffixed"}
    # neither: no suffix, not registered
    return {"instrument": stem + rng.choice(["", "-USD", "_X"]),
            "want": None, "kind": "bare"}


def run(worlds: int, seed: int) -> dict:
    rng = random.Random(seed)
    fails = {f"I{i}": [] for i in range(1, 6)}
    counted = {"registered": 0, "suffixed": 0, "bare": 0, "disagreeing": 0,
               "no_cost": 0, "ternary_wrong": 0, "ternary_seen": 0}

    for _ in range(worlds):
        w = world(rng)
        inst, want, kind = w["instrument"], w["want"], w["kind"]
        if kind == "bare" and aa.class_from_suffix(inst) is not None:
            continue                     # the random stem grew a dot; skip it
        if kind not in ("registered", "disagreeing") and inst in aa.registered_classes():
            continue                     # collided with a real id
        counted[kind] += 1
        got = aa.asset_class_of(
            inst, registry=(DISAGREE_REG if kind == "disagreeing" else None))

        key = {"registered": "I1", "suffixed": "I2", "bare": "I3",
               "disagreeing": "I1"}[kind]
        if got != want:
            fails[key].append((kind, inst, got, want))
        if kind == "bare" and got == "equity":
            fails["I3"].append((inst, "defaulted to equity"))

        # ---- I4: a class with no declared cost yields none
        cost = aa.SIDE_COST_BY_CLASS.get(got or "")
        if got == "commodity":
            counted["no_cost"] += 1
            if cost is not None:
                fails["I4"].append((inst, "commodity acquired a cost", cost))
        elif got is not None and cost is None:
            counted["no_cost"] += 1

        # ---- I5: how wrong the retired ternary was, counted not asserted
        counted["ternary_seen"] += 1
        ternary = "crypto" if inst.endswith(".CC") else "equity"
        if ternary != got:
            counted["ternary_wrong"] += 1

    if counted["ternary_wrong"] == 0 and counted["ternary_seen"]:
        fails["I5"].append(("the retired ternary agreed everywhere — either the "
                            "population is degenerate or the resolver regressed",))
    return {"fails": fails, "counted": counted, "worlds": worlds}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20260926)
    ap.add_argument("--plant-suffix-first", action="store_true")
    ap.add_argument("--plant-two-way-ternary", action="store_true")
    ap.add_argument("--plant-default-to-equity", action="store_true")
    a = ap.parse_args(argv)

    planted = []
    if a.plant_suffix_first:
        planted.append("suffix-first")
        aa.asset_class_of = lambda inst, *, registry=None: (
            aa.class_from_suffix(inst)
            or aa.registered_classes(registry=registry).get((inst or "").strip()))
    if a.plant_two_way_ternary:
        planted.append("two-way-ternary")
        aa.asset_class_of = lambda inst, *, registry=None: (
            "crypto" if (inst or "").endswith(".CC") else "equity")
    if a.plant_default_to_equity:
        planted.append("default-to-equity")
        real = aa.asset_class_of
        aa.asset_class_of = lambda inst, *, registry=None: (
            real(inst, registry=registry) or "equity")

    r = run(a.worlds, a.seed)
    fails = r["fails"]
    total = sum(len(v) for v in fails.values())
    c = r["counted"]
    print(f"MC asset class — {r['worlds']} worlds, seed {a.seed}")
    if planted:
        print(f"PLANTED: {', '.join(planted)}")
    print(f"  {c['registered']} registered, {c['suffixed']} suffixed, "
          f"{c['bare']} neither, {c['disagreeing']} where the schedule and the "
          f"suffix DISAGREE; {c['no_cost']} with no declared cost")
    pct = (100.0 * c["ternary_wrong"] / c["ternary_seen"]) if c["ternary_seen"] else 0
    print(f"  the RETIRED two-way ternary disagrees on "
          f"{c['ternary_wrong']} of {c['ternary_seen']} ({pct:.1f}%)")
    for k in sorted(fails):
        n = len(fails[k])
        print(f"  {k}: {'PASS' if n == 0 else f'FAIL ({n})'}")
        for row in fails[k][:3]:
            print(f"        {row}")
    if c["bare"] == 0:
        print("  WARNING: no unclassifiable instrument drawn — I3 says nothing")
    if c["disagreeing"] == 0:
        print("  WARNING: no disagreeing case drawn — PRECEDENCE is unobservable "
              "and I1 says nothing about it")

    if planted and not total:
        print("\nRED (A PLANT DID NOT FIRE — this gate proves nothing)")
        return 1
    print(f"\n{'RED' if total else 'GREEN'}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
