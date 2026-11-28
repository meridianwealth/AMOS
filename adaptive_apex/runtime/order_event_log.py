"""The live order-event journal — every order event, durably, as it happens (CL-70).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
On the live path the decision journal (`restart_recovery.DecisionJournal`) is
in memory and says so in its own `KNOWN_GAPS`; `artifacts/live/decisions.jsonl`
carries no id and no timestamp (12,513 rows, every one keyed
`symbol, venue, status, stage, decision, intent, ...`); and a submit, a fill, a
cancel or a rejection reaches the order book as STATE and writes no event. So a
restart between deciding and sending loses the half-decision without a trace,
and what the venue did, in what order, cannot be replayed. Measured (addendum
450, `scripts/mc_diagnosability.py`): the estate answers 0%, 0% and 20% of the
five troubleshooting questions on the live incident classes.

WHAT THIS DOES
--------------
* `OrderEventLog.append(kind, **fields)` writes ONE row: schema version, a
  per-file sequence number, the event kind, the ORIGIN time the caller supplies
  (the venue's or the market event's own clock) beside the OBSERVED time (the
  clock this log is given), the ids that join across stores (decision id,
  AMOS1 tag, venue client id, venue order id), and a checksum of the row.
* **Write-ahead for intents.** `durable=True` (the default) fsyncs before
  returning, so a `SUBMIT_INTENT` is on disk BEFORE the order is sent. A
  process that dies after sending finds the intent at restart with no answer
  beside it — `unanswered_intents()` — and treats it as an order whose
  existence is unknown, never as one that did not happen (Candea & Fox 2003,
  crash-only: recovery is the only start-up path).
* **A torn last line is read, not fatal.** Every row carries a checksum; a
  reader stops at a bad TAIL and reports it, and reports a bad line in the
  MIDDLE as corruption rather than skipping it (Pillai et al. 2014: an append
  that is not atomic "could contain garbage").
* The lock is the estate's own (`governance/locked_append.pair_lock`, CL-100)
  — one writer at a time across processes.

PROVENANCE (R1)
---------------
Primary sources, graded in `research/R-F23-testing-engine-log.md`: MiFID II
RTS 6 Art. 28 (A — record each order event immediately, with identifiers and
time; applied here BY ANALOGY, spot crypto is not a MiFID instrument, stated);
RTS 25 Annex Table 2 (A — "Any other trading activity — 1 millisecond — 1
millisecond or better": timestamps are UTC epoch milliseconds); Candea & Fox
2003 (A); Pillai et al. OSDI 2014 (A). Counter-source read: Overeem, Spoor &
Jansen 2021 (A) — event-sourced stores suffer "event system evolution", so the
schema is VERSIONED from row one (`v`).
`fsync` per intent, not per every row: chosen a priori — an intent is the one
row whose loss creates an unknown order; status rows are re-derivable from the
venue. Windows' `os.fsync` is `FlushFileBuffers` (NOT researched on NTFS to the
standard Pillai set for Linux — stated as a limit).

DETERMINISM: the log never reads a clock it was not given. Origin times come
from the caller; with no clock the observed time is None, and says so.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterator, List, Optional

from adaptive_apex.governance.locked_append import pair_lock

SCHEMA = 1
DEFAULT_PATH = os.path.join("data", "live", "order_events.jsonl")

# ---- event kinds ------------------------------------------------------------
DECISION = "DECISION"
SUBMIT_INTENT = "SUBMIT_INTENT"          # written, fsynced, THEN the order is sent
SUBMIT_ACK = "SUBMIT_ACK"                # the venue answered with an order id
SUBMIT_REFUSED = "SUBMIT_REFUSED"        # the venue decided: nothing exists
SUBMIT_UNKNOWN = "SUBMIT_UNKNOWN"        # the order may exist
RESOLVED_ADOPTED = "RESOLVED_ADOPTED"    # an unknown order found at the venue, adopted
RESOLVED_ABSENT = "RESOLVED_ABSENT"      # an unknown order proven absent
ORDER_STATUS = "ORDER_STATUS"            # a status change the bot applied
#: F63 (CL-197, 2026-10-09). A fill the bot APPLIED, once per order and leg,
#: with the VENUE'S own fill time as `ts_origin` (Kraken `closetm`). Before
#: this there was no fill kind and `ORDER_STATUS` was written by no code, so a
#: fill never reached the journal and the bar-close-to-fill delay the
#: declared-horizon rule turns on (addendum 665) had no second end. Read by
#: `runtime/execution_delay.py`.
FILL = "FILL"
CANCEL_REQUEST = "CANCEL_REQUEST"
CANCEL_RESULT = "CANCEL_RESULT"
RECONCILE = "RECONCILE"
QUARANTINE = "QUARANTINE"
VENUE_GUARD = "VENUE_GUARD"              # mode, clock, dead-man, outage side
RESTART = "RESTART"
LOOKUP = "LOOKUP"                        # an unknown order asked for by client id (CL-536)

KINDS = frozenset({DECISION, SUBMIT_INTENT, SUBMIT_ACK, SUBMIT_REFUSED,
                   SUBMIT_UNKNOWN, RESOLVED_ADOPTED, RESOLVED_ABSENT,
                   ORDER_STATUS, CANCEL_REQUEST, CANCEL_RESULT, RECONCILE,
                   QUARANTINE, VENUE_GUARD, RESTART, FILL, LOOKUP})

#: An intent is ANSWERED by any of these carrying the same client id.
ANSWERS = frozenset({SUBMIT_ACK, SUBMIT_REFUSED, RESOLVED_ADOPTED, RESOLVED_ABSENT})

#: Join keys, in the order a reader looks for them.
ID_FIELDS = ("decision_id", "tag", "client_order_id", "venue_order_id")


class OrderEventLogMisuse(Exception):
    pass


def _checksum(body: dict) -> str:
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


@dataclass
class ReadResult:
    rows: List[dict] = field(default_factory=list)
    torn_tail: bool = False
    corrupt_lines: List[int] = field(default_factory=list)
    #: CL-672: lines holding a hard stop's NUL run. Crash residue, not
    #: corruption; a row written whole after the run is still in `rows`.
    residue_lines: List[int] = field(default_factory=list)


def _verified(raw: bytes):
    """The row on `raw` with its checksum checked, or None."""
    try:
        row = json.loads(raw.decode("utf-8"))
        sig = row.pop("sum", None)
        return row if isinstance(row, dict) and sig == _checksum(row) else None
    except (ValueError, UnicodeDecodeError, AttributeError):
        return None


def read(path: str) -> ReadResult:
    """Every intact row in order. A bad LAST line is a torn tail (a crash in
    the middle of a write); a bad line anywhere else is corruption and is
    named by line number, never dropped in silence.

    CL-672: a line holding a NUL run (a hard stop's zero-filled region) is
    named in `residue_lines` and split on the run by `jsonl_rows.lines`, so
    the intent a restarted engine appended straight after the NULs is read,
    checksum and all, instead of lost with the line."""
    from adaptive_apex.governance import jsonl_rows as _jr
    out = ReadResult()
    if not os.path.exists(path):
        return out
    with open(path, "rb") as fh:
        lines = fh.read().split(b"\n")
    if lines and lines[-1] == b"":
        lines = lines[:-1]
    for i, raw in enumerate(lines, start=1):
        if b"\x00" in raw:
            out.residue_lines.append(i)
            for piece in _jr.lines([raw]):
                row = _verified(piece)
                if row is not None:
                    out.rows.append(row)
                elif i not in out.corrupt_lines:
                    out.corrupt_lines.append(i)     # an object whose checksum fails
            continue
        row = _verified(raw)
        ok = row is not None
        if ok:
            out.rows.append(row)
        elif i == len(lines):
            out.torn_tail = True
        else:
            out.corrupt_lines.append(i)
    return out


class OrderEventLog:
    """Append-only, one row per order event. See the module docstring."""

    def __init__(self, path: str = DEFAULT_PATH, *,
                 clock: Optional[Callable[[], float]] = None,
                 run_id: str = ""):
        self.path = os.fspath(path)
        self.clock = clock
        self.run_id = str(run_id)
        prior = read(self.path)
        self._seq = max((int(r.get("seq", 0)) for r in prior.rows), default=0)
        #: A torn tail found at open is itself an event worth recording.
        self.opened_with_torn_tail = prior.torn_tail
        self.opened_with_corruption = tuple(prior.corrupt_lines)

    def append(self, kind: str, *, ts_origin=None, durable: bool = True,
               **fields) -> dict:
        if kind not in KINDS:
            raise OrderEventLogMisuse(f"unknown event kind {kind!r}")
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with pair_lock(self.path):
            # Re-read the tail's sequence under the lock: another process may
            # have appended since this object opened.
            self._seq = max(self._seq, _last_seq(self.path)) + 1
            body = {"v": SCHEMA, "seq": self._seq, "kind": kind,
                    "run_id": self.run_id,
                    "ts_origin": ts_origin,
                    "ts_observed": (round(self.clock() * 1000) / 1000.0)
                    if self.clock else None}
            for k, v in fields.items():
                body[k] = v
            body["sum"] = _checksum({k: v for k, v in body.items()})
            line = json.dumps(body, sort_keys=True, default=str)
            if "\n" in line:
                raise OrderEventLogMisuse("a row cannot contain a newline")
            with open(self.path, "ab") as fh:
                fh.write((line + "\n").encode("utf-8"))
                fh.flush()
                if durable:
                    os.fsync(fh.fileno())
        body.pop("sum", None)
        return body


def _last_seq(path: str) -> int:
    """The sequence of the last intact row, read from the file's tail."""
    if not os.path.exists(path):
        return 0
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        fh.seek(max(0, size - 65536))
        tail = fh.read().split(b"\n")
    # CL-672: a row glued onto a NUL run is the newest row; skipping its line
    # would hand the next event a sequence number already used.
    from adaptive_apex.governance import jsonl_rows as _jr
    for raw in reversed(list(_jr.lines(tail))):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw.decode("utf-8"))
            return int(row.get("seq", 0))
        except (ValueError, UnicodeDecodeError):
            continue
    return 0


def unanswered_intents(rows: List[dict]) -> List[dict]:
    """Intents with no answer: orders whose existence is UNKNOWN. A restart
    that finds one must look the client id up at the venue before anything
    else is sent — the half-decision `DecisionJournal` loses silently."""
    answered = {r.get("client_order_id") for r in rows if r.get("kind") in ANSWERS}
    return [r for r in rows if r.get("kind") == SUBMIT_INTENT
            and r.get("client_order_id") not in answered]


def history(rows: List[dict], **match) -> List[dict]:
    """Every row whose join keys match — the BEFORE question, by id lookup
    rather than a text grep."""
    out = []
    for r in rows:
        if all(r.get(k) == v for k, v in match.items()):
            out.append(r)
    return out


def answers_five(rows: List[dict], client_order_id: str) -> Dict[str, bool]:
    """Addendum 450's five questions, asked of this log for one order: WHAT
    happened, WHEN (origin clock), WHICH (an id joining stores), WHY (a class
    or reason), BEFORE (prior events for the same entity, ordered)."""
    mine = history(rows, client_order_id=client_order_id)
    return {
        "WHAT": bool(mine),
        "WHEN": any(r.get("ts_origin") is not None for r in mine),
        "WHICH": any(r.get("decision_id") and r.get("tag") for r in mine),
        "WHY": any(r.get("reason") or r.get("rejection_class") for r in mine)
        or any(r.get("kind") == SUBMIT_ACK for r in mine),
        "BEFORE": len(mine) >= 2 and all(
            a["seq"] < b["seq"] for a, b in zip(mine, mine[1:])),
    }
