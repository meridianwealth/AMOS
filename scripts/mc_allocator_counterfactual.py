"""MC gate for F18 (charter build order addendum 46, 2026-10-01): the
structured counterfactual allocation table.

Random worlds — 1 to 4 slot classes, 0 to 12 candidates each, every outcome the
scheduler writes (filled / remainder_T1 / ineligible / pinned / parked), classes
that filled nothing (already full) beside classes that filled several, scores
that tie, remainders with no score at all, and prose that is sometimes constant
across the batch set and sometimes not — against six invariants:

  I1  PARTITION: near misses are exactly the remainder_T1 rows, and
      derivable + underivable = near misses, per class and in total;
  I2  THE SPLIT: a class that filled NOTHING yields only UNDERIVABLE rows with
      a null margin — never a margin of zero — and a class that filled at
      least one yields a real margin for every scored remainder;
  I3  MARGIN: a derivable margin equals lowest_filled_score - score, computed
      within its OWN class. It may be NEGATIVE and that is not an error - the
      scheduler recomputes each score through `rho_after_fill` as slots fill,
      so a remainder can end above a candidate already given a slot; the
      invariant is that such a margin EXPLAINS itself on the row. The first
      spelling of I3 asserted non-negativity and went RED on the clean run:
      the module was right and the invariant was wrong, which is how this
      property of the scheduler was found at all;
  I4  NO SCORE, NO MARGIN: a remainder with no score is UNDERIVABLE;
  I5  PROSE: `constant` is true exactly when there are 2+ batches and the
      field takes one distinct value;
  I6  BLINDNESS: the derivation does not read the prose — the same table with
      different prose derives identically.

Plants, each of which must make the gate go RED:
  --plant-zero-margin   an uncontested class reports margin 0.0 instead of None  (I2)
  --plant-cross-class   the margin borrows another class's lowest filled score  (I3)
  --plant-unscored      an unscored remainder is treated as a zero margin       (I4)
  --plant-prose-blind   `constant` never fires                                   (I5)
  --plant-prose-read    the derivation folds the prose into its own output       (I6)

Usage:
  python scripts/mc_allocator_counterfactual.py [--worlds 400] [--seed 20261001]
  python scripts/mc_allocator_counterfactual.py --plant-zero-margin
"""
from __future__ import annotations

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.testing import allocator_counterfactual as ac   # noqa: E402

CLASSES = ["core", "satellite", "probe", "hedge"]
PROSE = ["hysteresis inactive: the top remainders would have challenged",
         "a different sentence entirely", "and a third"]


def world(rng: random.Random):
    n_classes = rng.randint(1, 4)
    classes = rng.sample(CLASSES, n_classes)
    table = []
    for cls in classes:
        # a class either filled some slots this batch, or filled none at all
        n_filled = rng.choice([0, 0, 1, 2, 3])
        for i in range(n_filled):
            table.append({"strategy_id": f"{cls}-W{i}", "slot_class": cls,
                          "outcome": ac.FILLED,
                          "score": round(rng.uniform(0.5, 1.0), 6)})
        for i in range(rng.randint(0, 6)):
            row = {"strategy_id": f"{cls}-L{i}", "slot_class": cls,
                   "outcome": ac.REMAINDER, "reason": "no vacancy"}
            if rng.random() < 0.85:          # sometimes unscored, deliberately
                row["score"] = round(rng.uniform(0.0, 1.0), 6)
            table.append(row)
        for i in range(rng.randint(0, 3)):
            table.append({"strategy_id": f"{cls}-I{i}", "slot_class": cls,
                          "outcome": rng.choice([ac.INELIGIBLE, ac.PINNED,
                                                 ac.PARKED]),
                          "reason": "r"})
    if not table:
        table = [{"strategy_id": "x", "slot_class": "core",
                  "outcome": ac.INELIGIBLE, "reason": "r"}]
    rng.shuffle(table)
    return {"shape": "batch", "batch_id": "ALLOC-x", "decided_on": "2026-10-01",
            "candidate_table": table,
            "counterfactual_allocation": rng.choice(PROSE)}


def check(d, batch):
    bad = []
    rows = [r for r in batch["candidate_table"]]
    for cls, c in d["classes"].items():
        mine = [r for r in rows if str(r.get("slot_class") or "") == cls]
        rem = [r for r in mine if r.get("outcome") == ac.REMAINDER]
        fil = [r for r in mine if r.get("outcome") == ac.FILLED]
        fscores = [float(r["score"]) for r in fil if r.get("score") is not None]
        lowest = min(fscores) if fscores else None
        # I1 partition
        if len(c["near_misses"]) != len(rem):
            bad.append(f"I1 {cls}: {len(c['near_misses'])} near misses != {len(rem)} remainders")
        deriv = [e for e in c["near_misses"] if e["counterfactual"] == "LOST_ON_SCORE"]
        if len(deriv) + c["underivable"] != len(c["near_misses"]):
            bad.append(f"I1 {cls}: derivable+underivable != near misses")
        # I2 the split
        if not fil:
            for e in c["near_misses"]:
                if e["counterfactual"] != "UNDERIVABLE" or e["margin"] is not None:
                    bad.append(f"I2 {cls}: uncontested class gave margin {e['margin']!r}")
            if c["closest_margin"] is not None:
                bad.append(f"I2 {cls}: uncontested class gave closest_margin")
        for e in c["near_misses"]:
            scored = e["score"] is not None
            # I4 no score, no margin
            if not scored and e["counterfactual"] != "UNDERIVABLE":
                bad.append(f"I4 {cls}: unscored remainder is {e['counterfactual']}")
            # I3 margin arithmetic, within its own class. NO sign constraint:
            # scores are recomputed through rho_after_fill as slots fill, so a
            # remainder CAN end above the lowest filled score and a negative
            # margin is a real statement about the fill order. The first
            # spelling of this invariant asserted non-negativity and went RED
            # on the clean run - the module was right and the invariant was
            # wrong, which is how the property was found.
            if e["counterfactual"] == "LOST_ON_SCORE":
                if not scored:
                    bad.append(f"I4 {cls}: LOST_ON_SCORE with no score")
                    continue
                if lowest is None:
                    bad.append(f"I3 {cls}: margin in a class with no filled score")
                    continue
                want = round(lowest - float(e["score"]), 6)
                if abs(e["margin"] - want) > 1e-9:
                    bad.append(f"I3 {cls}: margin {e['margin']} != {want}")
                if e["margin"] < 0 and "NEGATIVE margin" not in str(e.get("why")):
                    bad.append(f"I3 {cls}: negative margin {e['margin']} unexplained")
    # totals
    tot = sum(len(c["near_misses"]) for c in d["classes"].values())
    if d["near_misses"] != tot or d["derivable"] + d["underivable"] != tot:
        bad.append("I1 totals do not partition")
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    p = argparse.ArgumentParser()
    p.add_argument("--worlds", type=int, default=400)
    p.add_argument("--seed", type=int, default=20261001)
    flags = ("zero-margin", "cross-class", "unscored", "prose-blind", "prose-read")
    for f in flags:
        p.add_argument("--plant-" + f, action="store_true")
    args = p.parse_args()
    planted = [f for f in flags if getattr(args, "plant_" + f.replace("-", "_"))]

    orig_derive, orig_prose = ac.derive, ac.prose_variation

    if args.plant_zero_margin:
        def zero(batch):
            d = orig_derive(batch)
            for c in d["classes"].values():
                if not c["filled"]:
                    for e in c["near_misses"]:
                        e["counterfactual"] = "LOST_ON_SCORE"
                        e["margin"] = 0.0
                    c["closest_margin"] = 0.0
                    c["underivable"] = 0
            d["derivable"] = sum(len(c["near_misses"]) for c in d["classes"].values())
            d["underivable"] = 0
            return d
        ac.derive = zero
    if args.plant_cross_class:
        def cross(batch):
            d = orig_derive(batch)
            lows = [c["lowest_filled_score"] for c in d["classes"].values()
                    if c["lowest_filled_score"] is not None]
            if lows:
                glob = min(lows)
                for c in d["classes"].values():
                    for e in c["near_misses"]:
                        if e["score"] is not None:
                            e["counterfactual"] = "LOST_ON_SCORE"
                            e["margin"] = round(glob - float(e["score"]), 6)
                    ms = [e["margin"] for e in c["near_misses"]
                          if e["margin"] is not None]
                    c["closest_margin"] = min(ms) if ms else None
                    c["underivable"] = sum(1 for e in c["near_misses"]
                                           if e["counterfactual"] != "LOST_ON_SCORE")
                d["derivable"] = sum(len(c["near_misses"]) - c["underivable"]
                                     for c in d["classes"].values())
                d["underivable"] = sum(c["underivable"] for c in d["classes"].values())
            return d
        ac.derive = cross
    if args.plant_unscored:
        def unscored(batch):
            d = orig_derive(batch)
            for c in d["classes"].values():
                for e in c["near_misses"]:
                    if e["score"] is None and c["filled"]:
                        e["counterfactual"] = "LOST_ON_SCORE"
                        e["margin"] = 0.0
                        c["underivable"] = max(0, c["underivable"] - 1)
            d["underivable"] = sum(c["underivable"] for c in d["classes"].values())
            d["derivable"] = d["near_misses"] - d["underivable"]
            return d
        ac.derive = unscored
    if args.plant_prose_blind:
        def blind(batches):
            v = orig_prose(batches)
            v["constant"] = False
            return v
        ac.prose_variation = blind
    if args.plant_prose_read:
        def reads(batch):
            d = orig_derive(batch)
            d["prose_echo"] = batch.get("counterfactual_allocation")
            return d
        ac.derive = reads

    rng = random.Random(args.seed)
    red, first = 0, None
    n_underivable = n_derivable = 0
    batches = []
    for i in range(args.worlds):
        b = world(rng)
        batches.append(b)
        try:
            d = ac.derive(b)
        except ac.CounterfactualRefused:
            continue
        n_underivable += d["underivable"]
        n_derivable += d["derivable"]
        bad = check(d, b)
        # I6 blindness
        b2 = dict(b)
        b2["counterfactual_allocation"] = "an entirely different sentence"
        try:
            if ac.derive(b2) != d:
                bad.append("I6 the derivation changed with the prose")
        except ac.CounterfactualRefused:
            pass
        if bad:
            red += 1
            first = first or (i, bad[:2])

    # I5 prose, over the whole set and over a deliberately constant set
    same = [dict(b, counterfactual_allocation="one sentence") for b in batches[:5]]
    v_same = ac.prose_variation(same)
    if not v_same["constant"]:
        red += 1
        first = first or ("prose", ["I5 a constant field was not flagged"])
    varied = [dict(batches[0], counterfactual_allocation=s) for s in PROSE]
    if ac.prose_variation(varied)["constant"]:
        red += 1
        first = first or ("prose", ["I5 a varying field was flagged constant"])
    if ac.prose_variation(same[:1])["constant"]:
        red += 1
        first = first or ("prose", ["I5 one batch alone was called constant"])

    ac.derive, ac.prose_variation = orig_derive, orig_prose
    tag = ("PLANTED[" + ",".join(planted) + "] ") if planted else ""
    if red:
        print("MC %sRED — %d of %d worlds broke an invariant; first: %s"
              % (tag, red, args.worlds, first))
        return 1
    if planted:
        print("MC %sGREEN — the plant was NOT caught in %d worlds. The gate is "
              "not proving what it claims." % (tag, args.worlds))
        return 1
    print("MC GREEN — seed %d, %d worlds (%d derivable near misses, %d "
          "underivable): I1 partition, I2 the uncontested split, I3 margin "
          "within its own class, I4 no score no margin, I5 constant prose, "
          "I6 blindness to the prose"
          % (args.seed, args.worlds, n_derivable, n_underivable))
    return 0


if __name__ == "__main__":
    sys.exit(main())
