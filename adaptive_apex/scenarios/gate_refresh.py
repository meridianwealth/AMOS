r"""The M14 gate, re-run on a schedule (F53 / CL-747).

THE GAP, NAMED (R3)
===================
`scripts/m14_gate_score.py` is the only producer of S1-4's evidence and
nothing scheduled ever called it. Its newest run was
`artifacts/gate/m14_gate_run_2026-08-08.json`; the milestone scorer marks a
reading past its 90-day shelf life STALE (R-F53-2), so from 2026-11-07 S1-4
read UNMEASURED (STALE) and would have stayed so until a person ran the gate
by hand. MEASURED 2026-11-17 on this tree: a fresh run reads 147 scenarios,
three below the per-scenario floor (E1-3, E2-3, E2-4) and effective N 66.8,
where the stale record says two and 35.0 — the stale reading was not just
old, it was wrong about what the gate says today.

WHAT THIS DOES
==============
`refresh` re-runs the gate, as a subprocess of the gate's own script, when the
newest run in EITHER place (`artifacts/gate`, a hand run; `data/gate`, a
scheduled one) is `REFRESH_DAYS` or more older than `run_on`, and writes into
`data/gate` (a live store, out of git). It never overwrites a run of the same
date. Every attempt — ran, not due, or failed — is one row of
`data/gate/refresh_log.jsonl`, so a refresh that stopped working is on the
record and not a silence.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE
============================================
The row asks only that S1-4 stop ageing out. This also (a) records every
attempt and its exit, so a broken gate run is visible the night it breaks;
(b) runs out of process with a timeout, so a hung or crashing scenario cannot
take the nightly with it; (c) keeps scheduled runs out of the committed
evidence folder, where a weekly untracked file would be noise for every
session's `git status`.

`REFRESH_DAYS` = 7, CHOSEN A PRIORI: a run takes about 15 s (measured
2026-11-17), so a weekly run costs nothing, and seven days leaves a twelve-run
margin inside the 90-day shelf life before a run of missed nights can let S1-4
go STALE again. It reaches no decision: the gate's verdict is read, never
acted on, by the milestone scorer.

DETERMINISM: no clock — `run_on` is threaded; the gate is seeded (46).
"""

from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Callable, Optional

from adaptive_apex.scenarios.gate_artifact import (GATE_ARTIFACT_DIR,
                                                    GATE_REFRESH_DIR)

REFRESH_DAYS = 7
TIMEOUT_S = 1800
LOG_REL = str(GATE_REFRESH_DIR / "refresh_log.jsonl")
_DATE = re.compile(r"m14_gate_run_(\d{4}-\d{2}-\d{2})\.json$")
SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "m14_gate_score.py"


def newest_run(root: str, run_on: str) -> Optional[str]:
    """The newest gate-run date on or before `run_on`, in either folder."""
    dates = []
    for d in (GATE_ARTIFACT_DIR, GATE_REFRESH_DIR):
        for p in glob.glob(os.path.join(root, str(d), "m14_gate_run_*.json")):
            m = _DATE.search(p.replace("\\", "/"))
            if m and m.group(1) <= run_on[:10]:
                dates.append(m.group(1))
    return max(dates, default=None)


def due(root: str, run_on: str) -> Optional[str]:
    """Why a run is due, or None."""
    last = newest_run(root, run_on)
    if last is None:
        return "no gate run on record"
    age = (date.fromisoformat(run_on[:10]) - date.fromisoformat(last)).days
    if age >= REFRESH_DAYS:
        return f"newest run {last} is {age} days old (refresh every {REFRESH_DAYS})"
    return None


def _run_script(root: str, run_on: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--run-date", run_on[:10],
         "--artifact-root", os.path.abspath(root),
         "--out-dir", str(GATE_REFRESH_DIR)],
        cwd=os.path.abspath(root), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=TIMEOUT_S)


def _log(root: str, row: dict) -> None:
    from adaptive_apex.governance.locked_append import append_line
    path = os.path.join(root, LOG_REL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    append_line(path, json.dumps(row, ensure_ascii=False, sort_keys=True))


def refresh(root: str, run_on: str, *,
            runner: Optional[Callable[[str, str], object]] = None) -> dict:
    """Re-run the gate if due; record the attempt either way. Never raises."""
    runner = runner or _run_script
    why = due(root, run_on)
    row = {"run_on": run_on[:10], "due": why, "ran": False, "rc": None,
           "path": None, "tail": None}
    if why is not None:
        target = os.path.join(root, str(GATE_REFRESH_DIR),
                              f"m14_gate_run_{run_on[:10]}.json")
        try:
            got = runner(root, run_on)
            rc = int(getattr(got, "returncode", 1))
            row.update(ran=True, rc=rc,
                       path=(os.path.relpath(target, root).replace("\\", "/")
                             if rc == 0 and os.path.exists(target) else None),
                       tail=(str(getattr(got, "stdout", "") or "")
                             + str(getattr(got, "stderr", "") or ""))[-400:] if rc else None)
        except Exception as exc:  # a failed refresh is a row, never a crash
            row.update(ran=True, rc=-1, tail=f"{type(exc).__name__}: {exc}"[-400:])
    try:
        _log(root, row)
    except Exception as exc:
        row["log_error"] = f"{type(exc).__name__}: {exc}"
    return row
