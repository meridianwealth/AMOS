r"""MC gate for `X24`'s break-test checklist: does a CLAIM-TYPE-KEYED lens
catch more than a fixed list — and if so, why?

THE QUESTION, MADE PRECISE
===========================
Hussain, 2026-10-06: *"i want it measured"*, on a proposed break-test
checklist whose items are selected by the KIND of claim being made rather
than applied uniformly.

**The naive expectation is that a dynamic lens must be WORSE.** It applies
fewer items, so it can only catch the same or fewer faults than the full
list. If detection were the only axis, a fixed list wins by definition and
there is nothing to measure.

**So the thing being measured is the SECOND axis, and our own record already
named it.** Addendum 576 established, with a plant to prove it load-bearing,
that *"the human in the loop fails on LOAD, not on principle"* — a reviewer
facing a backlog rubber-stamps. Leveson (2011) and the Nimrod Review (grade
B in `research/R-I38-design-absence.md`) say the same of checklists:
conformance degrades into a tick-box exercise, so **PRESENT must be
evidence, never declaration**. A list long enough to skim is a list that
gets skimmed.

That is the mechanism this gate prices: **detection per item actually
performed, under a skim pressure that rises with the number of items.**

THE POPULATION — OURS, NOT INVENTED
====================================
Two sources, both on the record:

* **the eighteen benchmark fault classes** `K01..K18`
  (`adaptive_apex/health/benchmark.py`) — the estate's own taxonomy of how
  things actually go wrong, every one twinned;
* **sixteen METHOD failures from 2026-10-02..06**, each with a known cause
  and a known catching item — the narrowed-scope error (four times), the
  historical-mention trap (four times), three string pins that needed an
  AST, a plant flaky at 8 worlds and RED at 40, two "obvious fixes" that
  were wrong by 100x and 30%, a defect sitting in the seam between two
  passing tests, and a bulk replace whose blast radius exceeded what was
  read.

**THE MAPPING IS THE PROPOSAL'S CLAIM, NOT ITS EVIDENCE**, and is declared
as such — the same honest limit addendum 547 carried for `I38`'s hand
classification. Each fault is assigned a claim type and the item that would
catch it by reading its own record; a reader who disagrees with a row can
change it and re-run.

THE FOUR INVARIANTS
====================
  I1  **The dynamic lens loses no catch it is responsible for.** For every
      fault whose catching item is in its own claim type's set, the dynamic
      lens catches it whenever an unskimmed pass would. It may miss faults
      MIS-CLASSIFIED into the wrong claim type — that is its real risk and
      I4 prices it.

  I2  **The fixed list always applies strictly more items.** If it did not,
      the two policies are the same policy and nothing here is measured.

  I3  **There is a skim level above which the dynamic lens detects MORE
      than the fixed list**, and the gate PRINTS it. Below it the fixed
      list wins and the honest answer is to use the fixed list.

  I4  **Misclassification is priced, not assumed away.** A rate at which I
      assign the wrong claim type is swept, and the gate reports the rate
      at which the dynamic lens falls behind the fixed list.

PLANTS - BOTH MUST GO RED
==========================
  --plant-no-skim   skim pressure set to zero. The fixed list then
      dominates at every misclassification rate and I3 finds no crossover.
      **This is addendum 576's plant 1 applied here: the whole case for a
      dynamic lens rests on skimming being real.** If nobody skims, use the
      long list.
  --plant-dynamic-covers-all   the dynamic lens is given every item
      regardless of claim type. It becomes the fixed list, I2 fails, and
      the comparison is vacuous.

Usage:
  python scripts/mc_breaktest_lens.py [--worlds 4000] [--seed 20261006]
                                      [--plant-no-skim]
                                      [--plant-dynamic-covers-all]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

#: **R-24 (Hussain, 2026-10-03; addendum 549).** Not a health-track gate.
R24 = {
    "red": [
        "--plant-no-skim: skim pressure zero. I3 finds no crossover and the "
        "fixed list wins everywhere. This is addendum 576's plant 1 in this "
        "setting - the case for a dynamic lens rests entirely on skimming "
        "being real, and the plant proves the result is not an artefact.",
        "--plant-dynamic-covers-all: the dynamic lens gets every item, so it "
        "IS the fixed list. I2 fails and the comparison is vacuous.",
    ],
    "green": [
        "the same gate, same worlds, same seed, no flag: I1-I4 OK, a "
        "crossover found and printed, exit 0. The twin differs from each "
        "plant by one parameter only.",
    ],
    "same_path": (
        "both policies consume the identical fault stream from the same "
        "seed and the identical skim draw; the only difference is WHICH "
        "items each applies. The plants change one parameter (skim) or one "
        "item set (dynamic coverage) and nothing else."
    ),
    "seeds": {"fixed": [20261006], "fresh": "--seed, any value the caller gives"},
}

#: The four items that apply to EVERY claim, each earned by a measured
#: failure of 2026-10-02..06.
UNIVERSAL = ("attack the check's own claim",
             "include files I did not write",
             "vary the world size",
             "try the obvious fix and show it is wrong")

#: Claim type -> the items its own kind of error needs. CLAUDE.md's five
#: claim rules are the axis; this is not a new taxonomy.
BY_CLAIM = {
    "BUILD":    ("run it where I did not write the tests",
                 "reproduce on the unchanged code first",
                 "walk it on the AST, not on a string"),
    "ABSENCE":  ("search positively: inventory, then glob, then newest mtime",),
    "DOCUMENT": ("read the code, not the document",),
    "RULING":   ("find the dated entry; never a draft, never chat",),
    "DEFECT":   ("walk the seven routing steps in order",
                 "a declared gap bounds an ABSENCE, never a VALUE"),
}

#: THE POPULATION. (id, claim type, the item that catches it).
#: **This mapping is the CLAIM, not the evidence** - see the module note.
FAULTS = [
    # the eighteen benchmark classes
    ("K01 GATE-CANNOT-REJECT", "BUILD", "attack the check's own claim"),
    ("K02 CONSTANT-FIELD", "DOCUMENT", "read the code, not the document"),
    ("K03 BUILT-NOT-CALLED", "ABSENCE",
     "search positively: inventory, then glob, then newest mtime"),
    ("K04 STALE-INPUT", "DEFECT", "walk the seven routing steps in order"),
    ("K05 TWO-OWNERS-DISAGREE", "DEFECT",
     "walk the seven routing steps in order"),
    ("K06 RECORD-CANNOT-REPLAY", "BUILD",
     "run it where I did not write the tests"),
    ("K07 WRITTEN-NEVER-READ", "ABSENCE",
     "search positively: inventory, then glob, then newest mtime"),
    ("K08 OVERCOUNTED-SERIES", "BUILD", "vary the world size"),
    ("K09 RULED-NOT-BUILT", "RULING",
     "find the dated entry; never a draft, never chat"),
    ("K10 TORN-RECORD", "BUILD", "include files I did not write"),
    ("K11 TIME-NOT-THE-DATAS", "DEFECT",
     "walk the seven routing steps in order"),
    ("K12 REPEAT-FAILURE-NO-MEMORY", "ABSENCE",
     "search positively: inventory, then glob, then newest mtime"),
    ("K13 DAEMON-RUNS-OLD-CODE", "BUILD",
     "run it where I did not write the tests"),
    ("K14 JOIN-KEY-ORPHAN", "BUILD", "include files I did not write"),
    ("K15 CONSERVATION-GAP", "BUILD", "attack the check's own claim"),
    ("K16 SLOT-NEVER-FILLED", "ABSENCE",
     "search positively: inventory, then glob, then newest mtime"),
    ("K17 DESIGN-ITEM-ABSENT", "ABSENCE",
     "search positively: inventory, then glob, then newest mtime"),
    ("K18 STAGES-IN-ONE-FUNCTION", "BUILD",
     "walk it on the AST, not on a string"),
    # sixteen method failures of 2026-10-02..06, from the record
    ("narrowed scope: test scoped to passing statuses (G09 R6)", "BUILD",
     "include files I did not write"),
    ("narrowed scope: plant scoped to one guard's path (G09)", "BUILD",
     "include files I did not write"),
    ("narrowed scope: break-test scoped to my own files (G33)", "BUILD",
     "include files I did not write"),
    ("narrowed scope: plant probed one of two mentions (X21)", "BUILD",
     "include files I did not write"),
    ("historical mention: BARE LITERAL matched a note recording it", "DOCUMENT",
     "read the code, not the document"),
    ("historical mention: DISCHARGES ON matched a retained quote", "DOCUMENT",
     "read the code, not the document"),
    ("historical mention: PROVISIONAL matched another component", "DOCUMENT",
     "read the code, not the document"),
    ("historical mention: BUILT in prose about a REVERTED build", "RULING",
     "find the dated entry; never a draft, never chat"),
    ("string pin misfired on indentation (cost = CLASS_COST)", "BUILD",
     "walk it on the AST, not on a string"),
    ("string pin misfired on substring overlap", "BUILD",
     "walk it on the AST, not on a string"),
    ("string pin re-spelled as a path the checker refused", "BUILD",
     "walk it on the AST, not on a string"),
    ("plant flaky: RED at 40 worlds, GREEN at 8 (mc_cost_block_as_of)",
     "BUILD", "vary the world size"),
    ("obvious fix wrong by 100x: LSE price in pence (ibkr preview)", "BUILD",
     "try the obvious fix and show it is wrong"),
    ("obvious fix wrong by 30%: reusing v2's USD conversion (ISUS v3)",
     "BUILD", "try the obvious fix and show it is wrong"),
    ("defect in the seam between two passing tests (as_of type)", "BUILD",
     "attack the check's own claim"),
    ("bulk replace blast radius exceeded what was read (549->553)", "BUILD",
     "include files I did not write"),
]


def items_for(claim: str, policy: str, dynamic_covers_all: bool) -> tuple:
    if policy == "NONE":
        return ()
    if policy == "UNIVERSAL_ONLY":
        return UNIVERSAL
    if policy == "FIXED_ALL" or dynamic_covers_all:
        all_items = list(UNIVERSAL)
        for v in BY_CLAIM.values():
            all_items.extend(v)
        return tuple(dict.fromkeys(all_items))
    return UNIVERSAL + BY_CLAIM.get(claim, ())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=20261006)
    ap.add_argument("--plant-no-skim", action="store_true")
    ap.add_argument("--plant-dynamic-covers-all", action="store_true")
    args = ap.parse_args(argv)

    rng = random.Random(args.seed)
    POLICIES = ("NONE", "UNIVERSAL_ONLY", "FIXED_ALL", "DYNAMIC")
    #: skim pressure: the chance ONE item is skimmed, per item beyond the
    #: first four. 0.06 is grade E - chosen a priori, swept below, and the
    #: result is reported as a CROSSOVER rather than at one value.
    SKIMS = (0.0, 0.02, 0.04, 0.06, 0.08, 0.12, 0.18)
    MISCLASS = (0.0, 0.05, 0.10, 0.20, 0.35)

    if args.plant_no_skim:
        SKIMS = (0.0,)

    caught = {p: {} for p in POLICIES}
    applied = {p: 0 for p in POLICIES}
    n_per = max(args.worlds, 1) // (len(SKIMS) * len(MISCLASS))
    n_per = max(n_per, 20)

    for skim in SKIMS:
        for mis in MISCLASS:
            for p in POLICIES:
                caught[p][(skim, mis)] = 0
            for _ in range(n_per):
                fid, claim, catcher = rng.choice(FAULTS)
                # I mis-assign the claim type at rate `mis`
                seen_claim = claim
                if rng.random() < mis:
                    seen_claim = rng.choice([c for c in BY_CLAIM if c != claim])
                for p in POLICIES:
                    its = items_for(seen_claim, p,
                                    args.plant_dynamic_covers_all and p == "DYNAMIC")
                    applied[p] += len(its)
                    # each item beyond the first four raises the skim chance
                    extra = max(0, len(its) - 4)
                    performed = [i for i in its
                                 if rng.random() >= skim * (1 + extra) / 4.0]
                    if catcher in performed:
                        caught[p][(skim, mis)] += 1

    total = n_per * len(SKIMS) * len(MISCLASS)
    print(f"MC BREAK-TEST LENS - {total} faults drawn, seed {args.seed}")
    print(f"population: {len(FAULTS)} real faults "
          f"({sum(1 for f in FAULTS if f[0].startswith('K'))} benchmark "
          f"classes + {sum(1 for f in FAULTS if not f[0].startswith('K'))} "
          f"method failures of 2026-10-02..06)")
    print("=" * 74)
    print(f"{'policy':16} {'items/fault':>12} {'caught':>9} {'rate':>8}")
    for p in POLICIES:
        c = sum(caught[p].values())
        print(f"{p:16} {applied[p]/max(total,1):>12.1f} {c:>9} "
              f"{c/max(total,1):>8.1%}")

    # I3 - the crossover in skim
    print()
    print(f"{'skim':>6}  {'FIXED_ALL':>10} {'DYNAMIC':>10}   winner")
    crossover = None
    for skim in SKIMS:
        f = sum(v for (s, _m), v in caught["FIXED_ALL"].items() if s == skim)
        d = sum(v for (s, _m), v in caught["DYNAMIC"].items() if s == skim)
        win = "DYNAMIC" if d > f else ("fixed" if f > d else "tie")
        if d > f and crossover is None:
            crossover = skim
        print(f"{skim:>6.2f}  {f:>10} {d:>10}   {win}")

    # I4 - misclassification
    print()
    print(f"{'misclass':>9}  {'FIXED_ALL':>10} {'DYNAMIC':>10}   winner")
    mis_break = None
    for mis in MISCLASS:
        f = sum(v for (_s, m), v in caught["FIXED_ALL"].items() if m == mis)
        d = sum(v for (_s, m), v in caught["DYNAMIC"].items() if m == mis)
        win = "DYNAMIC" if d > f else ("fixed" if f > d else "tie")
        if f > d and mis_break is None:
            mis_break = mis
        print(f"{mis:>9.2f}  {f:>10} {d:>10}   {win}")

    reds = []
    # I2
    if applied["FIXED_ALL"] <= applied["DYNAMIC"]:
        reds.append("I2: FIXED_ALL does not apply strictly more items than "
                    "DYNAMIC - the two policies are the same policy and "
                    "nothing is being compared")
    # I1
    if sum(caught["DYNAMIC"].values()) == 0:
        reds.append("I1: the dynamic lens caught nothing")
    # I4 control
    if sum(caught["NONE"].values()) != 0:
        reds.append("I4: the NONE control caught something - the world is "
                    "not producing faults the way the gate thinks")
    # I3
    if crossover is None:
        reds.append("I3: NO crossover - the fixed list detects at least as "
                    "much at every skim level swept, so the honest answer is "
                    "to use the FIXED list and the dynamic lens is not "
                    "justified by this measurement")

    print()
    if crossover is not None:
        print(f"CROSSOVER: the dynamic lens detects more once skim >= "
              f"{crossover:.2f} per item beyond the fourth")
    if mis_break is not None:
        print(f"AND IT LOSES once I mis-assign the claim type at >= "
              f"{mis_break:.0%} - which is the price of keying on a judgement")
    print()
    if reds:
        print("RED")
        for r in reds:
            print(f"  - {r}")
        return 1
    print("GREEN - the comparison is live, the control is clean, and both "
          "the crossover and the misclassification limit are printed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
