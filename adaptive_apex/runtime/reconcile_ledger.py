"""The live drift meter — every reconciliation, written down; every mismatch, aged.

THE GAP, NAMED (R3, 2026-09-30)
--------------------------------
`LiveBot.reconcile()` produces a per-identity discrepancy report — the
reconciler's own docstring calls that report "the product" — and every
caller PRINTED it. Nothing kept it. So the estate could not answer, for any
day, how far its own picture of position, orders and cash sat from the
venue's, nor for how long a mismatch had persisted. That is the ONE
measurement of how often the races in `order_race_harness.py` actually
happen on Kraken and IBKR, and it did not exist; the harness's sampled
rates are invented for exactly this reason.

What the estate did in its absence: a reconciliation was a line on a
console that scrolled away.

WHAT THIS DOES
--------------
`record(path, report, as_of=, source=)` appends ONE row per reconciliation
pass: the verdict counts, the mismatching identities with their detail, and
`as_of` — the moment the venue was asked, threaded in by the caller.

`drift_summary(rows)` folds the rows: per identity, its CURRENT kind and
`persisted_since` — the `as_of` of the first row of the unbroken run of
mismatches that ends at the newest row. A mismatch that clears and returns
starts a new run. The summary is derived every time from the rows and never
stored, so it cannot drift from them.

DETERMINISM
-----------
No clock in this module. `as_of` is the caller's, and the two runners that
call it are orchestration (`LiveStateStore.save` stamps `saved_ts` on the
same footing). Nothing here decides anything; it records.

WHAT IT DOES NOT DO
-------------------
It does not repair. It does not gate. The reconciler is read-only by its own
rule (`runtime/reconciler.py`: "a read-only nightly reconciliation must
never [act]"), and the ledger inherits that. What to do about a persisted
mismatch is the operator's, and `persisted_since` is what that decision
reads.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Mapping, Optional
from adaptive_apex.governance.locked_append import open_append

DEFAULT_PATH = "data/live/reconciliation.jsonl"

_CLEAN_KINDS = {"MATCHED", "CASH_MATCHED"}
#: A leg the reconciler could not observe is UNCHECKED — recorded on the row
#: by name, never counted as drift and never counted as clean. The reconciler
#: itself refuses to call it matched ("unchecked is not matched"); the ledger
#: keeps that distinction rather than collapsing it either way.
_UNOBSERVED_KINDS = {"CASH_UNOBSERVED"}


def _mismatches(report: Mapping) -> list[dict]:
    """The report's non-clean verdicts, in the per-identity shape.

    The count-only reconciler carries no identities; its two booleans are
    reported as identities named `positions` and `orders` so the ledger has
    ONE shape and a reader never has to know which reconciler ran.
    """
    if "verdicts" in report:
        return [dict(v) for v in report["verdicts"]
                if v.get("kind") not in _CLEAN_KINDS
                and v.get("kind") not in _UNOBSERVED_KINDS]
    out = []
    if report.get("position_mismatch"):
        out.append({"kind": "COUNT_MISMATCH", "identity": "positions",
                    "detail": f"venue {report.get('venue_position_count')} vs "
                              f"local {report.get('local_position_count')}"})
    if report.get("order_mismatch"):
        out.append({"kind": "COUNT_MISMATCH", "identity": "orders",
                    "detail": f"venue {report.get('venue_order_count')} vs "
                              f"local {report.get('local_order_count')}"})
    return out


def make_row(report: Mapping, *, as_of: str, source: str) -> dict:
    if not as_of:
        raise ValueError("as_of is required — a reconciliation with no moment "
                         "cannot be aged")
    status = report.get("status")
    if status and status != "OK" and "verdicts" not in report \
            and "position_mismatch" not in report:
        # RECONCILE_FAILED / RECONCILE_BLOCKED_BY_ADAPTER: the venue was NOT
        # asked. Recorded as such, never as clean.
        return {"as_of": str(as_of), "source": str(source), "asked": False,
                "status": str(status), "reason": str(report.get("reason", "")),
                "clean": None, "mismatches": []}
    mm = _mismatches(report)
    unobserved = sorted(v.get("identity", "?") for v in report.get("verdicts", [])
                        if v.get("kind") in _UNOBSERVED_KINDS)
    return {"as_of": str(as_of), "source": str(source), "asked": True,
            "status": "OK", "clean": not mm, "unobserved": unobserved,
            "counts": dict(report.get("counts", {})),
            "mismatches": mm}


def record(path, report: Mapping, *, as_of: str, source: str) -> dict:
    row = make_row(report, as_of=as_of, source=source)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


def read_rows(path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def drift_summary(rows: Iterable[Mapping]) -> dict:
    """Per identity: current kind and how long it has persisted.

    Only rows where the venue was ASKED count; a failed pass neither clears
    nor extends a run, because it says nothing about the venue.
    """
    asked = [r for r in rows if r.get("asked")]
    if not asked:
        return {"asked_passes": 0, "newest_as_of": None, "clean_now": None,
                "open": {}, "note": "no reconciliation has asked the venue yet"}
    runs: dict[str, dict] = {}     # identity -> {"kind", "since", "open"}
    for r in asked:
        present = {}
        for m in r.get("mismatches", []):
            ident = m.get("identity")
            present[ident] = m
            cur = runs.get(ident)
            if cur is None or not cur["open"] or cur["kind"] != m.get("kind"):
                runs[ident] = {"kind": m.get("kind"), "since": r["as_of"],
                               "detail": m.get("detail", ""), "open": True}
            else:
                cur["detail"] = m.get("detail", "")
        for ident, cur in runs.items():
            if ident not in present:
                cur["open"] = False
    newest = asked[-1]
    open_now = {k: {"kind": v["kind"], "persisted_since": v["since"],
                    "detail": v["detail"]}
                for k, v in runs.items() if v["open"]}
    return {"asked_passes": len(asked), "newest_as_of": newest["as_of"],
            "clean_now": bool(newest.get("clean")), "open": open_now,
            "unobserved": list(newest.get("unobserved") or [])}


def summary_line(path=DEFAULT_PATH) -> str:
    s = drift_summary(read_rows(path))
    if not s["asked_passes"]:
        return "LIVE DRIFT (local vs venue): UNMEASURED — no reconciliation has asked the venue"
    unob = s.get("unobserved") or []
    tail = f"; unchecked: {', '.join(unob)}" if unob else ""
    if s["clean_now"]:
        return (f"LIVE DRIFT (local vs venue): CLEAN at {s['newest_as_of']} "
                f"({s['asked_passes']} passes){tail}")
    parts = [f"{k} {v['kind']} since {v['persisted_since']}" for k, v in
             sorted(s["open"].items())]
    return (f"LIVE DRIFT (local vs venue): {len(parts)} OPEN at {s['newest_as_of']} — "
            + "; ".join(parts) + tail)
