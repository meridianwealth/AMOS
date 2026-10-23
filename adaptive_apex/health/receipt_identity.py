"""Which code wrote the harness ledger's receipts on a day — the reader of
F107's run-identity record (CL-376, CL-377).

THE GAP (R3). A receipt says what was checked and what was found; nothing
said which code checked it, from which tree, with which uncommitted edits, or
which of the ledger's several writers (the nightly and the watcher from the
working copy; the alerts loop and the run room's commands from a release)
wrote it. `governance/run_identity.py` now records that beside the ledger;
this module answers the question a person asks of it: *for run day D, which
runs wrote receipts, on what code, and how many receipts can say nothing?*

It reads two files and writes none. Every count it gives is a count of rows
it read; a row with no claim is UNATTRIBUTED and counted as such, never folded
into a run.
"""
from __future__ import annotations

import hashlib
import json
import os
from typing import Dict, List, Optional

from adaptive_apex.governance import run_identity as RI
from adaptive_apex.health import HEALTH_DATA_DIR
from adaptive_apex.health.ledger import LEDGER_BASENAME, RUNS_BASENAME


def day_report(run_on: Optional[str] = None, *, root: str = HEALTH_DATA_DIR) -> dict:
    """{"run_on", "rows", "states": {state: n}, "runs": [per-run summary],
    "orphans": n}. With `run_on` None, every day."""
    ledger = os.path.join(root, LEDGER_BASENAME)
    idents, claims = RI.read_runs(os.path.join(root, RUNS_BASENAME), store=LEDGER_BASENAME)
    states: Dict[str, int] = {}
    per_run: Dict[str, Dict[str, object]] = {}
    starts = set()
    n = 0
    if os.path.exists(ledger):
        with open(ledger, "rb") as fh:
            off = 0
            for raw in fh:
                starts.add(off)
                here, off = off, off + len(raw)
                if not raw.strip():
                    continue
                try:
                    day = json.loads(raw).get("run_on")
                except ValueError:
                    day = None
                if run_on is not None and day != run_on:
                    continue
                n += 1
                cl = claims.get(here, [])
                if not cl:
                    st, rid = RI.UNATTRIBUTED, None
                elif len({c[0] for c in cl}) > 1:
                    st, rid = RI.CONFLICT, None
                else:
                    rid = cl[0][0]
                    ok = rid in idents and any(c[1] == hashlib.sha256(raw).hexdigest() for c in cl)
                    st = RI.ATTRIBUTED if ok else RI.MISMATCH
                states[st] = states.get(st, 0) + 1
                if st == RI.ATTRIBUTED:
                    s = per_run.setdefault(rid, {"rows": 0})
                    s["rows"] = int(s["rows"]) + 1
    runs: List[dict] = []
    for rid, s in sorted(per_run.items()):
        i = idents[rid]
        runs.append({
            "run_id": rid, "rows": s["rows"], "writer": i.get("writer"),
            "kind": i.get("kind"), "release_id": i.get("release_id"),
            "commit": i.get("commit"), "faithful": i.get("faithful"),
            "not_named_by": i.get("not_named_by"),
            "not_named": [(f["path"], f["state"]) for f in i.get("not_named", [])],
            "uncommitted_digest": i.get("uncommitted_digest"),
            "code_digest": i.get("code_digest"), "python": i.get("python"),
            "loaded_later": len(i.get("loaded_later", [])),
        })
    orphans = sum(1 for o in claims if o not in starts)
    return {"run_on": run_on, "rows": n, "states": states, "runs": runs, "orphans": orphans}


def code_line(rep: dict) -> str:
    """One line for the nightly's log: what code graded the day."""
    parts = []
    for r in rep["runs"]:
        code = r["release_id"] or (r["commit"] or "unknown")[:10]
        nn = len(r["not_named"])
        tag = "" if r["faithful"] else " NOT FAITHFUL"
        parts.append(f"{r['writer']} on {code}"
                     + (f" +{nn} not in it ({(r['uncommitted_digest'] or '')[:12]})" if nn else "")
                     + f" [{r['rows']} rows{tag}]")
    un = rep["states"].get(RI.UNATTRIBUTED, 0)
    bad = rep["states"].get(RI.MISMATCH, 0) + rep["states"].get(RI.CONFLICT, 0)
    return (f"CODE ({rep['run_on'] or 'all days'}): " + ("; ".join(parts) or "no attributed rows")
            + f"; {un} of {rep['rows']} rows UNATTRIBUTED" + (f", {bad} MISMATCH/CONFLICT" if bad else ""))
