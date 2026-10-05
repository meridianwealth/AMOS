"""Monte Carlo gate for I51 HC-ARCH-DRIFT (research/R-I51-cited-values.md).

Generates module sources and owner texts with a KNOWN truth per constant and
runs the REAL lens (`adaptive_apex/health/cited_values.py`) beside two
alternatives:

  RULE     this build: the claim must concern THIS constant's value (inline,
           or the value within 100 chars of the claim), a declared basis
           exempts it, one agreeing owner backs it
  NAIVE    the first form, refuted on the live tree: any claim word anywhere
           in the comment, and the value absent from the owner
  ORPHAN   what the estate checked before: the cited id exists — it can never
           see a value the owner does not state

Truth classes, in shares shaped on the live tree (86 cited constants: 45
agree, 6 unbacked, the rest context): STATED (owner states the value), UNBACKED
(a claim, owner silent), CONTEXT (cited, no claim), BASIS (declares its own
basis), FAR (a claim about another figure far from this value), SUPERSEDED (an
old id beside the agreeing one). Measured: precision and recall of UNBACKED.

**The honest limit:** the comment forms are generated from forms seen on the
live tree, so this leg cannot find a form nobody has seen; the hand-vetted
live run (6 of 6 flagged true; 1 of 7 titled citations, the R-EST-9
collision) is the independent leg.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import cited_values as C  # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-confounds: with no BASIS, FAR or SUPERSEDED forms NAIVE is as precise as RULE -> RED (plant seen)",
            "--plant-all-stated: when every claiming owner states its value RULE flags nothing -> RED (plant seen)"],
    "green": ["the unplanted run: precision and recall of UNBACKED per reader; exit 0"],
    "same_path": "the same generated modules and owners under each reader",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_cited_values.json")
SHARES = {"STATED": 0.45, "UNBACKED": 0.08, "CONTEXT": 0.27, "BASIS": 0.08, "FAR": 0.06, "SUPERSEDED": 0.06}


def constant(rng, k, cls):
    v = rng.choice([0.1, 0.25, 0.05, 3, 28, 250, 0.95, 8])
    other = 0.8 if v != 0.8 else 0.9
    name = f"K{k}_LEVEL"
    rid, old = f"R-SIM-{k}", f"R-SIM-{k + 5000}"
    owners = {rid: f"The level is {v} by ruling."} if cls in ("STATED", "SUPERSEDED") else \
             {rid: "The rule governs the level; no figure is stated."}
    if cls == "SUPERSEDED":
        owners[old] = "The level is to be ruled later."
    vs = f"{v}"
    if cls in ("STATED", "UNBACKED"):
        com = f"#: {rid}'s level, ruled: {vs}."
    elif cls == "CONTEXT":
        com = f"#: The mechanism {rid} governs; see the module."
    elif cls == "BASIS":
        com = f"#: {vs}, measured on the series; {rid}'s rule applies above it."
    elif cls == "FAR":
        com = f"#: The line read against {rid}'s {other}; " + "and so on " * 15 + f"the value here is {vs}."
    else:
        com = f"#: {rid}'s ruled level, which answers {old}: {vs}."
    return f"{com}\n{name} = {v!r}\n", owners, cls


def run(seed, n_mod, per, *, confounds=True, all_stated=False):
    rng = random.Random(seed)
    classes, weights = zip(*SHARES.items())
    tally = {r: {"tp": 0, "fp": 0, "fn": 0} for r in ("RULE", "NAIVE", "ORPHAN")}
    k = 0
    for _ in range(n_mod):
        src, register, truth = "", {}, {}
        for _ in range(per):
            k += 1
            cls = rng.choices(classes, weights)[0]
            if not confounds and cls in ("BASIS", "FAR", "SUPERSEDED"):
                cls = "CONTEXT"
            if all_stated and cls == "UNBACKED":
                cls = "STATED"
            s, own, _ = constant(rng, k, cls)
            src += s
            register.update(own)
            truth[f"K{k}_LEVEL"] = cls == "UNBACKED"
        owners = C.Owners(register, {}, "")
        pairs = C.pairs_in("sim.py", src, owners)
        rule = {p.name for p in pairs if p.state == "UNBACKED"}
        naive = set()
        for p in pairs:
            if C._CLAIM.search(p.claim) and not C.stated(register.get(p.owner, ""), p.name, p.value):
                naive.add(p.name)
        for name, is_bad in truth.items():
            for r, flagged in (("RULE", name in rule), ("NAIVE", name in naive), ("ORPHAN", False)):
                key = "tp" if (flagged and is_bad) else "fp" if flagged else "fn" if is_bad else None
                if key:
                    tally[r][key] += 1
    res = {}
    for r, t in tally.items():
        flagged = t["tp"] + t["fp"]
        res[r] = {"precision": round(t["tp"] / flagged, 3) if flagged else None,
                  "recall": round(t["tp"] / (t["tp"] + t["fn"]), 3) if (t["tp"] + t["fn"]) else None,
                  "flagged": flagged}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--modules", type=int, default=200)
    ap.add_argument("--plant-no-confounds", action="store_true")
    ap.add_argument("--plant-all-stated", action="store_true")
    a = ap.parse_args()
    kw = {"confounds": not a.plant_no_confounds, "all_stated": a.plant_all_stated}
    res = run(a.seed, a.modules, 12, **kw)
    print(f"seed {a.seed}; {a.modules} modules x 12 cited constants")
    for r, v in res.items():
        print(f"  {r:7} " + "  ".join(f"{k} {x}" for k, x in v.items()))
    red = False
    if a.plant_no_confounds:
        red = (res["NAIVE"]["precision"] or 0) >= (res["RULE"]["precision"] or 0) - 0.01
        print("PLANT " + ("RED (plant seen): without the confound forms the naive reader is as precise" if red else "MISSED"))
    if a.plant_all_stated:
        red = res["RULE"]["flagged"] == 0
        print("PLANT " + ("RED (plant seen): nothing unbacked, nothing flagged" if red else "MISSED"))
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": a.seed, "modules": a.modules, "plants": kw, "results": res}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
