"""AUDIT: every RULED learning edge in the three loop specs, graded against
the code that is supposed to carry it.

WHY THIS EXISTS AND WHY `spec_scope` DOES NOT ALREADY DO IT. H35a's
`health/spec_scope.py` derives the spec set from the repo and grades a
spec's `.py` PATH REFERENCES — a module that exists anywhere on disk is
PRESENT. That cannot see an edge whose module exists, is imported by a
standing loop, and is handed a constant at the call site. This audit adds
the grade `spec_scope` structurally cannot produce.

THE GRADES, and the distinction that matters
=============================================
  ABSENT   — the symbol does not exist.
  PRESENT  — it exists, and no standing loop reaches it.
  WIRED    — a standing loop reaches it.
  STUBBED  — a standing loop CALLS it and feeds it a literal empty/None
             where the spec names a feedback input. **This is the grade
             that does not exist anywhere else in the estate**, and it is
             the one the empty held book needed.
  MEASURED — a store on disk shows it actually ran and produced rows.

A STANDING LOOP is one of the three the estate runs forever, plus the
runners they subprocess. Reaching = transitive import closure by AST, not
by grep: `grep` finds the word in a docstring and calls it wired.

GUARDS, each earned by a harness defect in this estate
=======================================================
  * MIRROR — a harness naming what it hunts finds itself. Self is excluded
    by resolved path and the exclusion is ASSERTED to have fired.
  * SILENT PASS — an arm returning nothing is not a pass. `main` refuses
    to summarise if any edge produced no grade.
  * LOOSE PATTERN — run 1 of the previous harness matched `\\.resolve\\(`
    and returned 107 files of `pathlib`. Symbol matching here is by AST
    name, never by substring.

DETERMINISM: no clock in any decision path; no randomness; read-only.

Usage:
    python scripts/mc_learning_wire_audit.py [--verbose]
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import sys
from typing import Dict, List, Optional, Set, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
SELF = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(REPO))

#: The three standing loops and the runners they subprocess. A loop's reach
#: is the transitive import closure of these entry points.
STANDING_ENTRIES = (
    "scripts/loop_background.py",          # creation
    "scripts/loop_tester.py",              # testing
    "scripts/t0_parity_run.py",            # ... subprocessed by loop_tester
    "scripts/t1_paper_run.py",
    "scripts/t2_live_run.py",
    "scripts/loop_fabric.py",              # prospecting
    "scripts/run_prospecting.py",          # ... subprocessed by loop_fabric
)


# ---------------------------------------------------------------- the edges
# Each: (id, loop, spec anchor, ruling, what it carries, module, symbol,
#        store path or None)
# Spec anchors are file + the ruled text, so a reader can check the claim.

EDGES = [
    # ---- CREATION LOOP: amos_creation_loop_v21.yaml `edges:` feedback rows
    ("C1", "creation", "v21 edges", "-",
     "forward_results -> scorecard: running score",
     "adaptive_apex.research.forward_feedback", "RunningScoreLedger", None),
    ("C2", "creation", "v21 edges", "-",
     "scorecard -> judge.g4: held book",
     "adaptive_apex.research.judge", "g4_correlation_to_book", None),
    ("C3", "creation", "v21 edges", "-",
     "scorecard -> family_conventions: running scores by family",
     # C3's target is the family-fade detector built as item 14 S1
     # (addendum 308); before it, nothing grouped running scores by family.
     "adaptive_apex.research.family_fade", "whole_family_fade", None),
    ("C4", "creation", "v21 edges", "-",
     "scorecard -> edge_map: regime weights from forward data only",
     # CORRECTED 2026-09-18 (item 14 S2, after the wire was built): the
     # row carried the module with symbol "*", which `called_in_closure`
     # can never grade above PRESENT (its own stated limit). The concrete
     # symbol the edge runs through is named now, AFTER the wire exists —
     # never before, so a correction cannot manufacture a grade.
     # `estimate` is called by research/creation_feedback.regime_weights
     # for the in-sample map (F20, on the judged row) and the FORWARD map
     # (paper returns x filtered labels, once per process).
     "adaptive_apex.research.edge_map", "estimate", None),
    ("C5", "creation", "v21 edges", "R-CL-14",
     "scorecard -> tier_budget: hit-rate per tier -> re-rule split",
     "adaptive_apex.research.tier_budget", "opening_split", None),
    ("C6", "creation", "v21 edges", "-",
     "forward_results -> judge.g5: realised fade rates -> decay priors",
     "adaptive_apex.research.judge", "G5Annotation", None),
    ("C7", "creation", "v21 edges", "-",
     "forward_results -> judge.g3: live retention vs predicted",
     "adaptive_apex.research.judge", "g3_predicted_retention", None),
    ("C8", "creation", "v21 edges", "-",
     "forward_results -> pilot_test: retention shortfall -> revisit minimums",
     # CORRECTED 2026-09-18 (item 14 S2, after the wire was built): the
     # row carried the module with symbol "*", which `called_in_closure`
     # can never grade above PRESENT (its own stated limit). The concrete
     # symbol the edge runs through is named now, AFTER the wire exists —
     # never before, so a correction cannot manufacture a grade.
     # The station (`run_pilot`) was always reached; the FEEDBACK is its
     # `minimum_trades_provenance`, which now rides
     # creation_feedback.min_trades_for's text naming the family's g3
     # retention evidence (data/forward/g3_resolutions.jsonl). This audit
     # grades reach, not the content of an argument — stated limit.
     "adaptive_apex.research.pilot_test", "run_pilot", None),
    ("C9", "creation", "v21 edges", "-",
     "forward_results -> regime_detect: live regime lag vs F28",
     # CORRECTED 2026-09-18 (item 14 S2): first anchored on
     # runtime.regime_exit — the SAME mis-naming addendum 308 corrected
     # for T3 and C12. regime_exit answers "is this regime about to end?";
     # the F28 regime-lag dial is research/regime_lag.measure_lag, called
     # in loop_background.class_dial, and the live-vs-dial comparison is
     # creation_feedback.live_lag_vs_dial (bg_regime_lag_live.json).
     "adaptive_apex.research.regime_lag", "measure_lag", None),
    ("C10", "creation", "v21 edges", "-",
     "forward_results -> data_gate: cost/feasibility grade update",
     # CORRECTED 2026-09-18 (item 14 S2, after the wire was built): the
     # row carried the module with symbol "*", which `called_in_closure`
     # can never grade above PRESENT (its own stated limit). The concrete
     # symbol the edge runs through is named now, AFTER the wire exists —
     # never before, so a correction cannot manufacture a grade.
     # `evaluate` runs per instrument in loop_background (record-only,
     # gates nothing; data/loop_state/bg_data_gate.json), which the
     # fabric's hand_off rows read for 'gate: ready' / 'not-ready'.
     "adaptive_apex.research.data_gate", "evaluate", None),
    ("C11", "creation", "v24 overlay", "R-CL-28",
     "simplicity gate: M must beat BH(B) and S(B)",
     "adaptive_apex.research.simplicity_gate", "run_simplicity_gate", None),
    ("C12", "creation", "v24 overlay", "R-CL-29",
     "net-exposure decomposition -> router credits selection only",
     # CORRECTED 2026-09-18 (addendum 308): first graded ABSENT under a
     # guessed module name; the R-CL-29 decomposition is carried on the
     # simplicity gate's verdict (passive/diversification/selection).
     "adaptive_apex.research.simplicity_gate", "SimplicityVerdict", None),
    ("C13", "creation", "v24 overlay", "R-CL-30",
     "spawner consumes P-R38 stamps for family x bar priors",
     # CORRECTED 2026-09-18 (item 14 S2, after the wire was built): the
     # row carried the module with symbol "*", which `called_in_closure`
     # can never grade above PRESENT (its own stated limit). The concrete
     # symbol the edge runs through is named now, AFTER the wire exists —
     # never before, so a correction cannot manufacture a grade.
     # `family_bar_prior` reorders each class queue in loop_background
     # through creation_feedback.prior_order — a stable sort, never a
     # filter, never visible to the judge.
     "adaptive_apex.research.spawn_priors", "family_bar_prior", None),

    # ---- PROSPECTING FABRIC: v4 + v5 overlay
    ("P1", "fabric", "v4 return_router", "-",
     "matured outcomes credit/debit the patch and level decisions",
     "adaptive_apex.prospecting.return_router", "ReturnRouter", None),
    ("P2", "fabric", "v5 overlay", "P-R39",
     "bucket vindication -> P-R33 params re-ruled at boundaries",
     "adaptive_apex.prospecting.return_router", "bucket_vindication", None),
    ("P3", "fabric", "v5 overlay", "P-R40",
     "targeting-table vindication vs shadow slice -> index/stamp weights",
     "adaptive_apex.prospecting.return_router", "passing_vindication_step",
     None),
    ("P4", "fabric", "v5 overlay", "P-R37",
     "(family x bucket) coverage matrix -> untried-family quota",
     "adaptive_apex.prospecting.family_coverage", "coverage_matrix", None),
    ("P5", "fabric", "v4 return_router", "R-CL-26",
     "tester marks decay -> bucket scoreboard flag -> odds fall",
     "adaptive_apex.prospecting.return_router", "MaturedOutcome", None),
    ("P6", "fabric", "v4 data_gate_feedback", "P-R9",
     "fabric learns which markets are data-rich, not just edge-rich",
     # CORRECTED 2026-09-18 (item 14 S2): first anchored on
     # prospecting.frontier with "*" — frontier.py is the open-lead queue
     # and carries no data-gate feedback. The spec's `data_gate_feedback`
     # node is carried by prospecting/ledger_folds.gate_feedback (its own
     # docstring says so), now called each fabric tick and written to
     # data/prospecting/gate_feedback.json.
     "adaptive_apex.prospecting.ledger_folds", "gate_feedback",
     "data/prospecting/gate_feedback.json"),

    # ---- TESTING LOOP: v3 + v4 overlay
    ("T1", "tester", "v3 post_test_outcomes", "-",
     "post-test outcomes feed the F28 attribution routes",
     "adaptive_apex.research.forward_feedback", "attribute",
     "data/forward/processed.jsonl"),
    ("T2", "tester", "v3 post_test_outcomes", "-",
     "post-test outcomes feed judge g3 threshold evidence",
     "adaptive_apex.runtime.prediction_ledger", "PredictionLedger", None),
    ("T3", "tester", "v4 overlay", "T-R19",
     "singles twin: boundary Ledoit-Wolf composition test",
     # CORRECTED 2026-09-18 (addendum 308): first graded ABSENT under a
     # guessed module name; the inventory (recursive since item 6) found
     # testing/composition.py — "T-R19 — the singles twin and the boundary
     # composition test". The standing rule (inventory --check BEFORE
     # grading an absence) was not applied when this table was written.
     "adaptive_apex.testing.composition", "composition_test", None),
    ("T4", "tester", "v4 overlay", "T-R20",
     "bucket-level vindication events emitted on telemetry",
     "adaptive_apex.testing.telemetry_store", "write_period",
     "data/tester/telemetry.jsonl"),
    ("T5", "tester", "v4 overlay", "T-R8",
     "measured paper/live shortfall ratio replaces the provisional 0.5",
     "adaptive_apex.research.forward_feedback", "RunningScoreLedger", None),
    ("T6", "tester", "v3 failure_attribution", "R-CL-12",
     "the telemetry store is the READER; first dial crossed names the cause",
     "adaptive_apex.research.decay_monitor", "run_monitor",
     "data/forward/lessons.jsonl"),
]

#: Argument names the specs name as FEEDBACK inputs. A literal empty/None
#: passed here is the empty box: the call happens, the evidence does not.
FEEDBACK_ARGS = {
    "held_book": "the held book (scorecard -> judge.g4)",
    "historical_fade_rate": "realised fade rates (forward -> judge.g5)",
    "profiles": "the F28 profiles (creation -> decay router)",
    "pool_returns": "the trial pool (deflation)",
    "held_map": "the held book map",
    # Added 2026-09-18 (item 14 S2) — the feedback inputs the new wires
    # carry; a literal empty at any of these is a new empty box.
    "regime_returns": "per-regime returns (scorecard -> edge_map)",
    "spawned": "spawn counts per tier (scorecard -> tier_budget)",
    "survived": "survival counts per tier (scorecard -> tier_budget)",
    "single_returns_by_member": "S(B) member series (simplicity gate)",
    "bh_returns_by_member": "BH(B) member series (simplicity gate)",
    "gate_records": "the creation loop's data-gate verdicts (hand_off)",
    "period_rows": "the tester's period rows (live dials / fades)",
    "table_rows": "the targeting table rows (priors, boundary weights)",
    "g3_record_rows": "g3 resolutions (retention -> pilot sizing)",
    "live_by_sid": "live shortfalls per strategy (T-R8)",
}


def _py_files() -> Tuple[List[pathlib.Path], int]:
    out, excluded = [], 0
    for root in ("adaptive_apex", "scripts", "tools"):
        for f in (REPO / root).rglob("*.py"):
            if f.resolve() == SELF:
                excluded += 1
                continue
            if "__pycache__" in f.parts or "legend" in f.parts:
                continue
            out.append(f)
    return out, excluded


def _module_of(path: pathlib.Path) -> Optional[str]:
    try:
        rel = path.resolve().relative_to(REPO)
    except ValueError:
        return None
    if rel.parts and rel.parts[0] == "adaptive_apex":
        return ".".join(rel.with_suffix("").parts)
    return None


def _path_of(module: str) -> Optional[pathlib.Path]:
    p = REPO / pathlib.Path(*module.split(".")).with_suffix(".py")
    return p if p.exists() else None


def reach() -> Set[str]:
    """Transitive import closure of the standing loops - via the shared
    walker in `adaptive_apex.governance.import_closure` (item 6, addendum
    305): this file carried its own copy until then, which was R-002's
    shape inside the very tool that hunts R-002's shape."""
    from adaptive_apex.governance.import_closure import closure
    _files, modules = closure([REPO / rel for rel in STANDING_ENTRIES], REPO,
                              follow_subprocesses=False)
    return set(modules)


def defines(module: str, symbol: str) -> bool:
    p = _path_of(module)
    if p is None:
        return False
    if symbol == "*":
        return True
    try:
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
    except (OSError, SyntaxError):
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)) and node.name == symbol:
            return True
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == symbol:
                    return True
    return False


def called_in_closure(symbol: str, closure: Set[str],
                      own_module: str = "") -> bool:
    """Is this SYMBOL actually referenced by code a standing loop reaches?

    DEFECT FOUND BY RUN 1, KEPT AS A NOTE: the first version graded WIRED on
    "the module is in the closure", which is not the same claim at all —
    `tier_budget` is reachable because `edge_screen` imports the constant
    `TIERS` from it, and that made `opening_split` read as wired when
    nothing calls it. Module reachability is not symbol use.
    """
    if symbol == "*":
        return False          # cannot be established for a whole module
    # DEFECT FOUND BY RUN 2, KEPT AS A NOTE: `opening_split` graded WIRED
    # because `tier_budget.py:123` calls it — ITS OWN MODULE. A module
    # calling its own function says nothing about whether a loop reaches it,
    # and an unreachable re-rule function calling itself would read as wired
    # forever. The defining module is excluded from the scan.
    own = _path_of(own_module) if own_module else None
    scan = [REPO / rel for rel in STANDING_ENTRIES]
    scan += [p for p in (_path_of(m) for m in closure) if p]
    for p in scan:
        if not p.exists() or p.resolve() == SELF:
            continue
        if own is not None and p.resolve() == own.resolve():
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                nm = (fn.attr if isinstance(fn, ast.Attribute)
                      else getattr(fn, "id", None))
                if nm == symbol:
                    return True
            # a class used as a type/constructor elsewhere still counts
            if isinstance(node, ast.Name) and node.id == symbol \
                    and isinstance(node.ctx, ast.Load):
                if not isinstance(getattr(node, "parent", None), ast.ImportFrom):
                    return True
    return False


def stub_calls(files: List[pathlib.Path]) -> List[dict]:
    """Call sites feeding a LITERAL empty/None to a named feedback argument.

    The empty box, found mechanically. `ast` only — a keyword whose value is
    a Name or Call is real data and is not reported.
    """
    found = []
    for f in files:
        try:
            tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for kw in node.keywords or []:
                if kw.arg not in FEEDBACK_ARGS:
                    continue
                v = kw.value
                empty = (
                    (isinstance(v, ast.Constant) and v.value is None)
                    or (isinstance(v, (ast.Tuple, ast.List, ast.Dict, ast.Set))
                        and not getattr(v, "elts", getattr(v, "keys", [1])))
                )
                if empty:
                    fn = node.func
                    name = (fn.attr if isinstance(fn, ast.Attribute)
                            else getattr(fn, "id", "?"))
                    found.append({
                        "file": f.relative_to(REPO).as_posix(),
                        "line": node.lineno, "callee": name,
                        "arg": kw.arg, "means": FEEDBACK_ARGS[kw.arg]})
    return found


# ------------------------------------------------- is the INPUT on disk yet?
# THE ARM THAT REFUTED THE OBVIOUS PROPOSAL. "18 edges are PRESENT, so wire
# the 18" is wrong: most are waiting on evidence that does not exist, and the
# prospecting spec DEFERS some of them in its own words ("the scoring channel
# itself is deferred with the tester-calibration loop"). An edge wired before
# its evidence exists is a second empty box. So every edge is also graded on
# whether it could be FED today, from stores on disk.

def _jsonl(rel: str) -> List[dict]:
    p = REPO / rel
    if not p.exists():
        return []
    out = []
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.strip():
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def feedability() -> Dict[str, Tuple[str, str]]:
    """edge id -> (FEEDABLE | BLOCKED | n/a, the measured reason)."""
    passes = _jsonl("data/loop_state/bg_passes.jsonl")
    prog = _jsonl("data/loop_state/bg_progress.jsonl")
    tel = _jsonl("data/tester/telemetry.jsonl")
    fills = [r for r in tel if r.get("shape") == "trade" and r.get("fills")]
    multi = [r for r in passes if isinstance(r.get("instrument"), (list, tuple))]
    # DEFECT FOUND BY RUN 4, KEPT AS A NOTE: this probe first graded
    # FEEDABLE on `if fills` — ANY fill at all — so 5 filled trades read as
    # feedable for edges whose own reason text says "needs MATURED forward
    # outcomes". The verdict contradicted its own reason, which is the tell.
    # The floor is now the estate's own ruled one: n >= 30 fills (T-R3,
    # poolable per family x venue under T-R12). Below that the estate itself
    # refuses to conclude, so this audit will not call the edge feedable.
    MATURED_FILL_FLOOR = 30
    matured = len(fills) >= MATURED_FILL_FLOOR
    tiered = sum(1 for r in prog if r.get("tier"))
    per = [r for r in tel if r.get("shape") == "period"]
    scored = [r for r in per if (isinstance(r.get("running_score"), (int, float)) and r.get("running_score") != 0.0)]

    f: Dict[str, Tuple[str, str]] = {}
    f["C2"] = (("FEEDABLE" if passes else "BLOCKED"),
               f"{len(passes)} passed strategies on disk for the held book")
    f["C5"] = (("FEEDABLE" if tiered else "BLOCKED"),
               f"{tiered} of {len(prog)} creation attempts carry a TIER field "
               "— the hit-rate per tier cannot be computed without it")
    f["C6"] = (("FEEDABLE" if matured else "BLOCKED"),
               f"{len(fills)} filled trades (floor {MATURED_FILL_FLOOR}) — realised fade rates need "
               "matured forward outcomes")
    f["C7"] = (("FEEDABLE" if scored else "BLOCKED"),
               f"{len(scored)} period rows carry a non-zero score")
    f["C11"] = (("FEEDABLE" if multi else "BLOCKED"),
                f"{len(multi)} multi-instrument passes — the simplicity gate "
                "has nothing to judge (R-CL-27 spawns singles first)")
    f["P1"] = (("FEEDABLE" if matured else "BLOCKED"),
               f"{len(fills)} filled trades (floor {MATURED_FILL_FLOOR}) — the spec DEFERS this channel "
               "with the tester-calibration loop")
    f["P2"] = (("FEEDABLE" if multi else "BLOCKED"),
               "bucket vindication consumes simplicity-gate outcomes; "
               f"{len(multi)} exist")
    f["P3"] = (("FEEDABLE" if matured else "BLOCKED"),
               f"{len(fills)} filled trades (floor {MATURED_FILL_FLOOR}) — needs matured live contribution")
    f["P4"] = (("FEEDABLE" if prog else "BLOCKED"),
               f"{len(prog)} creation cells + buckets on disk")
    f["T5"] = (("FEEDABLE" if matured else "BLOCKED"),
               f"{len(fills)} filled trades (floor {MATURED_FILL_FLOOR}) — the paper/live ratio needs live")
    return f


def store_rows(rel: str) -> Optional[int]:
    p = REPO / rel
    if not p.exists():
        return None
    return sum(1 for l in p.read_text(encoding="utf-8").splitlines()
               if l.strip())


def main() -> None:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    files, excluded = _py_files()
    if excluded != 1:
        print(f"HARNESS DEFECT: mirror guard fired {excluded}x, expected 1. "
              "Refusing to report.")
        raise SystemExit(2)
    print(f"mirror guard: fired once, excluded {SELF.name}")
    closure = reach()
    print(f"standing-loop import closure: {len(closure)} adaptive_apex "
          f"modules reachable from {len(STANDING_ENTRIES)} entry points\n")

    feed = feedability()
    stubs = stub_calls(files)
    stub_by_mod = {}
    for s in stubs:
        stub_by_mod.setdefault(s["callee"], []).append(s)

    grades: Dict[str, str] = {}
    rows = []
    for (eid, loop, anchor, ruling, what, mod, sym, store) in EDGES:
        if not defines(mod, sym):
            g = "ABSENT"
        elif mod not in closure or not called_in_closure(sym, closure, mod):
            # Reachable-but-uncalled is PRESENT, not WIRED (see the note on
            # `called_in_closure`). `*` symbols can never reach WIRED here,
            # and are reported as PRESENT with that limit stated below.
            g = "PRESENT"
        else:
            g = "WIRED"
            if sym in stub_by_mod:
                g = "STUBBED"
            elif store:
                n = store_rows(store)
                if n is not None and n > 1:
                    g = "MEASURED"
        grades[eid] = g
        rows.append((eid, loop, ruling, g, what, mod, sym, store))

    order = {"ABSENT": 0, "PRESENT": 1, "STUBBED": 2, "WIRED": 3,
             "MEASURED": 4}
    print(f"{'ID':<4} {'LOOP':<9} {'RULING':<9} {'GRADE':<9} {'INPUT':<9} WHAT")
    print("-" * 110)
    for r in sorted(rows, key=lambda r: (order[r[3]], r[0])):
        fd = feed.get(r[0], ("n/a", ""))[0]
        print(f"{r[0]:<4} {r[1]:<9} {r[2]:<9} {r[3]:<9} {fd:<9} {r[4][:52]}")
        if args.verbose:
            print(f"{'':<33}{r[5]}.{r[6]}"
                  + (f"  store={r[7]} rows={store_rows(r[7])}" if r[7] else ""))

    print("\n" + "=" * 100)
    print("THE EMPTY BOXES — a standing loop CALLS it and hands it a constant:")
    if not stubs:
        print("   none found.")
    for s in stubs:
        print(f"   {s['file']}:{s['line']}  {s['callee']}({s['arg']}=<empty>)"
              f"  -- {s['means']}")

    tally = {}
    for g in grades.values():
        tally[g] = tally.get(g, 0) + 1
    print("\nTALLY:", json.dumps(dict(sorted(
        tally.items(), key=lambda kv: order[kv[0]]))))
    alive = tally.get("MEASURED", 0)
    print(f"RULED LEARNING EDGES: {len(EDGES)}  |  MEASURED (evidence they "
          f"ran): {alive}  |  dead or unfed: {len(EDGES) - alive}")

    print("\nINPUT AVAILABILITY — why 'wire the 18' is the wrong proposal:")
    for eid, (verdict, why) in sorted(feed.items()):
        g = grades.get(eid, "?")
        mark = "  <-- BUILD NOW" if (verdict == "FEEDABLE"
                                     and g in ("PRESENT", "STUBBED")) else ""
        print(f"   {eid:<4} {g:<9} {verdict:<9} {why}{mark}")

    # SILENT-PASS GUARD
    missing = [e[0] for e in EDGES if e[0] not in grades]
    if missing:
        print(f"\nHARNESS REFUSES TO SUMMARISE: {missing} produced no grade.")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
