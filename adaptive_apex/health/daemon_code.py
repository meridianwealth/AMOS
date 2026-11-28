"""I05 HC-CLOSURE-SCRIPTS, the checker's half — is each running loop on the
code that is now on disk?

THE GAP, NAMED BEFORE THE BUILD (R3). The daemon manager restarts a loop when
the code it runs changes, and it decides that from a fingerprint over a watch
set. Nothing asked afterwards whether it had worked. The creation loop ran
for weeks on a rule engine the watch set did not contain (fault log CL-86):
the manager compared two fingerprints of the wrong set, found them equal and
printed *"source unchanged"*, and the nightly had no question about it.

WHAT THIS DOES. For every loop with a start record it asks the manager's OWN
function for the fingerprint of the code on disk and compares it with the one
the loop was started on — one implementation, the manager's, never a second
here. Where they differ it names the files in the loop's watch set that were
written after the loop started.

The walker's half of I05 is `adaptive_apex/governance/import_closure.py`:
first-party scripts are followed, so the watch set now holds what a loop
runs. This is the question that would have shown the walker was wrong —
provided the set is right, which is why both halves are one step.

WHAT IT DOES NOT DO. It does not look at configuration a loop loads: whether
a loop re-reads a config file each cycle or holds it from start is not
derivable from the record, and guessing would raise an alarm on every file a
loop rewrites for itself. It does not ask whether the process is alive; the
watcher's heartbeat does. A mismatch within one ensure cycle of a commit is
real and brief, and an AMBER files only when it persists.

New rule: AMBER only (build-order ruling R-12, self-resolved 2026-10-02).
"""

from __future__ import annotations

import datetime as _dt
import os
from typing import List, Optional

from .ledger import CheckReceipt

QUESTION_ID = "HC.daemon_code"


def _manager():
    from scripts import daemon_manager
    return daemon_manager


#: CL-288 (F22 third fold, 2026-10-16): the deploy gate's decisions a HOLD is.
_HOLDS = ("DEFER_UNCOMMITTED", "REFUSE_PREFLIGHT")


def _held_since(dm, name: str, rec: dict, fp_disk: str) -> Optional[str]:
    """The day the deploy gate began DELIBERATELY holding this loop on its
    loaded code, or None. A hold is the gate's newest decision for the loop
    being DEFER_UNCOMMITTED or REFUSE_PREFLIGHT about exactly this pair of
    fingerprints (`scripts/daemon_manager.py` `ensure`, CL-244). Read from the
    gate's own record, never re-derived here."""
    path = os.path.join(dm.ROOT, "data", "daemon", "deploy_decisions.jsonl")
    try:
        with open(path, encoding="utf-8") as fh:
            rows = [r for r in (_json_row(l) for l in fh) if r and r.get("loop") == name]
    except OSError:
        return None
    if not rows:
        return None
    last = rows[-1]
    if (last.get("action") not in _HOLDS or last.get("fp_disk") != fp_disk
            or last.get("fp_running") != rec.get("source_fp")):
        return None
    start = last
    for r in reversed(rows):
        if r.get("action") in _HOLDS and r.get("fp_running") == rec.get("source_fp"):
            start = r
        else:
            break
    return str(start.get("at") or "")[:10] or None


def _json_row(line: str):
    import json
    try:
        r = json.loads(line)
    except ValueError:
        return None
    return r if isinstance(r, dict) else None


def daemon_code_receipt(run_on: str, manager=None) -> CheckReceipt:
    """CL-288 (F22 third fold, 2026-10-16). Since CL-244 the manager keeps a
    loop on the code it loaded while any watched file is uncommitted (or the
    preflight refuses the new code), so "not on the code on disk" became the
    DESIGNED state of every deferral and this question ambered on it. A loop
    the deploy gate's own record says it is holding, with the hold begun on
    THIS run day, is named and not counted stale; a hold begun on an EARLIER
    day has survived a nightly and stays AMBER, worded as the hold it is. A
    mismatch the gate does not account for is AMBER as before."""
    dm = manager or _manager()
    stale: List[str] = []
    held: List[str] = []
    running = 0
    for name in sorted(dm.LOOPS):
        rec = dm._read_pid(name)
        if not rec or not rec.get("source_fp"):
            continue
        running += 1
        fp_disk = dm._source_fingerprint(name)
        if rec["source_fp"] == fp_disk:
            continue
        since = _held_since(dm, name, rec, fp_disk)
        if since and since >= str(run_on)[:10]:
            held.append(f"`{name}` held by the deploy gate since {since} (uncommitted or "
                        "refused code; it keeps the code it loaded)")
            continue
        if since:
            stale.append(f"`{name}` has been held by the deploy gate since {since}, past a "
                         "nightly: a watched file has stayed uncommitted, or the new code "
                         "keeps failing the preflight (`data/daemon/deploy_decisions.jsonl`)")
            continue
        started = float(rec.get("started_at") or 0)
        changed = []
        for rel in dm._watched(name):
            p = os.path.join(dm.ROOT, rel)
            try:
                if os.path.getmtime(p) > started:
                    changed.append(rel)
            except OSError:
                changed.append(f"{rel} (now missing)")
        when = _dt.datetime.fromtimestamp(started).strftime("%Y-%m-%d %H:%M")
        if changed:
            shown = ", ".join(sorted(changed)[:4])
            more = f" (+{len(changed) - 4} more)" if len(changed) > 4 else ""
            stale.append(f"`{name}`, started {when}, has not been restarted "
                         f"since {len(changed)} file(s) it runs were written: "
                         f"{shown}{more}")
        else:
            stale.append(f"`{name}`, started {when}, was started on a "
                         "different set of files than it is now watched for")
    if running == 0:
        outcome, detail = "SKIPPED", "UNMEASURED — no loop has a start record"
    elif stale:
        outcome, detail = "AMBER", (
            f"{len(stale)} of {running} running loop(s) are not on the code "
            "now on disk: " + "; ".join(stale))
    else:
        outcome, detail = "GREEN", (
            f"{running} running loops, each on the code now on disk "
            "(start fingerprint equals the manager's own, recomputed)")
        if held:
            detail = (f"{running} running loops: {running - len(held)} on the code now on "
                      f"disk, and {len(held)} deliberately held today: " + "; ".join(held))
    if stale and held:
        detail += "; also deliberately held today: " + "; ".join(held)
    return CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id=QUESTION_ID,
        outcome=outcome, seed=None,
        inputs_note=f"{running} start records under data/daemon; fingerprint "
                    "by scripts/daemon_manager.py",
        detail=detail)
