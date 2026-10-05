"""MC gate — how should the checker VET a component it cannot join before it
calls it unimplemented? (register row I56, fault CL-104; research/R-I56-component-vetting.md)

THE WORLDS. Synthetic estates the vetting rule never saw: N components, each
with a two-word label; its true state drawn — IMPLEMENTED-and-reached (share
a), BUILT-but-unreached (b), ABSENT (the rest). An implemented component's
module is NAMED for it by stem with probability p_stem (measured on the estate
2026-10-05: 9 of the 13 hand-vetted implemented components carry the label's
head noun in a module stem → ~0.7), else only its docstring head carries the
phrase with probability p_head (a priori 0.5). Unrelated modules COLLIDE with
a label's first word (a generic noun — "instrument", "regime") with
probability p_col (measured: 3 of 17 first words collide with unrelated
reached stems → ~0.18), and with the full two-word phrase with probability
p_col2 (a priori 0.02).

RULES compared on the same worlds:
  F17       no join by the store or label channels → "NO implementing module"
            (today's line); joins are perfect when present, absent with prob
            0.35 (F17 reached 32 of 50 by both channels together).
  LOOSE     any anchor word in a reached stem or head → implemented; any in an
            unreached one → unwired; none → absent.
  STRICT    this module's rule: strong evidence (all anchor words in a stem,
            or the phrase in a head) needed for either grade; weak evidence
            (first word only) supports nothing; absent only when no source
            mentions the phrase; everything else UNVETTED.

MEASURED per rule: precision of the NEGATIVE grades (unwired + absent —
what the line would print), the DANGEROUS rate (a truly unwired or absent
component graded implemented — an absence hidden), and the UNVETTED share.

PLANTS (R-24 (a)): --plant-no-collisions (no collisions AND every built
component stem-named) must give LOOSE a negative-grade precision at least
STRICT's - 0.05 -> RED (plant seen). The first form removed only the
collisions and MISSED — LOOSE stayed at 0.75 — which found STRICT's SECOND
source of precision: refusing to read "no name found" as "absent";
--plant-no-names
(p_stem = p_head = 0) must leave STRICT with nothing graded implemented ->
RED (plant seen): the rule cannot invent evidence. Seeded; no clock.
"""
from __future__ import annotations

import argparse
import json
import os
import random

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-collisions: without collisions or unnamed modules LOOSE matches STRICT precision -> RED (plant seen)",
            "--plant-no-names: with no named modules STRICT grades nothing implemented -> RED (plant seen)"],
    "green": ["the unplanted run: negative-grade precision, dangerous rate and unvetted share per rule; exit 0"],
    "same_path": "the same synthetic estates under each rule",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_component_vetting.json")
P_TRUE = (0.7, 0.2)          # implemented-and-reached, built-unreached (a priori; the estate: 36/50, 7/50)
P_STEM, P_HEAD = 0.7, 0.5
P_COL, P_COL2 = 0.18, 0.02
P_F17_MISS = 0.35


def world(rng, n, p_stem, p_head, p_col, p_col2):
    comps = []
    for _ in range(n):
        u = rng.random()
        truth = "IMPL" if u < P_TRUE[0] else ("UNWIRED" if u < sum(P_TRUE) else "ABSENT")
        named = truth != "ABSENT"
        stem = named and rng.random() < p_stem
        head = named and not stem and rng.random() < p_head
        reached = truth == "IMPL"
        col1 = rng.random() < p_col            # an unrelated REACHED stem carries the first word
        col2 = rng.random() < p_col2           # an unrelated reached head carries the phrase
        mention = named or col1 or rng.random() < 0.3   # prose elsewhere mentions the phrase
        comps.append(dict(truth=truth, stem=stem, head=head, reached=reached, col1=col1, col2=col2,
                          mention=mention))
    return comps


def grade(rule, c, rng):
    if rule == "F17":
        joined = c["truth"] != "ABSENT" and rng.random() >= P_F17_MISS
        return "IMPL" if joined else "NEG"
    strong = c["stem"] or c["head"]
    if rule == "LOOSE":
        if (strong and c["reached"]) or c["col1"] or c["col2"]:
            return "IMPL"
        if strong:
            return "NEG"
        return "NEG"
    # STRICT
    if (strong and c["reached"]) or c["col2"]:
        return "IMPL"
    if strong and not c["col1"]:
        return "NEG"
    if strong or c["col1"]:
        return "UNVETTED"
    return "UNVETTED" if c["mention"] else "NEG"


def run(seed, worlds, n, **kw):
    rng = random.Random(seed)
    out = {}
    for rule in ("F17", "LOOSE", "STRICT"):
        neg = neg_true = danger = bad_total = unv = total = 0
        for _ in range(worlds):
            for c in world(rng, n, **kw):
                g = grade(rule, c, rng)
                total += 1
                if g == "NEG":
                    neg += 1
                    neg_true += c["truth"] != "IMPL"
                if g == "UNVETTED":
                    unv += 1
                if c["truth"] != "IMPL":
                    bad_total += 1
                    danger += g == "IMPL"
        out[rule] = {"negative_precision": round(neg_true / neg, 3) if neg else None,
                     "dangerous_rate": round(danger / bad_total, 3) if bad_total else None,
                     "unvetted_share": round(unv / total, 3), "negatives_per_50": round(neg / total * 50, 1)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--plant-no-collisions", action="store_true")
    ap.add_argument("--plant-no-names", action="store_true")
    args = ap.parse_args()
    kw = dict(p_stem=P_STEM, p_head=P_HEAD, p_col=P_COL, p_col2=P_COL2)
    if args.plant_no_collisions:
        # STRICT's precision has TWO sources (found when the first form of this
        # plant MISSED, 2026-10-05): name collisions, and refusing to read "no
        # name found" as "absent". The plant removes both — no collisions and
        # every built component named — and then LOOSE must match STRICT.
        kw.update(p_col=0.0, p_col2=0.0, p_stem=1.0)
    if args.plant_no_names:
        kw.update(p_stem=0.0, p_head=0.0, p_col2=0.0)
    res = run(args.seed, args.worlds, 50, **kw)
    print(f"seed {args.seed}; {args.worlds} estates x 50 components")
    print(f"{'rule':8} {'neg_precision':>14} {'dangerous':>10} {'unvetted':>9} {'negatives/50':>13}")
    for r, v in res.items():
        print(f"{r:8} {str(v['negative_precision']):>14} {str(v['dangerous_rate']):>10} {v['unvetted_share']:>9} {v['negatives_per_50']:>13}")
    red = False
    if args.plant_no_collisions:
        red = (res["LOOSE"]["negative_precision"] or 0) >= (res["STRICT"]["negative_precision"] or 0) - 0.05
        print("PLANT " + ("RED (plant seen): without collisions LOOSE is as precise" if red else "MISSED"))
    if args.plant_no_names:
        # nothing named: STRICT may grade IMPL only via a phrase collision, which the plant zeroed
        rng = random.Random(args.seed)
        any_impl = any(grade("STRICT", c, rng) == "IMPL" for c in world(rng, 500, 0.0, 0.0, P_COL, 0.0))
        red = not any_impl
        print("PLANT " + ("RED (plant seen): no names, nothing graded implemented" if red else "MISSED"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "worlds": args.worlds, "params": kw,
                           "plants": {"no_collisions": args.plant_no_collisions, "no_names": args.plant_no_names},
                           "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
