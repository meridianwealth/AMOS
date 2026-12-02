"""Does the IBKR account serve a US quote REALTIME on the API yet? (F85 / CL-286)

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
Ledger addendum 1045 (R-CL286-1, RULED) waits on *"the account reports the
entitlement"*, and nothing in the estate asked the account. The only reader
of IBKR field 6509 (the quote's grade) was `scripts/ibkr_quote_spread.py`,
run by hand. Measured on the session record: the gateway read AUTHENTICATED
through the whole US regular session of 2026-11-30 and no US quote was read,
so the trigger could have fired that day with nobody seeing it.
`research/R-CL286-entitlement-reader.md` is the note.

WHAT THIS IS
------------
* `maybe_probe` — called by the fill-capture loop after its session poll.
  While the session reads AUTHENTICATED and the US venue's registered
  calendar reads the probe symbol in session (`spread_estimate.quote_session`,
  the counting rule's own session half), at most once per US trading day,
  it takes up to `PROBE_CALLS` market-data snapshots of `PROBE_SYMBOL` and
  records the FIRST letter of field 6509 as a verdict. Read only: the
  snapshot endpoint and `/iserver/accounts`, which IBKR's docs say must be
  called before a snapshot. Never an order, a login or a re-authentication.
  Never raises.
* its OWN record, `RECORD_REL`. **Never the sampler's store:** a
  three-snapshot probe is not a measured spread, and
  `execution/quote_coverage.measured_spreads` (the T2 gate's (h)) reads
  only the sampler's store. A test pins that it never reads this one.
* `state` — what the record says: the first REALTIME read, the newest
  verdict, and a LAPSE (a non-realtime read after a realtime one).
  `alerts/rules.py` `ibkr_entitlement` raises the arrival once and a lapse
  once.

VERDICTS (IBKR Web API docs, field 6509, first letter; SNIPPET-ONLY, the
pages answer 403): R realtime, D delayed, Z or Y frozen, N not subscribed.
`NO_ANSWER` when no call carried a grade (the pre-flight's empty answer, or
a closed book), `REFUSED` when a call failed. Those two are retried on a
later cycle, up to `MAX_ATTEMPTS_PER_DAY`; the four venue verdicts settle
the day.

PROVENANCE (R1)
---------------
* `PROBE_SYMBOL` SPY.US, `PROBE_CONID` 756733 — derived from data: the
  sampler's own store resolved SPY.US to conid 756733 by secdef search
  (STK, ARCA) on 2026-10-20. SPY because it is the most liquid US name the
  account has read, so a missing grade is never a thin book.
* `PROBE_CALLS` 3 and `PROBE_SPACING_S` 2.0 — chosen a priori: IBKR's docs
  say the first snapshot of a conid delivers nothing and the endpoint must
  be hit at least twice; one more call is margin, and 2 s is the order of
  the sampler's own spacing without holding the loop.
* `MAX_ATTEMPTS_PER_DAY` 3 — chosen a priori: three capture cycles (hourly)
  of an unanswered probe, then the day is left to the next.
None of these sits in a decision path: no cost, gate or size reads them.
"""
from __future__ import annotations

import json
import time as _time
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from adaptive_apex.governance import jsonl_rows as _jsonl_rows
from adaptive_apex.governance.locked_append import open_append

RECORD_REL = "data/health/us_entitlement_probe.jsonl"
PROBE_SYMBOL = "SPY.US"
PROBE_CONID = "756733"
PROBE_CALLS = 3
PROBE_SPACING_S = 2.0
MAX_ATTEMPTS_PER_DAY = 3
FIELDS = "31,84,86,6509"
AUTHENTICATED = "AUTHENTICATED"   # connectors/ibkr_session.py's word

REALTIME, DELAYED, FROZEN, NOT_SUBSCRIBED = "REALTIME", "DELAYED", "FROZEN", "NOT_SUBSCRIBED"
NO_ANSWER, REFUSED = "NO_ANSWER", "REFUSED"
SETTLED = (REALTIME, DELAYED, FROZEN, NOT_SUBSCRIBED)
LETTERS = {"R": REALTIME, "D": DELAYED, "Z": FROZEN, "Y": FROZEN, "N": NOT_SUBSCRIBED}

#: The ruling this record serves; a realtime read is what its clause (ii) waits on.
RULING = "ledger addendum 1045 (R-CL286-1)"


def verdict_of(grade: str) -> str:
    """The verdict from one 6509 value: its FIRST letter, as the sampler reads
    it. An absent grade is NO_ANSWER, never realtime; an unknown letter is
    NO_ANSWER with the raw value kept on the row."""
    g = str(grade or "")
    return LETTERS.get(g[:1], NO_ANSWER)


def _sampler_stamp(observed_at: str) -> str:
    return str(observed_at).replace("T", " ").rstrip("Z")


def us_session_open(observed_at: str, *, calendar=None) -> bool:
    """Whether the probe symbol's venue is in session at `observed_at` (UTC,
    `%Y-%m-%dT%H:%M:%SZ`), by the registered calendar. Pure: no clock."""
    from adaptive_apex.execution.spread_estimate import quote_session
    try:
        return quote_session(PROBE_SYMBOL, "R", _sampler_stamp(observed_at),
                             calendar=calendar).in_session
    except Exception:
        return False


def read_rows(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def due(rows: Sequence[Mapping], *, observed_at: str, session_state: str,
        calendar=None) -> bool:
    """A probe is due when the session reads AUTHENTICATED, the venue is in
    session, the day has no SETTLED verdict yet and fewer than
    `MAX_ATTEMPTS_PER_DAY` attempts."""
    if session_state != AUTHENTICATED:
        return False
    if not us_session_open(observed_at, calendar=calendar):
        return False
    day = str(observed_at)[:10]
    today = [r for r in rows if str(r.get("observed_at", ""))[:10] == day]
    if any(r.get("verdict") in SETTLED for r in today):
        return False
    return len(today) < MAX_ATTEMPTS_PER_DAY


def probe(http, base: str, *, observed_at: str, sleep: Callable[[float], Any] = _time.sleep,
          timeout: float = 10.0) -> dict:
    """Up to `PROBE_CALLS` snapshots of the probe conid; the first call that
    carries a grade decides. Never raises: a failure is a REFUSED row."""
    row: Dict[str, Any] = {"observed_at": observed_at, "symbol": PROBE_SYMBOL,
                           "conid": PROBE_CONID, "grade": "", "calls": 0,
                           "two_sided": False, "verdict": NO_ANSWER, "error": None,
                           "ruling": RULING}
    try:
        http.get(f"{base}/v1/api/iserver/accounts", timeout=timeout)
        for i in range(PROBE_CALLS):
            if i:
                sleep(PROBE_SPACING_S)
            r = http.get(f"{base}/v1/api/iserver/marketdata/snapshot",
                         params={"conids": PROBE_CONID, "fields": FIELDS}, timeout=timeout)
            row["calls"] = i + 1
            r.raise_for_status()
            payload = r.json()
            q = payload[0] if isinstance(payload, list) and payload else {}
            if not isinstance(q, dict):
                continue
            grade = str(q.get("6509") or "")
            if grade:
                row["grade"] = grade
                row["verdict"] = verdict_of(grade)
                row["two_sided"] = bool(q.get("84")) and bool(q.get("86"))
                break
    except Exception as exc:
        row["verdict"] = REFUSED
        row["error"] = type(exc).__name__
    return row


def append(path, row: Mapping) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(row), ensure_ascii=False) + "\n")
        fh.flush()


def maybe_probe(http, base: str, path, *, observed_at: str, session_state: str,
                sleep: Callable[[float], Any] = _time.sleep, calendar=None) -> Optional[dict]:
    """Probe and record when `due`; the row written, or None. Never raises:
    the probe is not the venue, and the capture loop outlives it."""
    try:
        if not due(read_rows(path), observed_at=observed_at,
                   session_state=session_state, calendar=calendar):
            return None
        row = probe(http, base, observed_at=observed_at, sleep=sleep)
        append(path, row)
        return row
    except Exception:
        return None


def state(rows: Sequence[Mapping]) -> dict:
    """What the record says. `first_realtime`: the first REALTIME read.
    `lapsed_at`: the first SETTLED non-realtime read after the newest
    realtime one, if any. `newest`: the newest row."""
    settled = [r for r in rows if r.get("verdict") in SETTLED]
    first_rt = next((r for r in settled if r.get("verdict") == REALTIME), None)
    last_rt_i = max((i for i, r in enumerate(settled) if r.get("verdict") == REALTIME), default=None)
    lapsed = None
    if last_rt_i is not None:
        lapsed = next((r for r in settled[last_rt_i + 1:] if r.get("verdict") != REALTIME), None)
    return {"first_realtime": (first_rt or {}).get("observed_at"),
            "lapsed_at": (lapsed or {}).get("observed_at"),
            "lapsed_verdict": (lapsed or {}).get("verdict"),
            "newest": dict(rows[-1]) if rows else None,
            "n": len(rows)}
