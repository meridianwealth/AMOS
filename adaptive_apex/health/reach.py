"""I19 HC-REACH — what is built, and what does anything that runs reach?

THE GAP, NAMED BEFORE THE BUILD (R3). The checker grades a requirement by
whether code cites it and a test pins it. It never asks whether anything that
RUNS reaches the code. In that absence a module can be built, tested and
dead: the nested regime test, the ensemble station, the permutation test and
the regime exit and forecast modules are all in the fault log for it (CL-04,
CL-05, CL-28, CL-51, CL-52), and the benchmark's built-not-called plant was
missed on every seed, or raised the same alarm on a wired twin.

MEASURED THE DAY THIS WAS WRITTEN (2026-10-02). Of 490 modules under the
package, 258 are in the import closure of nothing that runs — not one of the
standing loops, not the nightly — and 187 of those are imported by a test. In
the 232 modules that are reached, 143 of 1,304 public top-level functions and
classes are referenced by no reached file. All five logged faults are among
them, found without being named.

WHAT THIS DOES. "What runs" is derived: the daemon manager's own table of
standing loops, plus the nightly. Their import closures are the reached
files. A module outside every closure is UNREACHED. A public top-level
function or class in a reached module whose name no reached file uses — as a
name, an attribute, an import or a dispatch string — is UNCALLED. Both lists
are written in full to `reach.json` beside the other health stores every
night.

An alarm on 258 modules would be a storm and would say nothing new each
night. So the lists are RECORDED the first night, and what the nightly raises
is a module or a function that has JOINED them since: built and not wired, or
wired and since cut off. The record shrinks when something is wired; it never
grows by itself — a new unreached module is named until a recorded act
accepts it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark planted one
module. This lists every module and function nothing reaches, which is the
backlog the audit of 2026-10-01 could only sample.

LIMITS, STATED. Reach is by NAME, not by a call graph: a function reached
only through `getattr` on a computed string would read uncalled, and a name
shared by two functions counts for both (grade A basis for the caution:
Salis et al., PyCG, ICSE 2021 — static Python call graphs reach about 70%
recall; this rule claims less and says so). A script run by hand or by a
scheduled task other than the nightly is not "what runs" here, so a module
only such a script uses reads unreached. The first night raises nothing: it
records.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .ledger import CheckReceipt

QUESTION_ID = "HC.reach"
STATE_BASENAME = "reach_state.json"
REPORT_BASENAME = "reach.json"
PACKAGE = "adaptive_apex"
NIGHTLY = "scripts/run_health_checker.py"


def entries(root: str = ".") -> List[str]:
    """What runs: the daemon manager's standing loops, and the nightly."""
    from scripts import daemon_manager

    out = {argv[0] for argv, _log in daemon_manager.LOOPS.values()}
    out.add(NIGHTLY)
    return sorted(e for e in out if (Path(root) / e).is_file())


def reached_files(root: str = ".") -> Set[str]:
    from ..governance.import_closure import closure_relpaths

    out: Set[str] = set()
    for e in entries(root):
        out.update(closure_relpaths([e], root))
    return out


def _names(tree) -> Set[str]:
    out: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            out.add(node.id)
        elif isinstance(node, ast.Attribute):
            out.add(node.attr)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update(a.name.split(".")[-1] for a in node.names)
        elif (isinstance(node, ast.Constant) and isinstance(node.value, str)
              and node.value.isidentifier()):
            out.add(node.value)
    return out


def survey(root: str = ".") -> dict:
    """{"unreached": [module], "uncalled": ["module::name"], counts}."""
    base = Path(root)
    live = reached_files(root)
    modules = sorted(
        p.relative_to(base).as_posix() for p in (base / PACKAGE).rglob("*.py")
        if "__pycache__" not in p.parts and p.name != "__init__.py")
    unreached = [m for m in modules if m not in live]
    used: Set[str] = set()
    defs: List[Tuple[str, str]] = []
    for rel in sorted(live):
        try:
            tree = ast.parse((base / rel).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        used |= _names(tree)
        if rel.startswith(PACKAGE + "/"):
            for node in tree.body:
                if (isinstance(node, (ast.FunctionDef, ast.ClassDef))
                        and not node.name.startswith("_")):
                    defs.append((rel, node.name))
    uncalled = sorted(f"{rel}::{name}" for rel, name in defs if name not in used)
    return {"unreached": unreached, "uncalled": uncalled,
            "modules": len(modules), "reached": len(modules) - len(unreached),
            "defs": len(defs)}


def _load(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def reach_receipt(run_on: str, root: str = ".",
                  health_root: Optional[str] = None,
                  read_only: bool = False, shadow: bool = False
                  ) -> Tuple[CheckReceipt, dict]:
    """``shadow``: not adopted by the detector gate (`detector_changes.py`),
    so what would be an alarm is reported as a measurement."""
    health_root = health_root or os.path.join(root, "data", "health")
    got = survey(root)
    state_path = os.path.join(health_root, STATE_BASENAME)
    state = _load(state_path)
    first = state is None
    if first:
        state = {"recorded_on": run_on, "unreached": got["unreached"],
                 "uncalled": got["uncalled"]}
    new_modules = sorted(set(got["unreached"]) - set(state["unreached"]))
    new_defs = sorted(set(got["uncalled"]) - set(state["uncalled"]))
    # the record shrinks as things are wired; it never grows by itself
    kept = {"recorded_on": state["recorded_on"],
            "unreached": sorted(set(state["unreached"]) & set(got["unreached"])),
            "uncalled": sorted(set(state["uncalled"]) & set(got["uncalled"]))}
    if not read_only:
        os.makedirs(health_root, exist_ok=True)
        for path, obj in ((state_path, kept),
                          (os.path.join(health_root, REPORT_BASENAME),
                           dict(got, run_on=run_on, new_modules=new_modules,
                                new_functions=new_defs))):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)

    counts = (f"{len(got['unreached'])} of {got['modules']} modules are "
              f"reached by nothing that runs, and {len(got['uncalled'])} of "
              f"{got['defs']} public functions in reached modules are used by "
              "no reached file")
    if got["modules"] == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no module found to survey"
    elif first:
        outcome, detail = "SKIPPED", (
            f"recorded tonight, nothing to compare with yet: {counts}")
    elif new_modules or new_defs:
        named = ([f"{m} (module, in no closure)" for m in new_modules]
                 + [f"{d.split('::')[1]} in {d.split('::')[0]} (used by no "
                    "reached file)" for d in new_defs])
        more = f" (+{len(named) - 6} more)" if len(named) > 6 else ""
        outcome, detail = "AMBER", (
            f"{len(named)} built and not reached since the record of "
            f"{state['recorded_on']}: " + "; ".join(named[:6]) + more)
    else:
        outcome, detail = "GREEN", (
            f"nothing has joined the unreached since {state['recorded_on']}; "
            f"{counts} (listed in {REPORT_BASENAME})")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it "
            "would read AMBER: " + detail)
    return CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"entries: {', '.join(entries(root))}",
        detail=detail), got
