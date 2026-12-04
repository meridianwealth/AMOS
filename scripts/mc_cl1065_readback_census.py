"""R-CL1065-2's gate: the read-back census, and its four plants.

    py -3.14 scripts/mc_cl1065_readback_census.py --seed <fresh>

Pre-registered at 8ec7b91b (research/R-CL1065-2-readback-audit-four-steps.md
section 4), committed alone after it. It carries the census mechanism itself
(terms, scope, declarations, `check`), so the build can move it unchanged
into adaptive_apex/research/readback_census.py. *(2026-12-04, after its results
at 63eb0bf7: moved there by the build, and imported here; the plants are
unchanged.)*

THE QUESTION. Which code reads a held-out answer (a judged row's verdict, its
g1 state, its holdout block, or the judged stores), and for what. A reader in
a module that CHOOSES A RULE is forbidden: that is the adaptive read-back
Dwork et al. 2015 warn of. Every other reader must be declared with its role,
so a new one is a reviewed act.

Reads sources IN MEMORY ({path: text}); plants edit the mapping; nothing is
written. No clock. Seeded only.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from typing import List, Mapping, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {"plants": ["P-FORBID", "P-UNDECLARED", "P-STALE"], "twin": "T-TWIN",
       "red": ["P-FORBID: a final_pass read planted in a rule-choosing module must read FORBIDDEN, naming it",
               "P-UNDECLARED: a g1_state read planted in a research module with no declared reader must read UNDECLARED, naming it",
               "P-STALE: a declared reader with its held-out term removed must read STALE, naming it"],
       "green": ["T-TWIN: the same planted function in the same module reading a development-side field (stage) must be silent",
                 "HEAD: the tree as committed must read clean (no undeclared, no forbidden, no stale)"],
       "same_path": "every arm goes through the same check() over the same in-memory sources, differing only in the planted text",
       "seeds": {"fixed": [1065, 20261204], "fresh": "passed as --seed, distinct from 1065, 20261204, 2026120414 and 2026120416 (pre-registered at 8ec7b91b)"}}

FIXED_SEEDS = (1065, 20261204)
REFUSED_FRESH = (1065, 20261204, 2026120414, 2026120416)

from adaptive_apex.research.readback_census import (  # noqa: E402  moved here by the build
    DECLARED, RULE_CHOOSERS, TERMS, check, definitions, load, scan, store_names)


def _plant(fn: str, field: str) -> str:
    return (f"\n\ndef {fn}(row):\n    \"\"\"planted by the R-CL1065-2 gate\"\"\"\n"
            f"    return row.get(\"{field}\")\n")


def run_seed(sources: Mapping[str, str], seed: int) -> dict:
    rng = random.Random(seed)
    fn = f"planted_{rng.randrange(10**6):06d}"
    chooser = rng.choice(sorted(p for p in RULE_CHOOSERS if p in sources))
    readers = {p for p, _ in scan(sources)}
    quiet = sorted(p for p in sources if p.startswith("adaptive_apex/research/")
                   and p not in readers and p not in RULE_CHOOSERS and p not in DECLARED)
    other = rng.choice(quiet)
    stale_p = rng.choice(sorted(p for p, d in DECLARED.items()
                                if p in sources and any(not k.startswith("module::") for k in d)))
    stale_d = rng.choice(sorted(k for k in DECLARED[stale_p] if not k.startswith("module::")))

    arms = {}
    head = check(sources)
    arms["HEAD"] = {"want": "clean", "got": head,
                    "ok": not (head["undeclared"] or head["forbidden"] or head["stale"])}

    s = dict(sources); s[chooser] += _plant(fn, "final_pass")
    r = check(s)
    arms["P-FORBID"] = {"module": chooser, "fn": fn, "got": r,
                        "ok": r["forbidden"] == [(chooser, fn)] and not r["undeclared"]}

    s = dict(sources); s[chooser] += _plant(fn, "stage")
    r = check(s)
    arms["T-TWIN"] = {"module": chooser, "fn": fn, "got": r,
                      "ok": not (r["forbidden"] or r["undeclared"] or r["stale"])}

    s = dict(sources); s[other] += _plant(fn, "g1_state")
    r = check(s)
    arms["P-UNDECLARED"] = {"module": other, "fn": fn, "got": r,
                            "ok": r["undeclared"] == [(other, fn)] and not r["forbidden"]}

    s = dict(sources)
    for name, text in definitions(sources[stale_p]):
        if name == stale_d:
            gutted = TERMS.sub("ELIDED", text)
            for nm in store_names(sources[stale_p]):
                gutted = re.sub(r"\b" + re.escape(nm) + r"\b", "ELIDED", gutted)
            s[stale_p] = sources[stale_p].replace(text, gutted, 1)
    r = check(s)
    arms["P-STALE"] = {"module": stale_p, "def": stale_d, "got": r,
                       "ok": (stale_p, stale_d) in r["stale"] and not r["forbidden"]}
    return {"seed": seed, "arms": arms, "all_ok": all(a["ok"] for a in arms.values())}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--root", default=REPO)
    a = ap.parse_args(argv)
    if a.seed in REFUSED_FRESH:
        print(f"fresh seed {a.seed} refused: it equals a fixed or an earlier fresh seed", file=sys.stderr)
        return 2
    sources = load(a.root)
    runs = [run_seed(sources, sd) for sd in FIXED_SEEDS + (a.seed,)]
    adopt = all(r["all_ok"] for r in runs)
    print(json.dumps({"gate": "mc_cl1065_readback_census", "prereg": "8ec7b91b", "R24": R24,
                      "scope_files": len(sources), "runs": runs,
                      "verdict": "ADOPT R-1" if adopt else "NOT ADOPTED"}, indent=1, default=list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
