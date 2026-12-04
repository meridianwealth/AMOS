"""The nightly backup's VERDICT, and nothing that writes (F104 / CL-1073).

`reading` decides what the backup record says: OK, or which way the copy off the disk failed. It was in
`governance/backup.py`, beside the copy, push, prune and drill writers; it moved here, whole and unchanged, so a
standing loop (the alerts rules, `alerts/rules.py` `backup_copy`) can read the verdict without importing those
writers into its reach (the loop census: `tests/test_f98_store_writes.py`, `tests/test_cl731_loop_reach.py`).
`backup.py` re-exports every name, so `backup.reading`, `backup.STALE_HOURS` and the rest are unchanged.

Pure: no clock (the caller passes `now_epoch`), no store, no git. The caller reads the rows.
"""
from __future__ import annotations

import os
from typing import Sequence

RECORD_REL = os.path.join("data", "governance", "backup", "runs.jsonl")
#: The watcher's staleness bound: one nightly cycle plus a two-hour slip, chosen
#: a priori (prod-18 §1.6, 26 h).
STALE_HOURS = 26
#: The restore drill. RULED: "a monthly restore drill" (addendum 863). A drill
#: is due when the newest drill on record is this many days old; a nightly drill
#: (every_days 1, about ten seconds at the real size) is PROPOSED as R-CL368-2.
DRILL_EVERY_DAYS = 30
#: The STORE-restore drill (F104 / CL-974). RULED: "a QUARTERLY scratch-restore
#: drill" (run-5 decision 6, ledger note 905f4bc5). 91 = 365.25 / 4 rounded
#: down, chosen a priori to turn the ruled word into days; it runs beside the
#: monthly drill above (863), which it does not replace.
STORE_DRILL_EVERY_DAYS = 91


def reading(rows: Sequence[dict], now_epoch: float, *, stale_hours: float = STALE_HOURS,
            drill_every_days: int = DRILL_EVERY_DAYS) -> dict:
    """The record's verdict. `state` is one of OK, NEVER_RUN, STALE, REFUSED,
    FAILED, REMOTE_MISMATCH, REMOTE_DRILL_FAILED, DRILL_FAILED, DRILL_OVERDUE,
    REMOTE_DRILL_OVERDUE, STORE_DRILL_FAILED, STORE_DRILL_OVERDUE (CL-974); `severity` RED for a secret refused or a remote that
    does not hold, or cannot give back, what was pushed, AMBER otherwise, None for
    OK. A run that pushed nothing because push was not enabled is a COPY-only
    run, not a failure: whether to push nightly is Hussain's (859)."""
    runs = [r for r in rows if r.get("kind") == "run"]
    if not runs:
        return {"state": "NEVER_RUN", "severity": "AMBER",
                "why": "no backup run is on record: nothing has copied the estate off its one disk"}
    last = runs[-1]
    good = [r for r in runs if r.get("copy_ok") and r.get("drill_ok") is not False]
    newest_good = max((float(r.get("epoch") or 0) for r in good), default=None)
    pushes = [p for p in last.get("pushes", [])]
    if any(p.get("secret") for p in pushes):
        return {"state": "REFUSED", "severity": "RED",
                "why": f"{last.get('stamp')}: a secret pattern in the outgoing range; nothing was pushed"}
    mism = [p["target"] for p in pushes if p.get("pushed") and not p.get("matches")]
    if mism:
        return {"state": "REMOTE_MISMATCH", "severity": "RED",
                "why": f"{last.get('stamp')}: the remote head after the push differs from the head pushed: {mism}"}
    if last.get("remote_drill_ok") is False:
        # CL-749: RED like REMOTE_MISMATCH (chosen a priori): both say the
        # off-site copy does not hold what the record claims it holds.
        bad = [d.get("target") for d in last.get("remote_drill", []) if not d.get("ok")]
        return {"state": "REMOTE_DRILL_FAILED", "severity": "RED",
                "why": f"{last.get('stamp')}: the remote could not be restored {bad}: "
                       f"{str([d.get('problems') for d in last.get('remote_drill', [])])[:200]}"}
    if last.get("drill_ok") is False:
        return {"state": "DRILL_FAILED", "severity": "AMBER",
                "why": f"{last.get('stamp')}: the restore drill failed: {str(last.get('drill_problems'))[:200]}"}
    if last.get("store_drill_ok") is False:
        # CL-974: AMBER like DRILL_FAILED (chosen a priori): the same claim,
        # that the copy gives the estate back, tested against the live tree.
        return {"state": "STORE_DRILL_FAILED", "severity": "AMBER",
                "why": f"{last.get('stamp')}: the store-restore drill failed: "
                       f"{str(last.get('store_drill_problems'))[:200]}"}
    refused = [p["target"] for p in pushes if p.get("refused")]
    if refused:
        return {"state": "REFUSED", "severity": "AMBER",
                "why": f"{last.get('stamp')}: the guard refused {refused}: {str(last.get('refusals'))[:200]}"}
    failed = [p["target"] for p in pushes if p.get("attempted") and not p.get("pushed")]
    if failed or not last.get("copy_ok"):
        return {"state": "FAILED", "severity": "AMBER",
                "why": f"{last.get('stamp')}: push failed {failed}; copy "
                       + ("ok" if last.get("copy_ok") else f"failed: {str(last.get('copy_error'))[:160]}")}
    if newest_good is None or now_epoch - newest_good > stale_hours * 3600:
        age = "never" if newest_good is None else f"{(now_epoch - newest_good) / 3600:.0f} h ago"
        return {"state": "STALE", "severity": "AMBER", "why": f"the newest verified copy was made {age}"}
    drills = [float(r.get("epoch") or 0) for r in runs if r.get("drill_ok") is True]
    first = min(float(r.get("epoch") or 0) for r in runs)
    grace = (drill_every_days + 2) * 86400
    if now_epoch - (max(drills) if drills else first) > grace:
        return {"state": "DRILL_OVERDUE", "severity": "AMBER",
                "why": "no passing restore drill within " + f"{drill_every_days + 2} days"}
    sdrills = [float(r.get("epoch") or 0) for r in runs if r.get("store_drill_ok") is True]
    if now_epoch - (max(sdrills) if sdrills else first) > (STORE_DRILL_EVERY_DAYS + 2) * 86400:
        return {"state": "STORE_DRILL_OVERDUE", "severity": "AMBER",
                "why": f"no passing store-restore drill within {STORE_DRILL_EVERY_DAYS + 2} days (CL-974)"}
    pushing = [float(r.get("epoch") or 0) for r in runs if any(p.get("pushed") for p in r.get("pushes", []))]
    if pushing:
        rdrills = [float(r.get("epoch") or 0) for r in runs if r.get("remote_drill_ok") is True]
        if now_epoch - (max(rdrills) if rdrills else min(pushing)) > grace:
            return {"state": "REMOTE_DRILL_OVERDUE", "severity": "AMBER",
                    "why": "the remote is pushed to but no passing remote restore drill within "
                           f"{drill_every_days + 2} days (CL-749)"}
    return {"state": "OK", "severity": None, "why": f"{last.get('stamp')}: copy verified"
            + ("; pushes matched" if pushes else "; push not enabled")}
