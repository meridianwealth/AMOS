"""F20 / CL-1214, CL-1273 - the fault-class benchmark's CADENCE, its AGE, and how old a planted proof may be.

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL1214-1-benchmark-cadence-four-steps.md). The benchmark
(`scripts/run_health_benchmark.py`, register I31 HC-BENCHMARK) is the estate's ratified substitute for an
independent reader (R-F21-1), and until this module nothing ran it: its last run over every class was
2026-10-03, by hand. Nothing read its age either, and `question_proof` graded a question PLANTED on a flip of
ANY age, so 17 of 19 PLANTED questions rested on plants 78-80 days old while the K03 detector had been MISSED in
between (2026-11-30). Three things were missing, and this module is all three:

  1. A PRODUCER. `launch` starts the full benchmark detached, through `benchmark_launch.py` (stdlib only, run
     by path, which opens its OWN log as CL-1175 found it must), once per weekly-heavy boundary
     (`scheduler.is_weekly_boundary`, the tier the nightly already keeps: Sundays). A boundary whose log exists
     is never relaunched, so a re-run of the nightly the same day starts nothing.
  2. A READER OF AGE. `age_receipt` (`HC.benchmark.age`, CORRECT lens, component 50) names each plantable
     class's newest planted run on the live stores (`benchmark.on_live_stores`), and the newest launch log's
     last line, and reads AMBER while any class's evidence is older than `EVIDENCE_BOUND_DAYS`, or a class was
     never planted on the live stores. Born SHADOW.
  3. A BOUND ON WHAT COUNTS AS PROOF. `current_rows` keeps, per class, only that class's NEWEST planted run on
     the live stores, and only while it is within `EVIDENCE_BOUND_DAYS` of tonight. `question_proof` counts a
     flip only from those rows (supersession: a later run of the class that did not flip a question withdraws
     the earlier flip), and the aimed-family cover takes the same bound.

WHAT IT DOES THAT THE CHECKS DO NOT REQUIRE. CL-1214 asks that something read the record's age; this also
RUNS the record, so the age reading has a producer to report on, and names the producer's own last line, so a
run that dies at import (CL-1175's three weeks) reads as dead, not as merely old. CL-1273 asks for an age
bound; this also withdraws a flip when the same class's later run did not repeat it, which no age bound does.

THE NUMBERS. `CADENCE_DAYS` is the weekly-heavy tier's own period (scheduler, ruled 2026-09-07), not new.
`EVIDENCE_BOUND_DAYS` (1 x the cadence from the run's landing, 8 days from `run_on`) and `JOBS` (8: a full
74-copy run at 6,591-8,231 s a copy finishes inside a day, measured) are PROVISIONAL R-CL1214-1. The bound is
the four steps' gate's minimiser (`scripts/mc_cl1214_benchmark_cadence.py`, records `artifacts/mc_cl1214/`):
the step-3 recommendation of 2 x the cadence was NOT adopted by the pre-registered rule; see the note's
section 5, which also gives Hussain the 14-day alternative and its price.

DETERMINISM (S8): every reader takes `run_on`; nothing here reads the clock or draws a random number.
"""
from __future__ import annotations

import datetime as _dt
import os
import subprocess
import sys
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.benchmark.age"
COMPONENT = (50, "Harness itself")
#: the weekly-heavy tier's period (`scheduler.is_weekly_boundary`: Sundays), ruled 2026-09-07; not a new number
CADENCE_DAYS = 7
#: a full run lands about a day after its launch (1.1: 6,591-8,231 s a copy, 74 copies at 8 jobs); the gate's
#: RUN_DAYS, and the history dates a run by its LAUNCH day (`run_on`), so a bound read from `run_on` adds it
RUN_LANDING_DAYS = 1
#: PROVISIONAL R-CL1214-1: a planted flip is current proof for ONE cadence from its run's landing (the gate's
#: minimiser in all six cells, note section 5; R-a's 2x was not adopted by its rule), i.e. 8 days from `run_on`
EVIDENCE_BOUND_DAYS = CADENCE_DAYS + RUN_LANDING_DAYS
#: PROVISIONAL R-CL1214-1: parallel copies, derived from data (a live-store copy 6,591-8,231 s; 74 copies)
JOBS = 8
LOG_DIR = os.path.join("data", "health", "benchmark_runs")
HISTORY = os.path.join("artifacts", "health_benchmark", "history.jsonl")
#: grades that mean the class WAS planted and judged (NOT PLANTED means no target, no evidence either way)
_JUDGED = frozenset({"CAUGHT", "NOTICED", "SHADOW", "MISSED", "INDISCRIMINATE"})


def _days(a: str, b: str) -> int:
    return (_dt.date.fromisoformat(str(b)[:10]) - _dt.date.fromisoformat(str(a)[:10])).days


def newest_by_class(history_rows: Iterable[Mapping]) -> Dict[str, str]:
    """Each class's newest `run_on` among history rows taken on the live stores that PLANTED and judged it."""
    from .benchmark import on_live_stores
    out: Dict[str, str] = {}
    for h in history_rows:
        if not on_live_stores(dict(h)):
            continue
        on = str(h.get("run_on") or "")
        for r in h.get("rows") or []:
            k = r.get("klass")
            if k and r.get("grade") in _JUDGED and on >= out.get(k, ""):
                out[k] = on
    return out


def current_rows(history_rows: Sequence[Mapping], run_on: str,
                 bound_days: Optional[int] = EVIDENCE_BOUND_DAYS) -> List[dict]:
    """The history as current proof tonight: per class, only the plant rows of that class's NEWEST judged run
    on the live stores, and none if that run is older than ``bound_days`` (None: no age bound, supersession
    only). Returned in the history's own shape (one synthetic history row per source row), so
    `question_proof.planted_flips` reads it unchanged."""
    newest = newest_by_class(history_rows)
    keep = {k: on for k, on in newest.items()
            if bound_days is None or 0 <= _days(on, run_on) <= bound_days}
    from .benchmark import on_live_stores
    out: List[dict] = []
    for h in history_rows:
        if not on_live_stores(dict(h)):
            continue
        on = str(h.get("run_on") or "")
        rows = [r for r in (h.get("rows") or []) if keep.get(r.get("klass")) == on]
        if rows:
            out.append({"run_on": on, "head": h.get("head"), "rows": rows})
    return out


def aimed_current(aimed: Mapping[str, Mapping], run_on: str,
                  bound_days: Optional[int] = EVIDENCE_BOUND_DAYS) -> Dict[str, dict]:
    """CL-1214's dated note: the aimed-family cover takes the same bound. A family's newest aimed row counts
    only while it is within ``bound_days`` of tonight."""
    if bound_days is None:
        return {f: dict(a) for f, a in aimed.items()}
    out = {}
    for f, a in aimed.items():
        try:
            if 0 <= _days(str(a.get("run_on")), run_on) <= bound_days:
                out[f] = dict(a)
        except ValueError:
            continue
    return out


def newest_log(repo_root: str = ".") -> Tuple[Optional[str], str]:
    """The newest launch log (by name: run_<date>.log, then its .1, .2 re-runs) and its last non-empty line."""
    d = os.path.join(repo_root, LOG_DIR)
    if not os.path.isdir(d):
        return None, ""
    names = sorted((n for n in os.listdir(d) if n.startswith("run_") and ".log" in n),
                   key=lambda n: (n.split(".log")[0], int((n.split(".log")[1] or ".0")[1:] or 0)))
    if not names:
        return None, ""
    path = os.path.join(d, names[-1])
    last = ""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.strip():
                    last = line.strip()
    except OSError as exc:
        last = f"unreadable: {exc}"
    return names[-1], last


def age_receipt(run_on: str, history_rows: Sequence[Mapping], classes: Iterable[str],
                log: Tuple[Optional[str], str] = (None, ""), shadow: bool = False,
                bound_days: int = EVIDENCE_BOUND_DAYS, note: str = "") -> CheckReceipt:
    """`HC.benchmark.age`: AMBER while any plantable class's newest live-store planted run is older than the
    bound or absent; GREEN when every class is within it. The launch log's last line is named either way."""
    newest = newest_by_class(history_rows)
    classes = sorted(set(classes))
    stale = []
    for k in classes:
        on = newest.get(k)
        if on is None:
            stale.append(f"{k} never on the live stores")
        else:
            age = _days(on, run_on)
            if age > bound_days:
                stale.append(f"{k} {age} d ({on})")
    name, last = log
    launch = (f"newest launch log {name}: {last[:160] or '(empty)'}" if name
              else f"no launch log yet under {LOG_DIR}")
    if stale:
        outcome = "AMBER"
        head = (f"{len(stale)} of {len(classes)} fault classes have no planted run on the live stores within "
                f"{bound_days} days (PROVISIONAL R-CL1214-1): " + "; ".join(stale[:20]))
    else:
        outcome = "GREEN"
        head = f"every one of {len(classes)} fault classes was planted on the live stores within {bound_days} days"
    detail = f"{head} || {launch}"
    if shadow and outcome == "AMBER":
        outcome, detail = ("SKIPPED", "SHADOW - not adopted by the detector gate, so not raised; it would read "
                           "AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome, seed=None,
                        inputs_note=note or f"{HISTORY} (rows on the live stores); {LOG_DIR}", detail=detail)


def launch(run_on: str, repo_root: str = ".", python: Optional[str] = None, jobs: int = JOBS,
           popen=subprocess.Popen) -> Optional[str]:
    """Start the full benchmark detached, logging to data/health/benchmark_runs/run_<run_on>.log through the
    stdlib runner. None on launch; else why not. A day whose log exists is not relaunched."""
    d = os.path.join(repo_root, LOG_DIR)
    log_path = os.path.join(d, f"run_{run_on}.log")
    if os.path.exists(log_path):
        return f"already launched for {run_on} ({os.path.relpath(log_path, repo_root)})"
    os.makedirs(d, exist_ok=True)
    py = python or sys.executable
    runner = os.path.join(os.path.dirname(os.path.abspath(__file__)), "benchmark_launch.py")
    script = os.path.join(repo_root, "scripts", "run_health_benchmark.py")
    argv = [py, runner, log_path, py, script, str(int(jobs)), repo_root]
    try:
        flags = (getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                 | getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0))
        popen(argv, cwd=repo_root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
              stderr=subprocess.DEVNULL, creationflags=flags)
    except OSError as exc:
        return f"the benchmark could not be launched: {exc}"
    return None


def nightly_receipts(run_on: str, repo_root: str = ".", weekly: bool = False, shadow: bool = False,
                     do_launch: bool = True) -> List[CheckReceipt]:
    """The nightly's one call: launch on a weekly boundary, then read the age."""
    from .benchmark import PLANTERS
    from .question_proof import _jsonl
    launched = None
    if weekly and do_launch:
        launched = launch(run_on, repo_root)
    hist = _jsonl(os.path.join(repo_root, HISTORY))
    r = age_receipt(run_on, hist, PLANTERS, newest_log(repo_root), shadow=shadow)
    if weekly and do_launch:
        import dataclasses
        r = dataclasses.replace(r, inputs_note=r.inputs_note + "; launch tonight: " + (launched or "started"))
    return [r]
