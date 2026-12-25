"""The OUTBOX — an append-only ledger of every delivery decision (CL-89 component 1).

The record first, the send second: a row is appended BEFORE the adapter is called
and the result is appended as its own row afterwards, so a crash between the two
leaves a `queued` row with no `sent` — visible, never silent. A failed send is a
row that says so.

One row per event, never rewritten. The current state of an alert is FOLDED from
its rows (`fold`), keyed on the source's OWN id — the finding id, the work-order
id, the daemon name, the fault name, the run id. Nothing here invents a key.

Row kinds (`KINDS`):
  queued       a decision to send, before the adapter is called
  sent         the adapter accepted it (`result.ok`), the first send of a key
  repeat       a P0 re-sent at the repeat interval, or a P1's single 24 h repeat
  escalated    a P0 re-sent past the escalation interval, with sound
  failed       the adapter refused or the pipe was down; `result` says why
  deferred     held for quiet hours (P1/P2 only), recorded once per key per day
  baseline     a P1 condition that PRE-DATED the notifier — recorded, never sent
  resolved     a key that was open and no longer appears in the candidates
  ack          the operator acknowledged (button or /ack)
  mute         the operator muted the key until `muted_until` (P0 ignores it)
  digest       the day's digest went out (one per day)
  activity     the day's activity section went out (one per day, F129), its own row so
               a failed section retries without re-sending the digest
  self_healed  a managed loop read down and came back before any page was owed (CL-540);
               recorded and counted in the digest, never sent
  unconfigured no token / chat id — recorded once per key per day, nothing sent
  pipe_red     the pipe has been down 30 minutes; a RED receipt was filed
  unobserved   an unresolved key whose SOURCE could not be read this poll: the incident stays
               open, recorded once per key per day, never sent (F285 / CL-1226)
  standing     the day's standing-incidents message went out (one per day, F285 / CL-1224,
               PROVISIONAL R-CL1224-1)

Clock: every row carries `at` (epoch) and `day`, both THREADED from the caller;
this module never reads the wall clock.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

OUTBOX_REL = os.path.join("data", "alerts", "outbox.jsonl")

KINDS = ("queued", "sent", "repeat", "escalated", "failed", "deferred",
         "baseline", "resolved", "ack", "mute", "digest", "unconfigured",
         "pipe_red", "activity", "self_healed", "unobserved", "standing")
REQUIRED = ("kind", "at", "day", "key", "tier")


class OutboxMisuse(Exception):
    """A row without its required fields, or of an unnamed kind."""


def path(root: str = ".") -> str:
    return os.path.join(root, OUTBOX_REL)


def append(root: str, row: dict) -> dict:
    """Append one row. Validates shape, never content — the content rules
    live in `content.py` and run BEFORE a row is queued."""
    missing = [k for k in REQUIRED if k not in row]
    if missing:
        raise OutboxMisuse(f"outbox row missing {missing}: {sorted(row)}")
    if row["kind"] not in KINDS:
        raise OutboxMisuse(f"outbox row kind {row['kind']!r} is not one of {KINDS}")
    from adaptive_apex.governance.live_root import stamp_row
    row = stamp_row(row)  # CL-244, addendum 717 ruling 1: every record row carries the release id
    p = path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return row


def read(root: str = ".") -> List[dict]:
    rows, _torn = read_with_torn(root)
    return rows


def read_with_torn(root: str = ".") -> Tuple[List[dict], int]:
    """Every parseable row, and the count of lines that did not parse — a
    torn trailing line from a concurrent append is a count, not a crash
    (CL-61's lesson applied to this store's own reader)."""
    p = path(root)
    if not os.path.exists(p):
        return [], 0
    rows: List[dict] = []
    torn = 0
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                torn += 1
    return rows, torn


@dataclass
class AlertState:
    """The folded state of one dedup key."""
    key: str
    tier: str
    source_id: Optional[str] = None
    first_at: Optional[float] = None
    last_sent_at: Optional[float] = None
    sends: int = 0            # sent + repeat + escalated rows that succeeded
    repeats: int = 0          # repeat rows (P1 allows exactly one)
    escalated: bool = False
    acked_at: Optional[float] = None
    muted_until: Optional[float] = None
    resolved_at: Optional[float] = None
    last_result: Optional[str] = None
    failures_since_ok: int = 0
    body_sha: Optional[str] = None
    deferred_days: List[str] = field(default_factory=list)
    baseline: bool = False
    unobserved_days: List[str] = field(default_factory=list)   # F285 / CL-1226

    @property
    def open(self) -> bool:
        """Open = sent at least once, not acknowledged, not resolved."""
        return self.sends > 0 and self.acked_at is None and self.resolved_at is None

    def muted(self, now: float) -> bool:
        return self.muted_until is not None and now < self.muted_until


def fold(rows: Iterable[dict]) -> Dict[str, AlertState]:
    """Rows in ledger order -> state per key. A `sent` row AFTER an ack or a
    resolution is a NEW occurrence: it re-opens the key (the ack and the
    resolution are cleared), because the same source id firing again is the
    same fault back, not the old one still open."""
    out: Dict[str, AlertState] = {}
    for r in rows:
        k = str(r.get("key"))
        st = out.get(k)
        if st is None:
            st = AlertState(key=k, tier=str(r.get("tier")), source_id=r.get("source_id"))
            out[k] = st
        kind = r.get("kind")
        at = r.get("at")
        if st.first_at is None and kind in ("queued", "sent", "baseline"):
            st.first_at = at
        if kind in ("sent", "repeat", "escalated"):
            if st.resolved_at is not None or st.acked_at is not None:
                # a fresh occurrence of a settled key re-opens it
                st.resolved_at = None
                st.acked_at = None
                st.repeats = 0
                st.escalated = False
            st.last_sent_at = at
            st.sends += 1
            st.last_result = "ok"
            st.failures_since_ok = 0
            st.body_sha = r.get("body_sha") or st.body_sha
            if kind == "repeat":
                st.repeats += 1
            if kind == "escalated":
                st.escalated = True
        elif kind == "failed":
            st.last_result = str(r.get("result") or "failed")
            st.failures_since_ok += 1
        elif kind == "ack":
            st.acked_at = at
        elif kind == "mute":
            st.muted_until = r.get("muted_until")
        elif kind == "resolved":
            st.resolved_at = at
        elif kind == "deferred":
            d = str(r.get("day"))
            if d not in st.deferred_days:
                st.deferred_days.append(d)
        elif kind == "baseline":
            st.baseline = True
        elif kind == "unobserved":
            d = str(r.get("day"))
            if d not in st.unobserved_days:
                st.unobserved_days.append(d)
    return out


def standing_sent(rows: Iterable[dict], day: str) -> bool:
    return bool(rows_of_kind(rows, "standing", day))


def rows_of_kind(rows: Iterable[dict], kind: str, day: Optional[str] = None) -> List[dict]:
    return [r for r in rows if r.get("kind") == kind and (day is None or r.get("day") == day)]


def digest_sent(rows: Iterable[dict], day: str) -> bool:
    return bool(rows_of_kind(rows, "digest", day))


def activity_sent(rows: Iterable[dict], day: str) -> bool:
    return bool(rows_of_kind(rows, "activity", day))


def last_ok_send_at(rows: Iterable[dict]) -> Optional[float]:
    best: Optional[float] = None
    for r in rows:
        if r.get("kind") in ("sent", "repeat", "escalated", "digest", "activity"):
            at = r.get("at")
            if at is not None and (best is None or at > best):
                best = at
    return best


def first_failure_since_ok(rows: Iterable[dict]) -> Optional[float]:
    """The epoch of the first `failed` row after the last successful send,
    or None when the newest result is a success. The dead-pipe clock."""
    first: Optional[float] = None
    for r in rows:
        kind = r.get("kind")
        if kind in ("sent", "repeat", "escalated", "digest", "activity"):
            first = None
        elif kind == "failed" and first is None:
            first = r.get("at")
    return first
