"""I38e HC-STRUCTURE — functions no ordinary function in this estate is as
long as, with the stages they hold sharing one set of locals; the backlog
recorded, what JOINS it named.

THE GAP, NAMED BEFORE THE BUILD (R3). CL-19: `scripts/loop_background.py::
main` was 1,496 lines — universe merge, budgeting, data gates, effect gates,
screen, spawn, pilot and record-keeping sharing one function's locals and
control flow — and nothing measured it; the fault was found by a human
reading the file. The research note's break test B2 found it fits no other
route: not a reference item, not a planted truth, not a claim. It is a
property of the code's SHAPE, which only a structure metric can see.

WHAT IS MEASURED (every night, by the parser, over `adaptive_apex/`,
`scripts/` and `tools/`):
  length       lines from `def` to the last line of the body.
  locals       distinct names the function assigns — the "shared locals"
               CL-19 names; a function whose stages were split would carry
               each stage's locals in its own frame.

THE THRESHOLD, WITH ITS BASIS (R1). Measured 2026-10-04 over 5,896
functions: median 12 lines, p90 46, p95 67, p99 127. LENGTH = 200 is chosen
a priori at roughly 1.5x the measured p99, so it names only what no
ordinary function here approaches (17 functions that day, the checker's
own `run_full_assurance` at 972 among them — the lens names itself first).
LOCALS = 40 is chosen a priori as the companion: a 200-line function with
few locals is a long table, not stages. Neither is a ruling; both are in
the record so a ruling can replace them.

THE READING. The first run RECORDS the backlog (`data/health/structure_
state.json`) and raises nothing — the standing seventeen are a known
condition, listed, not seventeen work orders nobody ruled. Every later
night: a function that JOINS the backlog is AMBER by name with its length
and locals; one that leaves it shrinks the record. GREEN when nothing
joined; the counts and the three longest are always printed. In SHADOW
under H68 until benchmark class K18 (a planted long function; its twin the
same body split into stations) is caught on an unseen seed.

WHAT IT IS NOT. Not a style rule: a long function is named, never failed;
whether to split it is the owner's. Not a measure of coupling between
modules (`H42.interface_complexity` is that).
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.structure"
STATE_BASENAME = "structure_state.json"
REPORT_BASENAME = "structure.json"
ROOTS = ("adaptive_apex", "scripts", "tools")
#: chosen a priori, 2026-10-04; basis in the module docstring
LENGTH = 200
LOCALS = 40
COMPONENT = (50, "Harness itself")


def _locals_of(fn: ast.AST) -> int:
    names = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            names.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node is not fn:
            names.add(node.name)
    return len(names)


def survey(root: str = ".") -> Dict[str, object]:
    """{"over": {key: {"length", "locals"}}, "functions": n, "longest": [...]}"""
    base = Path(root)
    over: Dict[str, Dict[str, int]] = {}
    longest: List[Tuple[int, str]] = []
    n = 0
    for sub in ROOTS:
        folder = base / sub
        if not folder.is_dir():
            continue
        for p in sorted(folder.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            rel = p.relative_to(base).as_posix()
            for node in ast.walk(tree):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                n += 1
                length = (node.end_lineno or node.lineno) - node.lineno + 1
                key = f"{rel}::{node.name}"
                longest.append((length, key))
                if length > LENGTH:
                    over[key] = {"length": length, "locals": _locals_of(node)}
    longest.sort(reverse=True)
    return {"over": over, "functions": n, "longest": longest[:5]}


def _load(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            got = json.load(fh)
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) else None


def structure_receipt(run_on: str, root: str = ".", health_root: Optional[str] = None,
                      read_only: bool = False, shadow: bool = False
                      ) -> Tuple[CheckReceipt, dict]:
    health_root = health_root or os.path.join(root, "data", "health")
    got = survey(root)
    over = got["over"]
    state_path = os.path.join(health_root, STATE_BASENAME)
    state = _load(state_path)
    first = state is None or not isinstance(state.get("over"), list)
    if first:
        state = {"recorded_on": run_on, "over": sorted(over)}
    recorded = set(state["over"])
    joined = sorted(k for k in over if k not in recorded)
    # TWO TIERS (F20 / CL-1018, 2026-12-01, `record_diff.py`): raise what joined
    # since the previous run's report, in full; count the backlog since the record.
    from .record_diff import baseline, describe, two_tiers
    report_path = os.path.join(health_root, REPORT_BASENAME)
    prev, prev_on = baseline(report_path, ("over",), run_on)
    tiers = two_tiers(list(over), prev, recorded, prev_on)
    kept = {"recorded_on": state["recorded_on"], "over": sorted(recorded & set(over))}
    if not read_only:
        os.makedirs(health_root, exist_ok=True)
        for path, obj in ((state_path, kept),
                          (report_path,
                           dict(got, run_on=run_on, joined=joined,
                                joined_since_last_run=list(tiers.raised),
                                backlog=tiers.backlog, previous_run_on=tiers.previous_run_on,
                                length_threshold=LENGTH, locals_threshold=LOCALS))):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)
    staged = [k for k, v in over.items() if v["locals"] > LOCALS]
    top = "; ".join(f"{k} {l} lines" for l, k in got["longest"][:3])
    counts = (f"{len(over)} of {got['functions']} functions over {LENGTH} lines, {len(staged)} of "
              f"them with more than {LOCALS} locals (stages sharing one frame); longest: {top}")
    if got["functions"] == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no function found to survey"
    elif first:
        outcome, detail = "SKIPPED", f"recorded tonight, nothing to compare with yet: {counts}"
    elif not tiers.compared:
        outcome, detail = "SKIPPED", (
            "no previous report to compare with, so nothing is raised tonight and tonight's "
            "is recorded; " + describe(tiers, "function(s)", state["recorded_on"], REPORT_BASENAME)
            + f" || {counts}")
    elif tiers.raised:
        named = "; ".join(f"{k} ({over[k]['length']} lines, {over[k]['locals']} locals)"
                          for k in tiers.raised)
        outcome, detail = "AMBER", (
            f"{len(tiers.raised)} function(s) joined the over-{LENGTH} set since the last run "
            f"({tiers.previous_run_on}): {named} || "
            + describe(tiers, "function(s)", state["recorded_on"], REPORT_BASENAME) + f" || {counts}")
    else:
        outcome, detail = "GREEN", (
            f"nothing joined the over-{LENGTH} set since {tiers.previous_run_on}; "
            + describe(tiers, "function(s)", state["recorded_on"], REPORT_BASENAME) + f"; {counts}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=f"roots: {', '.join(ROOTS)}; thresholds {LENGTH}/{LOCALS} (a priori, stated)",
                        detail=detail), got
