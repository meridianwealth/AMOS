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
standing loops, plus the nightly, plus every scheduled `.cmd`'s script
(CL-1419). Their import closures are the reached
files. A module outside every closure is UNREACHED. A public top-level
function or class in a reached module whose name no reached file uses — as a
name, an attribute, an import or a dispatch string — is UNCALLED. Both lists
are written in full to `reach.json` beside the other health stores every
night.

An alarm on 258 modules would be a storm and would say nothing new each
night. So the lists are RECORDED the first night, and what the nightly raises
is a module or a function that has JOINED them since: built and not wired, or
wired and since cut off. The record shrinks when something is wired; it never
grows by itself — ~~a new unreached module is named until a recorded act
accepts it~~.

*Dated correction, 2026-12-01 (F20 / CL-993, session A8):* no recorded act
was ever built, so "named until accepted" meant AMBER every night from
2026-10-04 (54 of 54, 6 -> 206 since the record). The six names a receipt
printed hid whatever joined tonight; the benchmark's K03 plant was missed
for it. What is RAISED is now what joined since the PREVIOUS RUN, named in
full. What joined since the record is the BACKLOG, counted in every receipt
and listed in `reach.json`. A module or function only a `tools/` or
`scripts/` file reaches is listed as HAND-RUN, not raised (`hand_run`). See
`record_diff.py`, and research/R-CL993-2-saturated-record-alarms-four-steps.md
(gate `scripts/mc_cl993_reach_two_tiers.py`).

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The benchmark planted one
module. This lists every module and function nothing reaches, which is the
backlog the audit of 2026-10-01 could only sample.

LIMITS, STATED. Reach is by NAME, not by a call graph: a function reached
only through `getattr` on a computed string would read uncalled, and a name
shared by two functions counts for both (grade A basis for the caution:
Salis et al., PyCG, ICSE 2021 — static Python call graphs reach about 70%
recall; this rule claims less and says so). ~~A script run by hand or by a
scheduled task other than the nightly is not "what runs" here, so a module
only such a script uses reads unreached.~~ The first night raises nothing: it
records.

*Dated correction, 2026-12-11 (F20 / CL-1419, session A10):* the struck
sentence held for the Health Watcher (every five minutes) and the nightly
backup, which are scheduled, not run by hand, while the store-write census
already read all three scheduled processes from `scripts/*.cmd`: two owners
of one population disagreed. "What runs" now takes the scheduled processes
from that one reader, `store_write_census.scheduled_scripts`, so a new
scheduled `.cmd` joins without an edit here. A script run by hand is still
not "what runs" (it is HAND-RUN, `hand_run`). Measured on the tree at
a99daa8a: adding the two moved no entry today (123 unreached, 330 uncalled
both ways); the gap was latent.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import ast
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .ledger import CheckReceipt

QUESTION_ID = "HC.reach"
STATE_BASENAME = "reach_state.json"
REPORT_BASENAME = "reach.json"
PACKAGE = "adaptive_apex"
NIGHTLY = "scripts/run_health_checker.py"


def entries(root: str = ".") -> List[str]:
    """What runs: the daemon manager's standing loops, the nightly, and every
    scheduled process (F20 / CL-1419): the script each `scripts/*.cmd` runs,
    read by the store-write census's own reader so the two censuses cannot
    disagree about the scheduled population again."""
    from scripts import daemon_manager
    from ..governance.store_write_census import scheduled_scripts

    out = {argv[0] for argv, _log in daemon_manager.LOOPS.values()}
    out.add(NIGHTLY)
    out.update(scheduled_scripts(root).values())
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


def package_modules(root: str = ".") -> List[str]:
    """Every module file under the package, the census's universe."""
    base = Path(root)
    return sorted(
        p.relative_to(base).as_posix() for p in (base / PACKAGE).rglob("*.py")
        if "__pycache__" not in p.parts and p.name != "__init__.py")


def tree_digest(root: str = ".") -> str:
    """A content digest of every file the closure walker can read — the
    first-party roots' `.py` files, path and bytes — so a reader can VERIFY
    that a census still describes the tree in front of it (F30, CL-129).

    Content, not modification time: a copied estate (the benchmark's) keeps
    its digest, and a file touched without change does not move it — the
    verifying-trace rule of Mokhov, Mitchell & Peyton Jones, JFP 2020 §5.2,
    where a stored result is reused only while the hashes it was computed
    from still match. The walker reads `.py` files only, so nothing else
    can change a closure and nothing else is hashed."""
    import hashlib
    from ..governance.import_closure import FIRST_PARTY_ROOTS

    base = Path(root)
    h = hashlib.sha256()
    for top in FIRST_PARTY_ROOTS:
        for p in sorted((base / top).rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            try:
                body = p.read_bytes()
            except OSError:
                continue
            h.update(p.relative_to(base).as_posix().encode("utf-8") + b"\0" + body + b"\0")
    return h.hexdigest()


def survey(root: str = ".") -> dict:
    """{"unreached": [module], "uncalled": ["module::name"], counts, and the
    positive record: "reached_files" and the "tree_digest" it was taken on}.

    The digest is taken BEFORE the closure, so a file that changes while the
    census runs leaves a digest the tree no longer matches, and every reader
    recomputes rather than trusting a census of a tree that never existed."""
    base = Path(root)
    digest = tree_digest(root)
    live = reached_files(root)
    modules = package_modules(root)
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
            "defs": len(defs), "reached_files": sorted(live),
            "tree_digest": digest}


@dataclass(frozen=True)
class ReachView:
    """What a reader of the census may say about a file, and on what basis.

    THE GAP (F30, CL-129). The census recorded only what it found UNREACHED,
    so a reader could say "reached" of a file only by its absence from that
    list — and a file born after the census was absent from it too. Absence
    from a census is not presence in a closure. This view answers from a
    POSITIVE record, on one of three bases:

      census       the census's digest matches the tree: its reached list is
                   today's truth.
      live         it does not (or carries none): the closure is recomputed
                   now, by the same walker, over the tree in front of us.
      unverified   neither is possible (no entry exists under this root): the
                   census's positive list alone, so a file it never saw reads
                   UNCENSUSED — never reached.
    """
    reached: frozenset
    unreached: frozenset
    basis: str
    note: str

    def state(self, rel: str) -> str:
        """reached | unreached | uncensused."""
        if rel in self.reached:
            return "reached"
        if rel in self.unreached:
            return "unreached"
        return "uncensused"


def verified_reach(root: str, census: Optional[dict]) -> ReachView:
    """The census, verified against the tree, or the closure recomputed."""
    census = census or {}
    digest = tree_digest(root)
    recorded = census.get("tree_digest")
    listed = census.get("reached_files")
    if recorded == digest and isinstance(listed, list):
        return ReachView(frozenset(listed), frozenset(census.get("unreached") or ()),
                         "census", f"census of {census.get('run_on')} verified: "
                         f"its tree digest matches the tree")
    why = ("the census carries no tree digest" if not recorded
           else f"the tree has changed since the census of {census.get('run_on')}")
    if entries(root):
        live = set(reached_files(root))
        mods = package_modules(root)
        return ReachView(frozenset(live), frozenset(m for m in mods if m not in live),
                         "live", f"{why}; the closure was recomputed over the tree now")
    return ReachView(frozenset(listed or ()), frozenset(census.get("unreached") or ()),
                     "unverified", f"{why}, and nothing that runs exists under this root "
                     "to recompute from; a file the census did not list as reached "
                     "reads uncensused")


HAND_ROOTS = ("tools", "scripts")


def hand_run(joined: List[str], root: str = ".") -> List[str]:
    """Of ``joined`` (modules and ``module::name`` entries), those that a
    session's tool or a script reaches: a module in the import closure of every
    ``tools/`` and ``scripts/`` file, or a function whose name a file in that
    closure uses. They are run by hand, not by what runs nightly, so HC.reach
    lists them in a lower tier and does not raise them (F20 / CL-993; measured
    2026-12-01, 13 of the 16 modules new since the record were in this tier).

    LIMIT, stated: a module a tool imports, but that a standing loop was MEANT
    to call, reads hand-run and is not raised. The docstring's LIMITS already
    conceded it; it stays listed in the report's ``hand_run``."""
    from ..governance.import_closure import closure_relpaths

    base = Path(root)
    ents = sorted(f"{d}/{p.name}" for d in HAND_ROOTS if (base / d).is_dir()
                  for p in (base / d).glob("*.py"))
    if not ents or not joined:
        return []
    reached = set(closure_relpaths(ents, root))
    names: Set[str] = set()
    if any("::" in j for j in joined):
        for rel in reached:
            try:
                names |= _names(ast.parse((base / rel).read_text(encoding="utf-8")))
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
    return [j for j in joined
            if (j.split("::", 1)[1] in names if "::" in j else j in reached)]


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
    report_path = os.path.join(health_root, REPORT_BASENAME)
    state = _load(state_path)
    first = state is None
    if first:
        state = {"recorded_on": run_on, "unreached": got["unreached"],
                 "uncalled": got["uncalled"]}
    new_modules = sorted(set(got["unreached"]) - set(state["unreached"]))
    new_defs = sorted(set(got["uncalled"]) - set(state["uncalled"]))
    # TWO TIERS (F20 / CL-993, 2026-12-01, `record_diff.py`): what is RAISED is
    # what joined since the PREVIOUS run's report, named in full; what joined
    # since the frozen record is the BACKLOG, counted. Read before the report
    # is overwritten below.
    from .record_diff import baseline, describe, two_tiers
    previous, prev_on = baseline(report_path, ("unreached", "uncalled"), run_on)
    tiers = two_tiers(got["unreached"] + got["uncalled"], previous,
                      list(state["unreached"]) + list(state["uncalled"]),
                      prev_on, hand_run=lambda joined: hand_run(joined, root))
    # the record shrinks as things are wired; it never grows by itself
    kept = {"recorded_on": state["recorded_on"],
            "unreached": sorted(set(state["unreached"]) & set(got["unreached"])),
            "uncalled": sorted(set(state["uncalled"]) & set(got["uncalled"]))}
    if not read_only:
        os.makedirs(health_root, exist_ok=True)
        for path, obj in ((state_path, kept),
                          (report_path,
                           dict(got, run_on=run_on, new_modules=new_modules,
                                new_functions=new_defs,
                                joined_since_last_run=list(tiers.raised),
                                hand_run=list(tiers.hand), backlog=tiers.backlog,
                                previous_run_on=tiers.previous_run_on))):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(obj, fh, indent=1, sort_keys=True)
            os.replace(tmp, path)

    counts = (f"{len(got['unreached'])} of {got['modules']} modules are "
              f"reached by nothing that runs, and {len(got['uncalled'])} of "
              f"{got['defs']} public functions in reached modules are used by "
              "no reached file")

    def _named(e: str) -> str:
        if "::" in e:
            mod, name = e.split("::", 1)
            return f"{name} in {mod} (used by no reached file)"
        return f"{e} (module, in no closure)"

    tail = describe(tiers, "built and not reached", state["recorded_on"], REPORT_BASENAME, _named)
    if got["modules"] == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no module found to survey"
    elif first:
        outcome, detail = "SKIPPED", (
            f"recorded tonight, nothing to compare with yet: {counts}")
    elif not tiers.compared:
        outcome, detail = "SKIPPED", (
            f"no previous report to compare with, so nothing is raised tonight "
            f"and tonight's is recorded; {tail}; {counts}")
    elif tiers.raised:
        outcome, detail = "AMBER", (
            f"{len(tiers.raised)} built and not reached since the last run "
            f"({tiers.previous_run_on}): " + "; ".join(_named(e) for e in tiers.raised)
            + f" || {tail}")
    else:
        outcome, detail = "GREEN", (
            f"nothing has joined the unreached since {tiers.previous_run_on}; "
            f"{tail}; {counts}")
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
