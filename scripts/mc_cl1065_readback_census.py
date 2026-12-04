"""R-CL1065-2's gate: the read-back census, and its four plants.

    py -3.14 scripts/mc_cl1065_readback_census.py --seed <fresh>

Pre-registered at 8ec7b91b (research/R-CL1065-2-readback-audit-four-steps.md
section 4), committed alone after it. It carries the census mechanism itself
(terms, scope, declarations, `check`), so the build can move it unchanged
into adaptive_apex/research/readback_census.py.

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
import ast
import glob
import json
import os
import random
import re
import sys
from typing import Dict, List, Mapping, Optional, Set, Tuple

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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

#: A held-out answer, by the words the judged rows and stores carry.
TERMS = re.compile(r"FINAL PASS|final_pass|g1_state|[\"']holdout[\"']|bg_passes|bg_failures")
SCOPE = ("adaptive_apex/research/*.py", "adaptive_apex/prospecting/*.py", "scripts/loop_background.py")

ROLES = {
    "ALLOCATION": "aggregate answers steer WHERE tries are spent, never which rule (G2)",
    "ADVERSARIAL": "answers can only make a pass harder",
    "COUNTED_RETRY": "a failed answer allows a counted, bounded retry of the same cell",
    "FORWARD": "serves the forward judge or reads forward evidence",
    "JUDGE": "computes or writes the held-out answer itself",
    "RECORD": "records, counts or reports; decides nothing that is tried",
    "STEERS_AWAY": "an answer can only park or remove tries",
    "WRITER": "writes, closes or journals judged rows",
}

#: Modules that CHOOSE a rule or its parameters. Any held-out read here is FORBIDDEN.
RULE_CHOOSERS = ("adaptive_apex/research/screen_core.py", "adaptive_apex/research/shape_prior.py",
                 "adaptive_apex/research/parameter_plateau.py", "adaptive_apex/research/pilot_test.py")

#: Every reader at the pre-registration's tree, by (file, top-level definition), with its role
#: (research/R-CL1065-2-readback-audit-four-steps.md table 1.1 and section 3.1).
_R = "adaptive_apex/research/"
DECLARED: Dict[str, Dict[str, str]] = {
    _R + "batch_control.py": {"close_due": "WRITER", "close_week": "WRITER"},
    _R + "cell_prediction.py": {"fit_from_repo": "RECORD", "judged_actuals": "RECORD"},
    _R + "convention_recheck.py": {"owed_at": "ADVERSARIAL"},
    _R + "cost_sensitivity.py": {"fold_judged_rows": "RECORD", "judged_point": "RECORD",
                                 "summarise": "RECORD"},
    _R + "creation_feedback.py": {"tier_counts": "RECORD"},
    _R + "creation_gate.py": {"context": "STEERS_AWAY"},
    _R + "creation_route.py": {"fold_judged": "RECORD"},
    _R + "fill_convention.py": {"FillPlan": "RECORD"},
    _R + "fit_arms.py": {"ArmScore": "RECORD"},
    _R + "forward_edge_check.py": {"edge_check_from_stores": "FORWARD"},
    _R + "forward_expectation.py": {"Figures": "FORWARD", "figures": "FORWARD", "judged_rows": "FORWARD",
                                    "module::JUDGED_STORES": "FORWARD", "module::TESTS": "FORWARD"},
    _R + "hold_route.py": {"judge_hold": "JUDGE"},
    _R + "holdout_discipline.py": {"HoldoutDecision": "COUNTED_RETRY", "clamp": "COUNTED_RETRY",
                                   "computed_final": "COUNTED_RETRY", "decide": "COUNTED_RETRY",
                                   "read_prior": "COUNTED_RETRY"},
    _R + "hunt_allocation.py": {"fold_arms": "ALLOCATION"},
    _R + "intraday_scope.py": {"_net_sharpe": "ALLOCATION"},
    _R + "judged_replay.py": {"attribute": "RECORD"},
    _R + "judgement_record.py": {"counts": "RECORD", "reconcile": "RECORD", "summary_verdict": "RECORD"},
    _R + "loop_record.py": {"Judgement": "WRITER", "journaled_judge": "WRITER"},
    _R + "performance_profile.py": {"record": "RECORD"},
    _R + "premium_stage.py": {"PremiumStage": "JUDGE"},
    _R + "presample_rejudge.py": {"_rows": "COUNTED_RETRY", "module::FAILURES": "COUNTED_RETRY",
                                  "module::PASSES": "COUNTED_RETRY"},
    _R + "queue_ab.py": {"tally": "RECORD"},
    _R + "selection_overfit.py": {"SelectionOverfit": "RECORD"},
    _R + "spawn_priors.py": {"family_prior_reading": "ALLOCATION", "pooled_family_prior": "ALLOCATION"},
    _R + "sufficiency_attribution.py": {"load_rows": "RECORD", "module::STORE": "RECORD"},
    # run_cell_pipeline and main both screen and judge; the census cannot split their lines (the
    # stated limit): the screen's own read is dated[:dev_n], read at step 1.
    "scripts/loop_background.py": {"_as_of_date": "RECORD", "_intraday_order": "ALLOCATION",
                                   "_prior_cell_reads": "COUNTED_RETRY", "_prior_cell_rows": "COUNTED_RETRY",
                                   "holdout_note_for": "JUDGE", "judge_survivor": "JUDGE", "main": "JUDGE",
                                   "module::FAILURES": "WRITER", "module::PASSES": "WRITER",
                                   "module::_DISCIPLINE_FIELDS": "COUNTED_RETRY",
                                   "run_cell_pipeline": "JUDGE"},
}
assert all(r in ROLES for d in DECLARED.values() for r in d.values())


def definitions(src: str) -> List[Tuple[str, str]]:
    """(name, text) of every top-level node, the module docstring skipped."""
    lines = src.splitlines()
    out = []
    for n in ast.parse(src).body:
        if isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant):
            continue
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = n.name
        elif isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name):
            name = "module::" + n.targets[0].id
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
            name = "module::" + n.target.id
        else:
            name = "module::" + type(n).__name__
        out.append((name, "\n".join(lines[n.lineno - 1:n.end_lineno])))
    return out


def store_names(src: str) -> Set[str]:
    """Module-level names bound to a held-out term (e.g. PASSES = .../bg_passes.jsonl)."""
    return {name[len("module::"):] for name, text in definitions(src)
            if name.startswith("module::") and TERMS.search(text)}


def _module_of(path: str) -> str:
    return path[:-3].replace("/", ".")


def scan(sources: Mapping[str, str]) -> Set[Tuple[str, str]]:
    """Every (file, definition) that names a held-out term, or a name bound to one
    (in its own module, or imported by name from a module in scope)."""
    bound = {_module_of(p): store_names(s) for p, s in sources.items()}
    hits = set()
    for path, src in sources.items():
        names = set(bound.get(_module_of(path), set()))
        for n in ast.parse(src).body:
            if isinstance(n, ast.ImportFrom) and n.module in bound:
                names |= {a.asname or a.name for a in n.names if a.name in bound[n.module]}
        word = re.compile(r"\b(" + "|".join(map(re.escape, sorted(names))) + r")\b") if names else None
        for name, text in definitions(src):
            if TERMS.search(text) or (word and not name.startswith("module::") and word.search(text)):
                hits.add((path, name))
    return hits


def check(sources: Mapping[str, str], declared: Mapping[str, Mapping[str, str]] = None,
          rule_choosers=RULE_CHOOSERS) -> dict:
    declared = DECLARED if declared is None else declared
    hits = scan(sources)
    forbidden = sorted(h for h in hits if h[0] in rule_choosers)
    undeclared = sorted(h for h in hits if h[0] not in rule_choosers
                        and h[1] not in declared.get(h[0], {}))
    stale = sorted((p, d) for p, defs in declared.items() for d in defs
                   if p in sources and (p, d) not in hits)
    return {"undeclared": undeclared, "forbidden": forbidden, "stale": stale,
            "readers": len(hits)}


def load(root: str) -> Dict[str, str]:
    out = {}
    for pat in SCOPE:
        for p in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            with open(p, encoding="utf-8") as fh:
                out[rel] = fh.read()
    return out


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
