"""What the executor must remember OUTSIDE git, and what it must tell someone.

**THE GAP, NAMED BEFORE THE BUILD (R3).** F52 / CL-153, the half the fault row
did not name. The executor's ONLY memory of which signed commands it has
already run is `data/runs/runs.jsonl` — `pending_inputs` treats an input with
no run row as new, and the duplicate-nonce refusal reads the same rows. That
file is TRACKED by git. On 2026-10-03 a `git stash` in this tree rewound 59
live stores to HEAD (the session's own record), `runs.jsonl` among them: HEAD
held 3 rows and the disk 6 (measured, `git show d6f113f:data/runs/runs.jsonl`).
The executor then saw `inp-pmu8cmo5y-1`, VERIFIED on 2026-09-19, as PENDING
and walked it again — the log reads `executed: [('run-inp-pmu8cmo5y-1',
'expired')]` at 03:12:16. Only the envelope's age stopped a second run; a
command signed that morning would have EXECUTED TWICE. The design's own
invariant 3 ("no nonce is executed twice", charter R-C1) was tested against an
adversarial ledger, never against an outside actor rewinding the store.

**WHAT THIS DOES.**
  * `journal_nonce` — a WRITE-AHEAD row per command, appended (one locked
    line, `governance/locked_append.append_line`) BEFORE the run is queued.
    Helland's principle (A, CIDR 2007, "the entity must remember they have
    been processed. This knowledge is state"; B, ACM Queue 2012, "Message
    consumption is recorded before processing ... the message is effectively
    not delivered at all") — recording BEFORE the effect gives AT-MOST-ONCE:
    a crash between the journal and the effect loses the run VISIBLY (a
    journalled input with no terminal row) instead of running it twice. For a
    signed operator command, a lost run the operator can see and re-sign is
    the cheaper failure; a second execution is not reversible.
  * The journal lives at `data/runs/nonce_journal.jsonl`, which `.gitignore`
    names, so no stash, checkout or reset of tracked files can rewind it.
  * `record_fault` — every failure the executor used to swallow into stdout
    (a write that exhausted its retry budget, a run stranded mid-lifecycle, a
    store found rewound) is one row in `data/runs/executor_faults.jsonl`,
    also out of git, which `alerts/rules.executor_faults` reads. Recovered
    retries are NOT faults (they are counted on the heartbeat): a 2 ms race
    that cost one retry is not something to wake anyone for.

**WHAT IT DOES NOT DO.** It does not fsync: a process crash keeps the line
(the OS has it), a power cut may not — the same exposure as the command's own
artefact, so the record is as durable as the effect it guards, which is
Helland's bar. A `git clean -x` or a deleted `data/runs/` would erase it; the
executor then falls back to the runs store alone (stated, not hidden).
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

from adaptive_apex.governance.locked_append import append_line
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

JOURNAL_BASENAME = "nonce_journal.jsonl"
FAULTS_BASENAME = "executor_faults.jsonl"

#: The fault kinds the alert rule escalates. Each is a condition the executor
#: itself decided; the rule attaches a tier and nothing else.
FAULT_KINDS = ("write_refused", "stranded_run", "store_rewound",
               "journal_unwritable", "poll_error")


def journal_path(root: str) -> str:
    return os.path.join(root, "data", "runs", JOURNAL_BASENAME)


def faults_path(root: str) -> str:
    return os.path.join(root, "data", "runs", FAULTS_BASENAME)


def _read_jsonl(path: str) -> List[dict]:
    out: List[dict] = []
    try:
        fh = open(path, encoding="utf-8")
    except FileNotFoundError:
        return out
    with fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue                 # a torn tail is not a row
            if isinstance(r, dict):
                out.append(r)
    return out


def journal_nonce(root: str, *, input_id: str, nonce: Optional[str],
                  cmd: Optional[str], t: str, pid: int) -> dict:
    """Append the write-ahead row. Raises on failure — the caller refuses
    the run rather than proceed unjournalled (fail closed)."""
    row = {"input_id": str(input_id), "nonce": nonce, "cmd": cmd, "t": t,
           "pid": pid}
    append_line(journal_path(root),
                json.dumps(row, sort_keys=True, ensure_ascii=False),
                timeout=5.0)
    return row


def journalled(root: str) -> Dict[str, dict]:
    """input_id -> its FIRST journal row (first wins: it is the original)."""
    out: Dict[str, dict] = {}
    for r in _read_jsonl(journal_path(root)):
        iid = r.get("input_id")
        if iid and iid not in out:
            out[str(iid)] = r
    return out


def journalled_nonces(root: str) -> set:
    return {r.get("nonce") for r in _read_jsonl(journal_path(root))
            if r.get("nonce")}


def record_fault(root: str, *, kind: str, t: str, detail: str,
                 path: Optional[str] = None, run_id: Optional[str] = None,
                 pid: Optional[int] = None) -> Optional[dict]:
    """One fault row. Never raises: the fault log failing must not take the
    executor down with it — it returns None, and the caller's summary
    still carries the error (the stdout log is the last resort)."""
    if kind not in FAULT_KINDS:
        raise ValueError(f"unknown executor fault kind: {kind}")
    row = {"kind": kind, "t": t, "detail": detail[:500], "path": path,
           "run_id": run_id, "pid": pid}
    try:
        append_line(faults_path(root),
                    json.dumps(row, sort_keys=True, ensure_ascii=False),
                    timeout=5.0)
        return row
    except Exception:
        return None


def read_faults(root: str) -> Optional[List[dict]]:
    """Every fault row, or None when the log does not exist (no fault ever
    recorded — distinct from an unreadable source, which the rule names)."""
    p = faults_path(root)
    if not os.path.exists(p):
        return None
    return _read_jsonl(p)
