"""The read-back census: which code reads a held-out answer, and for what (F217 / CL-1065, R-CL1065-2).

THE GAP, NAMED (R3). Nothing in the estate said which code may read a held-out answer (a judged row's
verdict, its g1 state, its holdout block, or the judged stores), or for what. The one-way rule lived per
module (`spawn_priors`: *"sets what is TRIED, never what PASSES"*). So every new reader was admitted
silently, and a reader that chose a rule from earlier held-out answers, the adaptive reuse Dwork et al.
2015 warn of (*"the choice of hypotheses depends on previous analyses performed on the dataset"*), could
be added by any build and nothing would say so. The audit that found none on 2026-12-04 is
`research/R-CL1065-2-readback-audit-four-steps.md` (READY; gate `scripts/mc_cl1065_readback_census.py`
at e3fb4532, ADOPT R-1 on three seeds).

WHAT IT DOES THAT NO CHECK REQUIRES. Every reader is declared by (file, top-level definition) with a role
(`ROLES`); a held-out read in a module that CHOOSES a rule (`RULE_CHOOSERS`) is FORBIDDEN; a new reader is
UNDECLARED until someone declares its role here, which makes each new read-back a reviewed act; and a
declaration whose definition no longer reads is STALE, so the table cannot rot into a list of names.
`tests/test_cl1065_readback_census.py` pins the tree clean. It is the reverse of R-CL-30's valve
(`tests/test_overlay_adoption_2026_09_03.py::test_the_judge_has_no_access_to_stamps`).

ITS LIMITS, STATED. It sees what its terms name, in the scope it reads: a held-out answer read under another
name, or through a derived store, is invisible to it. Inside `run_cell_pipeline` and `main`, which both
screen and judge, it cannot split the lines; they are declared JUDGE, and the screen's own read is
`dated[:dev_n]` (the audit's step 1). It reads its own scope minus itself (`SELF`).

THE OWED EXPERIMENT (R-3). The ALLOCATION readers steer where tries are spent. Whether that inflates held-out
passes at our n is unmeasured; it is owed when `hunt_allocation`'s focus moves, or
`spawn_priors.family_prior_reading` reads ADOPTED.

Pure over a {path: text} mapping; `load` is the one file reader. No clock, no randomness.
"""
from __future__ import annotations

import ast
import glob
import os
import re
from typing import Dict, List, Mapping, Set, Tuple

VERSION = "readback-census-1"
SELF = "adaptive_apex/research/readback_census.py"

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
                                 "summarise": "RECORD",
                                 # F287 / CL-1232: the judged leg's class rate and its
                                 # pooled count; a measurement, it chooses no rule
                                 "class_judged_counts": "RECORD", "pooled_judged": "RECORD"},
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
    _R + "hunt_allocation.py": {"fold_arms": "ALLOCATION", "find_instruments": "RECORD"},
    _R + "intraday_scope.py": {"_net_sharpe": "ALLOCATION"},
    _R + "judged_replay.py": {"attribute": "RECORD"},
    _R + "judgement_record.py": {"counts": "RECORD", "reconcile": "RECORD", "summary_verdict": "RECORD"},
    _R + "loop_record.py": {"Judgement": "WRITER", "journaled_judge": "WRITER"},
    _R + "performance_profile.py": {"record": "RECORD"},
    _R + "premium_stage.py": {"PremiumStage": "JUDGE"},
    _R + "presample_rejudge.py": {"_rows": "COUNTED_RETRY", "module::FAILURES": "COUNTED_RETRY",
                                  "module::PASSES": "COUNTED_RETRY"},
    _R + "queue_ab.py": {"tally": "RECORD"},
    # F01 / CL-1294 (b0d9befa0), declared 2026-12-24 under CL-1673: the nightly replay SELECTS
    # judged rows to re-run and records whether they reproduce; GATES False, chooses no rule.
    # (the full path, not _R +: CL-1294's twin reads any other spelling as an import)
    "adaptive_apex/research/replay_record.py": {"manifest_rows": "RECORD", "module::STORES": "RECORD"},
    _R + "selection_overfit.py": {"SelectionOverfit": "RECORD"},
    # F303 / CL-1310, CL-1311 (session A7, 2026-12-24): "holdout" here is the KEY of each record's
    # own window, written beside "development"; they read no verdict, holdout block or judged store
    # and choose no rule (research/R-F303-stress-scenarios.md).
    _R + "stress_replay.py": {"replay": "RECORD"},
    _R + "timing_luck.py": {"phase_sweep": "RECORD", "reading": "RECORD"},
    _R + "spawn_priors.py": {"family_prior_reading": "ALLOCATION", "pooled_family_prior": "ALLOCATION"},
    _R + "sufficiency_attribution.py": {"load_rows": "RECORD", "module::STORE": "RECORD"},
    # F283 / CL-1134, CL-1401 (session A13, 2026-12-11, 85ff6479; declared late, at amos-assistant's S1
    # report): the return router's maturation legs read the judged rows' holdout skewness and kurtosis
    # (family MinTRL) and the verdict-of-record pass row (triple penance) ONLY to size the window after
    # which a FORWARD paper outcome is credited; no strategy rule, parameter or try is chosen from them
    # (the same read as forward_expectation's, FORWARD).
    "adaptive_apex/prospecting/boundary_learning.py": {"recorded_outcomes": "FORWARD"},
    "adaptive_apex/prospecting/maturation_legs.py": {"family_mintrl_leg": "FORWARD"},
    # F331 / CL-1412 (session A13, 2026-12-11, bc1f2997; declared late, as above): P-R40's arms count
    # final_pass per arm (table vs shadow slice) to step stamp-class weights, which steer WHERE attention
    # goes, never which rule; the weights have no reader yet (CL-1443). R-3's owed experiment covers it.
    "adaptive_apex/prospecting/vindication_arms.py": {"measure": "ALLOCATION"},
    # F321 / CL-1440 (session A5, 2026-12-18, 868497fe; declared late, at amos-assistant's S1 report):
    # C-O9's edge-life fold reads bg_passes/bg_failures ONLY through forward_edge_check.verdict_dates,
    # to cut each frozen rule's FRESH window at its verdict of record; it reads forward bars after that
    # day, is reported in the index basis and applied nowhere (R-CL1440-1), and chooses no rule.
    "adaptive_apex/prospecting/edge_life.py": {"strategies_from_stores": "FORWARD"},
    # F06 / CL-1479 (session A13, 2026-12-21): reads each judged row's regime_weight_station and
    # regime_weights_in_sample ONLY to append a dated regime_label correction to a -NESTED trial the
    # pool already counts; it reads no verdict and chooses no rule, parameter or try.
    _R + "nested_label_correction.py": {"apply": "RECORD", "module::JUDGED_STORES": "RECORD",
                                         "plan": "RECORD"},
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
            if rel == SELF:
                continue
            with open(p, encoding="utf-8") as fh:
                out[rel] = fh.read()
    return out
