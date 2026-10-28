"""F120 / CL-434 (C) — the nightly's own scheduled task: its limit, its last
completed run and that run's RESULT, so a run the scheduler cut is a finding
and never a silence.

THE GAP, NAMED BEFORE THE BUILD (R3). The 02:30 health nightly is the Windows
task "AMOS Health Checker Nightly". It ran about 1h43m against a one-hour
ExecutionTimeLimit, and the scheduler recorded every night as terminated
(last result 0x41306), while the Python child finished because killing
cmd.exe did not take it down. Nothing read the task's result, so a night the
scheduler DOES cut short would end mid-step with no receipt saying so (CL-434;
RULED (A) + (C), ledger addendum 954; (A), the three-hour limit, is Hussain's
own act and reads PT3H on 2026-10-28).

WHY THE NIGHTLY CANNOT READ IT ALONE. Its report is written while the task is
running, and by then the task's last run time and last result describe
TONIGHT's start, not last night's end: last night's final result is
overwritten when tonight starts, and the scheduler's history log is disabled
on this machine. So the result is RECORDED between runs, by the health
watcher (a scheduled task every five minutes): `record` appends one row per
completed run, only while the task is not running, keyed on (last run,
result). The nightly reads the newest recorded row, plus the task's state and
limit now, into one receipt and one report line.

WHAT IT READS. `Get-ScheduledTask` and `Get-ScheduledTaskInfo` through
PowerShell, read-only (about 1.6 s measured). It changes no task setting:
the limit is an operator act.

THE RECEIPT, `HC.nightly.task_result`: GREEN when the last completed run's
result is 0x0; AMBER when it is anything else (0x41306 is named as the cut at
the limit, with the limit), or when a night between the last recorded run and
tonight's start was never recorded (the watcher was not running, so a cut
could have passed unseen); SKIPPED when nothing is recorded yet or the task
does not exist; ERROR when the scheduler cannot be asked. Born in SHADOW
(H68): it measures and may not alarm until the detector gate adopts it.

WHAT IT DOES NOT DO. It does not see a run the scheduler never started (the
next-run time is printed, not graded), and it cannot say how long a completed
run took: the scheduler records the start only.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import subprocess
from typing import Callable, Dict, List, Optional, Tuple

from .ledger import CheckReceipt

TASK = "AMOS Health Checker Nightly"
QUESTION = "HC.nightly.task_result"
COMPONENT = (50, "Harness itself")
#: under a SUBFOLDER of data/health, so the store-liveness census (top level
#: only) learns no cadence from a once-a-night record
STORE_REL = os.path.join("data", "health", "nightly_task", "task_results.jsonl")

OK = 0x0
RUNNING = 0x41301
NEVER_RUN = 0x41303
TERMINATED = 0x41306
#: SCHED_S_* codes and the one refusal measured on this machine (a running
#: task's newest start attempt, 2026-10-28)
NAMES: Dict[int, str] = {
    OK: "completed (0x0)",
    RUNNING: "STILL RUNNING (0x41301)",
    NEVER_RUN: "NEVER RUN (0x41303)",
    TERMINATED: "TERMINATED AT THE LIMIT (0x41306)",
    0x800710E0: "REFUSED, an instance was already running (0x800710E0)",
}

_PS = ("$t = Get-ScheduledTask -TaskName '{task}' -ErrorAction Stop; "
       "$i = $t | Get-ScheduledTaskInfo; "
       "[pscustomobject]@{{state = [string]$t.State; "
       "limit = [string]$t.Settings.ExecutionTimeLimit; "
       "last_run = $i.LastRunTime.ToString('yyyy-MM-ddTHH:mm:ss'); "
       "last_result = [int64]$i.LastTaskResult; "
       "next_run = $(if ($i.NextRunTime) {{ $i.NextRunTime.ToString('yyyy-MM-ddTHH:mm:ss') }} else {{ '' }})}} "
       "| ConvertTo-Json -Compress")


class TaskUnreadable(RuntimeError):
    pass


def result_name(code: int) -> str:
    code = int(code) & 0xFFFFFFFF
    return NAMES.get(code, f"non-zero result 0x{code:X}")


def probe(task: str = TASK, runner: Optional[Callable[[List[str]], str]] = None) -> Optional[dict]:
    """The task's state, limit, last run, last result and next run, or None
    when no such task exists. `runner(argv) -> stdout` is injectable."""
    argv = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _PS.format(task=task)]
    if runner is None:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=60)
        if p.returncode != 0:
            if "No MSFT_ScheduledTask objects found" in (p.stderr or ""):
                return None
            raise TaskUnreadable((p.stderr or "").strip()[:300] or f"exit {p.returncode}")
        out = p.stdout
    else:
        out = runner(argv)
        if out is None:
            return None
    try:
        info = json.loads(out)
    except ValueError as exc:
        raise TaskUnreadable(f"not JSON: {out[:200]!r}") from exc
    info["last_result"] = int(info.get("last_result") or 0) & 0xFFFFFFFF
    return info


def _rows(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue                      # a torn tail is not a record
    return out


def last_completed(path: str) -> Optional[dict]:
    rows = _rows(path)
    return rows[-1] if rows else None


def record(info: Optional[dict], path: str, observed_at: str) -> bool:
    """Append the completed run `info` describes, once. A running task's
    result is not final, so nothing is recorded while it runs."""
    if not info or info.get("state") == "Running" or info.get("last_result") == NEVER_RUN:
        return False
    last = last_completed(path)
    if last and (last.get("last_run"), last.get("last_result")) == (info.get("last_run"), info.get("last_result")):
        return False
    from adaptive_apex.governance.locked_append import append_line
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    row = {"task": TASK, "last_run": info.get("last_run"), "last_result": info.get("last_result"),
           "result": result_name(info.get("last_result", 0)), "limit": info.get("limit"),
           "observed_at": observed_at}
    append_line(path, json.dumps(row, sort_keys=True))
    return True


def _day(stamp: Optional[str]) -> Optional[_dt.date]:
    try:
        return _dt.datetime.strptime(str(stamp)[:19], "%Y-%m-%dT%H:%M:%S").date()
    except (TypeError, ValueError):
        return None


def reading(last: Optional[dict], now: Optional[dict]) -> Tuple[str, str]:
    """(outcome, line) from the newest recorded completed run and the task now."""
    if now is None:
        return "SKIPPED", f"no scheduled task named {TASK!r}: nothing to read"
    head = f"limit {now.get('limit') or '(none)'}; now {now.get('state')}, next run {now.get('next_run') or '(none)'}"
    if last is None:
        return "SKIPPED", (f"{head}; UNMEASURED: no completed run recorded yet (the watcher records one "
                           "while the task is idle)")
    code = int(last.get("last_result", 0)) & 0xFFFFFFFF
    line = f"{head}; last completed run {last.get('last_run')}: {result_name(code)}"
    bad = []
    if code == TERMINATED:
        bad.append(f"the scheduler cut the run at its limit (the task read {last.get('limit')} when the run was recorded)")
    elif code != OK:
        bad.append(f"the last completed run ended {result_name(code)}")
    # a night the watcher never recorded: tonight's start is more than a day
    # after the newest recorded run, so the run between them went unread
    tonight, seen = _day(now.get("last_run")), _day(last.get("last_run"))
    if now.get("state") == "Running" and tonight and seen and (tonight - seen).days > 1:
        bad.append(f"no run was recorded between {seen} and tonight's start {tonight}")
    if bad:
        return "AMBER", "; ".join(bad) + " || " + line
    return "GREEN", line


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def task_receipt(run_on: str, live: str = ".", shadow: bool = False, *,
                 observed_at: Optional[str] = None, probe_f: Optional[Callable[[], Optional[dict]]] = None,
                 store: Optional[str] = None) -> Tuple[CheckReceipt, str]:
    """The nightly's receipt and its report line. Records the run first when
    the task is idle (a hand-run nightly), then reads the newest record."""
    path = store or os.path.join(live, STORE_REL)
    note = f"task {TASK!r}; record {path}"
    try:
        now = (probe_f or probe)()
        record(now, path, observed_at or run_on)
        outcome, line = reading(last_completed(path), now)
    except Exception as exc:                     # a question never takes the nightly down
        line = f"the scheduler could not be asked: {type(exc).__name__}: {str(exc)[:200]}"
        return _receipt(run_on, "ERROR", note, line), line
    detail = line
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + line)
    return _receipt(run_on, outcome, note, detail), line


def watcher_record(live: str, observed_at: str, *,
                   probe_f: Optional[Callable[[], Optional[dict]]] = None) -> bool:
    """One watcher cycle's act: record the nightly's completed run, if a new
    one is final. Never raises: the watcher's own work comes first."""
    try:
        return record((probe_f or probe)(), os.path.join(live, STORE_REL), observed_at)
    except Exception:
        return False
