r"""The runtime reach watcher — what the standing loops ACTUALLY executed.

Hussain, 2026-10-06, overturning `R-9` in the sitting on the provisional
rulings: *"build the watcher then. and do proper research and breaktesting
for this watcher and overall fix. i dont want to find problems like this
again. finding problems is why the checkers were set up and if we find a gap
or limitation we try our best to fix and upgrade it rather than leaving it"*.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `R-5` defines WIRED as *"reach by
call from a standing entry point"*, and the estate answers it STATICALLY —
`adaptive_apex/health/reach.py` reads the code and traces what calls what.
Static tracing cannot see a call made through a dict, a `getattr`, a lazy
import or a C-level callback, so it reports reached code as unreached. Today
255 of 528 modules read unreached and nothing can say which of those are
wrong. In its absence the estate has no way to distinguish "nothing calls
this" from "the tracer could not follow the call".

WHY `R-9` REFUSED THIS, AND WHY THE REFUSAL DID NOT SURVIVE RE-MEASUREMENT
===========================================================================
`R-9` read *"NOT built. Revisit when a fault is shown that static reach
provably misses"*, on a measured cost: *"~0% for reach recording, +536% for
capturing callers"*. **The figure is real and reproduces** — measured here on
Python 3.14.3, 2,000,000 calls, best of 5:

    baseline                                      0.103s
    PY_START + DISABLE (first-seen)               0.104s     +0.9%
    + run-scoped ROOT tag (what this module does) 0.101s     -1.4%
    every call + caller frame walk (R-9's design) 0.644s   +527.3%

**+527% against R-9's +536%, to within 2%. The refusal was sound arithmetic
about the wrong design.** Capturing the immediate CALLER needs a
`sys._getframe` walk on every call. But `R-5` asks which **standing entry
point** reached a function — a property of the ROOT of the stack, not of the
immediate caller. A root is one value per run, so it is set once at the
loop's entry and costs nothing per call. The expensive half answers a
question nobody asked.

THE DESIGN, AND THE ONE LIMITATION THAT HAD TO BE FIXED
========================================================
`PY_START` fires when a Python function begins; returning `mon.DISABLE` from
the callback retires that code object so it never fires again. That gives
first-seen recording at roughly zero cost.

**`DISABLE` is permanent per code object until `restart_events()`, and that
is a trap this module had to close.** Measured: a function reached by the
creation loop and then by the tester was credited ONLY to the creation loop —

    without restart:  [('shared', 'creation')]
    with restart:     [('shared', 'creation'), ('shared', 'tester')]

so `mark_run` calls `mon.restart_events()` at every run entry. That re-arms
every code object once per run — one callback per function per run, never per
call. Measured at **+2.2%** over 200 runs x 10,000 calls.

WHAT IT SEES THAT STATIC REACH CANNOT — each one attacked, not argued
======================================================================
Measured on a planted probe before this module was written:

    reached only through a C-level callback (`sorted(key=...)`)   SEEN
    reached only on an exception path                             SEEN
    reached only in another thread                                SEEN
    a generator body, consumed lazily                             SEEN
    a module merely IMPORTED, never called into                   1 of its
        functions recorded (its module-level code object), not its API —
        so an import does not forge reach for the functions inside it

**It is filtered to the repo.** The same probe captured 128 distinct
qualnames in a few lines of work, nearly all stdlib; unfiltered, the store
would be dominated by code this estate does not own.

TWO FAILURE MODES FOUND BY BUILDING IT, BOTH CARRIED HERE
==========================================================
* **A live read is a mutation.** The first probe read its own store while
  `PY_START` was armed, and the generator expression doing the reading fired
  the callback mid-iteration: `RuntimeError: Set changed size during
  iteration`. A runtime recorder instruments its own reader. `snapshot()`
  therefore stops the tool before it reads, always.
* **A timing without a capture count is meaningless.** The first measurement
  pass reported `+3.8%` for this design and `+1.7%` for the caller walk —
  both nonsense, because `DISABLE` from an earlier variant had retired the
  workload and the callbacks were idle. The store held zero pairs and the
  zero was printed. Every measurement in this docstring comes from a run that
  asserted a non-zero capture count BEFORE it reported a time.

WHAT THIS DELIBERATELY DOES NOT DO
===================================
* **It does not write from inside the callback.** I/O in a hot callback is
  the obvious way to turn 0% into something else; the store is flushed at a
  run boundary or at exit.
* **It does not grade anything.** It records `(function, root, run)` and
  nothing else. Whether a shortfall is a defect is `reach.py`'s question and
  `R-5`'s grades.
* **It cannot record a process that was killed before it flushed.** A
  `taskkill` or SIGKILL loses the current run's rows; `flush()` is called at
  each run boundary so at most one run is lost, and a lost run reads as
  absent rather than as unreached.
* **It is not a profiler.** No counts, no timings, no call graph — one bit
  per (function, root, run): it ran.

**THE LIMITATION THAT MATTERS MOST, FOUND BY MISUSING IT.** `start(root)`
TRUSTS THE CALLER'S CLAIM about which root it is. Proven by accident while
break-testing this module: the watcher was armed with `root="nightly"` around
a `pytest.main` run of three suites, and it faithfully recorded 66 repo
modules and 445 functions — tagged `nightly`, reached by TESTS. Against the
live static store that read as *"35 of the 255 modules static calls unreached
were executed"*, which looks like 35 proofs of a static-reach miss and is
nothing of the kind: under `R-5` those are **TESTED, not WIRED**, and the
grade split already covers them.

So the store says *"this ran under something that claimed to be root X"*, and
its integrity rests entirely on only the standing loops calling `start`.
`static_reach_misses` is therefore evidence about WIRED only when the rows it
reads came from a real loop run. Two consequences, both deliberate: the
declared `ROOTS` are refused-if-unknown so a new claimant cannot appear
quietly, and a test must never arm this with a loop's root — the suite pins
that in `tests/test_runtime_reach.py` by exercising the watcher against its
own exec'd probe functions rather than tagging itself a loop.
"""
from __future__ import annotations

import io
import json
import os
import sys
import threading
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from . import HEALTH_DATA_DIR
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

#: The one store. Append-only, one row per flush.
STORE_BASENAME = "runtime_reach.jsonl"

#: Only code under this prefix is recorded. Measured reason: an unfiltered
#: probe captured 128 qualnames in a few lines, nearly all stdlib.
REPO_MARKER = os.path.join("adaptive_apex", "")

#: The standing entry points `R-5` means by "a standing entry point". A root
#: outside this set is refused rather than silently recorded, so a typo cannot
#: create a phantom loop that reads as reaching nothing.
ROOTS: Tuple[str, ...] = (
    "creation",        # scripts/loop_background.py
    "tester",          # scripts/loop_tester.py
    "prospecting",     # scripts/loop_fabric.py -> scripts/run_prospecting.py
    "nightly",         # scripts/run_health_checker.py
    # F20 / CL-1339 (2026-12-11, session A10): every other standing loop by its daemon_manager.LOOPS key,
    # and the two other scheduled processes. Declared here, so a typo still cannot invent a loop; pinned
    # against LOOPS and the scheduled .cmd files by tests/test_cl1339_runtime_reach_roots.py.
    "cost_sensitivity", "venue_fees", "executor", "alerts", "regime", "cross_asset", "bar_loop",
    "fill_capture", "kappa_collector", "major_cost", "probe_weekly", "shared_watch",
    "phase_ledger",    # scripts/run_phase_ledger.py (F08 / CL-1555, 2026-12-23, A9)
    "replay_nightly",  # scripts/replay_nightly.py (F01 / CL-1294, 2026-12-24, A12)
    "watcher",         # scripts/run_health_watcher.py (every five minutes)
    "backup",          # scripts/run_backup.py (nightly)
)

#: Declared roots NOT armed by this build: the order path. Arming them is a change inside the loop that
#: places venue orders, which the fix drill's step 6 parks for the sitting; asked as a provisional
#: (research/R-CL1339-runtime-reach-coverage.md). Named so the nightly reports them as unarmed by decision,
#: not as silent.
UNARMED_BY_DECISION: Tuple[str, ...] = ("executor", "bar_loop")


class RuntimeReachMisuse(Exception):
    """The watcher was driven in an order or with a value it does not admit."""


class _State:
    """Module state, held in one object so `stop` can assert it is clean."""

    def __init__(self) -> None:
        self.tool_id: Optional[int] = None
        self.root: Optional[str] = None
        self.run_id: Optional[str] = None
        self.seen: Set[Tuple[str, str]] = set()
        self.lock = threading.Lock()
        self.runs: int = 0
        #: pairs already flushed by this process (CL-1339's delta flush)
        self.written: Set[Tuple[str, str]] = set()


_S = _State()


def _qualname_of(code) -> Optional[Tuple[str, str]]:
    """(module path relative to the repo, qualname), or None if not ours."""
    fn = code.co_filename or ""
    i = fn.replace("\\", "/").find("adaptive_apex/")
    if i < 0:
        return None
    rel = fn.replace("\\", "/")[i:]
    return rel, code.co_qualname


def start(root: str, run_id: str, *, tool_id: Optional[int] = None) -> None:
    """Arm the watcher for `root`'s run `run_id`.

    `root` must be one of `ROOTS`: a standing entry point is a declared thing,
    and an undeclared one would record reach attributed to a loop that does
    not exist.
    """
    if root not in ROOTS:
        raise RuntimeReachMisuse(
            f"root {root!r} is not a standing entry point; declared roots are "
            f"{list(ROOTS)}. Add it to ROOTS deliberately rather than passing "
            "a new string.")
    if _S.tool_id is not None:
        raise RuntimeReachMisuse(
            "the watcher is already armed; call stop() first. Two arms would "
            "share one store and the roots would be indistinguishable.")
    mon = sys.monitoring
    tid = mon.PROFILER_ID if tool_id is None else tool_id
    mon.use_tool_id(tid, "reach")

    def _on_start(code, _offset):
        hit = _qualname_of(code)
        if hit is not None:
            with _S.lock:
                _S.seen.add(hit)
        return mon.DISABLE

    mon.register_callback(tid, mon.events.PY_START, _on_start)
    mon.set_events(tid, mon.events.PY_START)
    _S.tool_id = tid
    _S.root = root
    _S.run_id = str(run_id)
    _S.runs = 0
    mark_run()


def mark_run() -> None:
    """Re-arm every code object for a new run within this process.

    **Why this exists, measured:** `mon.DISABLE` retires a code object
    permanently, so without this a function reached by two runs is credited
    only to the first. Costs +2.2% over 200 runs x 10,000 calls — one
    callback per function per run, never per call.
    """
    if _S.tool_id is None:
        raise RuntimeReachMisuse("mark_run() before start()")
    sys.monitoring.restart_events()
    _S.runs += 1


def snapshot() -> List[Tuple[str, str]]:
    """The pairs seen so far, read with the tool STOPPED.

    A live read is a mutation: the reader's own code objects fire `PY_START`
    while it iterates. The first probe crashed on exactly that
    (`RuntimeError: Set changed size during iteration`), so the events are
    cleared before the set is copied and restored afterwards.
    """
    if _S.tool_id is None:
        return []
    mon = sys.monitoring
    mon.set_events(_S.tool_id, 0)
    try:
        with _S.lock:
            out = sorted(_S.seen)
    finally:
        mon.set_events(_S.tool_id, mon.events.PY_START)
    return out


def flush(health_root: str = HEALTH_DATA_DIR, *, run_on: str = "") -> Optional[str]:
    """Append one row for this run. Returns the path, or None if unarmed.

    Written at a run boundary rather than from the callback: I/O in a hot
    callback is how a 0% recorder stops being one.
    """
    if _S.tool_id is None:
        return None
    pairs = snapshot()
    os.makedirs(health_root, exist_ok=True)
    path = os.path.join(health_root, STORE_BASENAME)
    row = {
        "root": _S.root,
        "run_id": _S.run_id,
        "run_on": run_on,
        "runs_in_process": _S.runs,
        "modules": sorted({m for m, _ in pairs}),
        "functions": [f"{m}::{q}" for m, q in pairs],
        "basis": "sys.monitoring PY_START + DISABLE, root tagged at the "
                 "standing entry point (R-9 overturned 2026-10-06)",
    }
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return path


def stop() -> None:
    """Disarm. Safe to call twice."""
    if _S.tool_id is None:
        return
    mon = sys.monitoring
    tid = _S.tool_id
    mon.set_events(tid, 0)
    mon.register_callback(tid, mon.events.PY_START, None)
    mon.free_tool_id(tid)
    _S.tool_id = None
    _S.root = None
    _S.run_id = None
    _S.runs = 0
    with _S.lock:
        _S.seen.clear()
        _S.written.clear()


# --------------------------------------------------------------- the reading

# ------------------------------------------- the loop-side wrappers (FAIL-OPEN)
#
# The three standing loops call these two and nothing else. They are the only
# functions in this module that SWALLOW exceptions, and they do it on purpose:
# a reach recorder that can stop a trading loop is a worse defect than no
# reach recorder. The freeze board sets the precedent — CLAUDE.md records it
# as "the one reader the three loops call at their gates, FAIL-OPEN".
#
# Nothing here is allowed to raise, which means nothing here may be TRUSTED to
# have worked: `armed()` reports the truth, and the nightly reads an absent
# row as absent rather than as "reached nothing".

def arm(root: str, run_id: str) -> bool:
    """Arm for a standing loop. Never raises. True if THIS call armed it.

    **The already-armed case is checked FIRST, and that is a defect fix, not
    defensiveness.** The first version went straight to `start`, caught the
    "already armed" refusal, and ran `stop()` in its handler — so a stray
    second `arm` silently DISARMED a live, working watcher and the loop would
    have recorded nothing for the rest of its life while every call still
    returned without error. `tests/test_runtime_reach.py::
    test_arm_never_raises_and_reports_the_truth` caught it on the first run.
    The handler now only cleans up state that THIS call created.
    """
    if armed():
        return False
    try:
        start(root, run_id)
        return True
    except BaseException:
        try:
            stop()
        except BaseException:
            pass
        return False


def cycle_done(run_on: str = "", health_root: str = HEALTH_DATA_DIR) -> bool:
    """Flush what this cycle executed, then re-arm for the next. Never raises.

    Flush BEFORE re-arming: `mark_run` re-enables every code object, and a
    flush after it would attribute the next cycle's first calls to this one.
    """
    try:
        root = _S.root
        pairs = snapshot()
        flush(health_root, run_on=run_on)
        # F20 / CL-1339: the root's summary, which the nightly's comparison reads (never the whole store)
        if root is not None and _S.tool_id is not None:
            sys.monitoring.set_events(_S.tool_id, 0)       # the writer is not the loop's reach
            try:
                merge_into_summary(health_root, root, (f"{m}::{q}" for m, q in pairs))
            finally:
                sys.monitoring.set_events(_S.tool_id, sys.monitoring.events.PY_START)
        mark_run()
        return True
    except BaseException:
        return False


def armed() -> bool:
    """Whether the watcher is live, for a caller that must not assume it."""
    return _S.tool_id is not None


def read_store(health_root: str = HEALTH_DATA_DIR) -> List[dict]:
    path = os.path.join(health_root, STORE_BASENAME)
    if not os.path.exists(path):
        return []
    out: List[dict] = []
    for line in _jsonl_rows.lines(io.open(path, encoding="utf-8", errors="replace")):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def reached_modules(rows: Sequence[dict],
                    roots: Optional[Iterable[str]] = None) -> Set[str]:
    """Every module any standing root actually executed."""
    want = set(roots) if roots is not None else set(ROOTS)
    out: Set[str] = set()
    for r in rows:
        if r.get("root") in want:
            out.update(r.get("modules") or ())
    return out


def static_reach_misses(static_unreached: Iterable[str],
                        rows: Sequence[dict]) -> List[str]:
    """Modules static reach calls unreached that a standing root RAN.

    **This is `R-9`'s own trigger, mechanised.** `R-9` said to revisit *"when
    a fault is shown that static reach provably misses"* and nothing watched
    for it — the condition was stated and unmonitored, so the estate would
    have learned of a miss the way it learned of the other 88, from a human.
    Every name this returns is such a proof.
    """
    live = reached_modules(rows)
    return sorted(set(static_unreached) & live)


# ------------------------------------------- the process-level arm (F20 / CL-1339)
#
# THE GAP (R3). Only three loops called `arm`, each at its own cycle boundary, and the comparison
# `static_reach_misses` had no caller. Twelve of fifteen standing loops and two of three scheduled
# processes recorded nothing, and the 127 MB store was read by nothing. Adding `arm` + `cycle_done` to
# each loop's own cycle would flush the WHOLE seen set every cycle: the shared watch cycles every
# second and the executor every five, so the store would grow by a full row per second.
#
# WHAT THIS DOES. `arm_process(root)` arms once for the life of the process and flushes only pairs
# this ROOT has never recorded before. A small per-root summary file holds what the root has ever been
# seen running, so steady state writes nothing. It flushes on a timer thread and at exit. It is called
# from an entry point's `__main__` block only, never from `main()`, so a test that drives `main()`
# never arms with a loop's root (the module docstring's integrity rule). It never raises.
#
# WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE. The row asked for the comparison to run and the loops
# to record. The summary also gives each root's last recording time, so the nightly can name a loop
# whose recorder went quiet, not only one that never armed.

SEEN_DIRNAME = "runtime_reach_seen"
FLUSH_EVERY_S = 3600.0   # a priori: one look an hour bounds a lost run to an hour, at no store cost


def seen_path(health_root: str, root: str) -> str:
    return os.path.join(health_root, SEEN_DIRNAME, f"{root}.json")


def read_seen(health_root: str = HEALTH_DATA_DIR) -> Dict[str, dict]:
    """root -> {"functions": [...], "modules": [...], "last_flush_at": str}, for every root with a summary."""
    out: Dict[str, dict] = {}
    d = os.path.join(health_root, SEEN_DIRNAME)
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        if not name.endswith(".json"):
            continue
        try:
            with io.open(os.path.join(d, name), encoding="utf-8") as fh:
                obj = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(obj, dict):
            out[name[:-5]] = obj
    return out


def flush_new(health_root: str = HEALTH_DATA_DIR, *, run_on: str = "",
              stamp: Optional[str] = None) -> int:
    """Record the pairs this root has NEVER recorded: one delta row in the store and the root's summary
    updated whole. Returns how many pairs were new (0 writes nothing to the store). Raises on misuse."""
    if _S.tool_id is None:
        return 0
    # The flush's own code (the summary reader, durable_replace) must not be credited to the root: a
    # recorder instruments its own writer (found by the plant: a second flush of nothing found 20 "new"
    # pairs, all the first flush's own calls). Events are off for the whole flush.
    mon = sys.monitoring
    mon.set_events(_S.tool_id, 0)
    try:
        return _flush_new_quiet(health_root, run_on, stamp)
    finally:
        if _S.tool_id is not None:
            mon.set_events(_S.tool_id, mon.events.PY_START)


def _flush_new_quiet(health_root: str, run_on: str, stamp: Optional[str]) -> int:
    root = _S.root
    with _S.lock:
        pairs = [p for p in sorted(_S.seen) if p not in _S.written]
    path = seen_path(health_root, root)
    try:
        with io.open(path, encoding="utf-8") as fh:
            summary = json.load(fh)
        if not isinstance(summary, dict):
            summary = {}
    except (OSError, ValueError):
        summary = {}
    known = set(summary.get("functions") or ())
    new = sorted(f"{m}::{q}" for m, q in pairs if f"{m}::{q}" not in known)
    _S.written.update(pairs)
    when = stamp or _now_stamp()
    if new:
        os.makedirs(health_root, exist_ok=True)
        row = {"root": root, "run_id": _S.run_id, "run_on": run_on, "delta": True,
               "modules": sorted({f.split("::", 1)[0] for f in new}), "functions": new,
               "basis": "sys.monitoring PY_START + DISABLE, process-level arm; pairs new to this root "
                        "only (F20 / CL-1339)"}
        with open_append(os.path.join(health_root, STORE_BASENAME), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    _write_summary(path, root, known | set(new), when, summary.get("first_flush_at"))
    return len(new)


def _write_summary(path: str, root: str, functions, when: str, first: Optional[str]) -> None:
    functions = sorted(functions)
    summary = {"root": root, "functions": functions,
               "modules": sorted({f.split("::", 1)[0] for f in functions}),
               "last_flush_at": when, "first_flush_at": first or when}
    from adaptive_apex.runtime.durable_replace import write_text
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_text(path, json.dumps(summary, indent=0, sort_keys=True) + "\n")


def merge_into_summary(health_root: str, root: str, functions: Iterable[str],
                       stamp: Optional[str] = None) -> None:
    """Fold a cycle's functions into the root's summary (the three cycle-armed loops' path)."""
    path = seen_path(health_root, root)
    try:
        with io.open(path, encoding="utf-8") as fh:
            summary = json.load(fh)
        if not isinstance(summary, dict):
            summary = {}
    except (OSError, ValueError):
        summary = {}
    _write_summary(path, root, set(summary.get("functions") or ()) | set(functions),
                   stamp or _now_stamp(), summary.get("first_flush_at"))


def _now_stamp() -> str:
    # A RECORDER's stamp, not a decision (S8 governs decision paths): when this root last recorded.
    import datetime as _dt
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def arm_process(root: str, *, health_root: str = HEALTH_DATA_DIR,
                every_s: float = FLUSH_EVERY_S) -> bool:
    """Arm for the life of this process, flushing new pairs every `every_s` and at exit. Never raises.
    Call it from an entry point's `if __name__ == "__main__":` block only."""
    try:
        # A test that launches an entry point as a SUBPROCESS runs its `__main__` block too; pytest's own
        # variable is inherited, and such a run must not claim a loop's root (the docstring's integrity rule).
        if "PYTEST_CURRENT_TEST" in os.environ:
            return False
        if root in UNARMED_BY_DECISION or not arm(root, f"{root}-pid{os.getpid()}"):
            return False
        import atexit

        def _safe_flush() -> None:
            try:
                flush_new(health_root)
            except BaseException:
                pass

        atexit.register(_safe_flush)
        stop_evt = threading.Event()

        def _tick() -> None:
            while not stop_evt.wait(every_s):
                _safe_flush()

        threading.Thread(target=_tick, name=f"runtime-reach-{root}", daemon=True).start()
        return True
    except BaseException:
        return False


def coverage(health_root: str = HEALTH_DATA_DIR) -> Dict[str, str]:
    """root -> its state for the nightly: the last recording time, 'unarmed by decision', or 'never'."""
    seen = read_seen(health_root)
    out: Dict[str, str] = {}
    for root in ROOTS:
        if root in seen:
            out[root] = str(seen[root].get("last_flush_at") or "recorded")
        elif root in UNARMED_BY_DECISION:
            out[root] = "unarmed by decision (order path)"
        else:
            out[root] = "never"
    return out


def runtime_reach_receipt(run_on: str, static_unreached: Iterable[str],
                          health_root: str = HEALTH_DATA_DIR, shadow: bool = False) -> "object":
    """The comparison, run every night (F20 / CL-1339): modules the static census calls UNREACHED that a
    standing root actually executed. Each is a proof of a static-reach miss (R-9's trigger), AMBER and
    named. Coverage is reported beside it: which roots have recorded, and which have not."""
    from .ledger import CheckReceipt
    seen = read_seen(health_root)
    live: Set[str] = set()
    for obj in seen.values():
        live.update(obj.get("modules") or ())
    misses = sorted(set(static_unreached) & live)
    cov = coverage(health_root)
    recorded = sorted(r for r, v in cov.items() if v not in ("never",) and not v.startswith("unarmed"))
    silent = sorted(r for r, v in cov.items() if v == "never")
    unarmed = sorted(r for r, v in cov.items() if v.startswith("unarmed"))
    tail = (f"{len(recorded)} of {len(ROOTS)} declared roots have recorded ({', '.join(recorded) or 'none'}); "
            f"never recorded: {', '.join(silent) or 'none'}; unarmed by decision: {', '.join(unarmed) or 'none'}")
    if not seen and not live:
        outcome, detail = "SKIPPED", f"UNMEASURED — no root has recorded what it ran yet; {tail}"
    elif misses:
        outcome, detail = "AMBER", (f"STATIC REACH MISSED {len(misses)} module(s) a standing root executed: "
                                    + ", ".join(misses) + f" || {tail}")
    else:
        outcome, detail = "GREEN", (f"every module the recorded roots executed is in the static census's "
                                    f"reach ({len(live)} modules executed) || {tail}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; it would "
                                      "read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=50,
                        component_label="Harness itself", question_id="HC.reach.runtime",
                        outcome=outcome, seed=None,
                        inputs_note=f"{SEEN_DIRNAME}/ summaries under {health_root}", detail=detail)
