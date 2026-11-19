"""Whether the IBKR gateway can actually be READ right now — typed, recorded,
and never inferred from an empty answer (F72 / CL-530).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
`ibkr_state_provider` answered every HTTP error with an empty list or a None
summary, so a gateway that was up but logged out (401 on every endpoint)
read as an account with no fills, no positions and no orders. The fill
capture recorded IBKR `OK` with `n_read 0` every hour and advanced the
venue's watermark over hours in which nothing was readable: measured on this
tree (`data/forward/fill_capture_runs.jsonl` against the gateway's own log),
495 OK rows since 2026-10-20 and the venue's trades endpoint answered 200 on
18 of the calls behind them. Nothing recorded the gateway's own word on its
session, and nothing told the owner it needed a login.

WHAT THIS IS
------------
* `NotAuthenticated` — a `VenueError` (READ) for 401/403, and `http_error`
  for every other status the provider used to swallow: 429 and 5xx TRANSIENT,
  any other 4xx UNCLASSIFIED (`execution/venue_errors.py`'s own vocabulary;
  nothing is retried here, the capture records and moves on).
* `classify` — the session state from `/iserver/auth/status`'s OWN fields:
  AUTHENTICATED only on `authenticated: true`; NOT_AUTHENTICATED on 401/403
  or `authenticated: false` (IBKR: a timed-out session can read
  `connected: true, authenticated: false`); GATEWAY_DOWN when nothing
  answered; UNREAD for any other answer. **A `/tickle` that returns 200 is
  never read as health**: on 2026-11-07 the gateway answered 2,007 tickles
  200 while the trades endpoint answered 500 for sixteen hours.
* the session record, `data/forward/ibkr_session.jsonl` — one row when the
  state CHANGES and at least one an hour (`BEAT_S`), so a reader can tell a
  quiet record from a dead loop; written by the fill-capture loop, read by
  the alert rule `alerts/rules.py` `ibkr_session`.

PROVENANCE (R1)
---------------
* `KEEPALIVE_S` = 60 s — IBKR's authentication FAQ: a brokerage session ends
  after about five minutes without a request and `/tickle` keeps it alive
  (vendor's own word, grade A for IBKR's behaviour, read through search: the
  pages answer 403 to a fetch); 60 s is `IBKRConfig.keepalive_interval_s`,
  the adapter's existing figure, so the estate carries one number for it.
* `BEAT_S` = 3,600 s — chosen a priori: the capture's own cycle, so the
  record is never quieter than the loop that writes it.
* `STALE_S` = 3 h — chosen a priori: three missed beats; past it the record
  says nothing about the gateway and the daemon alarm owns the silence.
* `UNREAD_PAGE_AFTER_S` = 3,600 s — chosen a priori: one capture cycle. A
  NOT_AUTHENTICATED or GATEWAY_DOWN state never ends without the owner's
  act, so it pages at once; an UNREAD state (a 5xx) can end by itself, and
  CL-540 measured what paging on a self-healing state costs.

THE GRAY CASE (READS_FAILING). A session word is the gateway describing
itself, and a component's own report can read healthy while its users fail
(Huang et al., HotOS 2017, "differential observability"). On 2026-11-07 the
gateway answered `/tickle` 200 for sixteen hours while every trades read
answered 500. `failing_reads` therefore reads what the READS did — the fill
capture's own run records — and the alert pages READS_FAILING when the
session says AUTHENTICATED but IBKR's trailing runs have failed for
`UNREAD_PAGE_AFTER_S`. Two independent observers, one of them the client.

DETERMINISM: no clock here. `observed_at` is threaded in by the loop, which
reads the clock once per poll at the I/O boundary (orchestration).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from adaptive_apex.execution.venue_errors import READ, VenueError
from adaptive_apex.runtime.order_rejection import RejectionClass
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

AUTHENTICATED = "AUTHENTICATED"
NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
GATEWAY_DOWN = "GATEWAY_DOWN"
UNREAD = "UNREAD"
STATES = (AUTHENTICATED, NOT_AUTHENTICATED, GATEWAY_DOWN, UNREAD)
#: Not a session state: the gateway SAYS authenticated and the reads fail.
READS_FAILING = "READS_FAILING"

SESSION_REL = "data/forward/ibkr_session.jsonl"
KEEPALIVE_S = 60
BEAT_S = 3600
STALE_S = 3 * 3600
UNREAD_PAGE_AFTER_S = 3600

AUTH_STATUS_PATH = "/v1/api/iserver/auth/status"
TICKLE_PATH = "/v1/api/tickle"


class NotAuthenticated(VenueError):
    """The gateway refused a read because its session is not authenticated."""


def http_error(status: int, endpoint: str) -> VenueError:
    """The typed refusal for a READ the gateway answered with `status` >= 400."""
    code = (f"HTTP {int(status)}",)
    if int(status) in (401, 403):
        return NotAuthenticated(venue="ibkr", operation=READ, codes=code,
                                rejection_class=RejectionClass.TRANSIENT, detail=endpoint)
    klass = (RejectionClass.TRANSIENT if int(status) == 429 or int(status) >= 500
             else RejectionClass.UNCLASSIFIED)
    return VenueError(venue="ibkr", operation=READ, codes=code, rejection_class=klass,
                      detail=endpoint)


def body_error(body: Any, endpoint: str) -> Optional[VenueError]:
    """A 200 whose body is IBKR's error object (`{"error": ...}`) is a failed
    read too. The error TEXT is never kept: a venue's text can echo a request."""
    if isinstance(body, Mapping) and body.get("error"):
        text = str(body.get("error")).lower()
        if "not authenticated" in text or "unauthor" in text:
            return NotAuthenticated(venue="ibkr", operation=READ, codes=("BODY error",),
                                    rejection_class=RejectionClass.TRANSIENT, detail=endpoint)
        return VenueError(venue="ibkr", operation=READ, codes=("BODY error",),
                          rejection_class=RejectionClass.UNCLASSIFIED, detail=endpoint)
    return None


@dataclass(frozen=True)
class SessionReading:
    observed_at: str
    state: str
    http_status: Optional[int] = None
    authenticated: Optional[bool] = None
    connected: Optional[bool] = None
    competing: Optional[bool] = None
    error: Optional[str] = None          # the exception TYPE only

    def as_record(self) -> dict:
        from adaptive_apex.governance.live_root import stamp_row
        return stamp_row(asdict(self))


def classify(status: Optional[int], body: Any, exc_type: Optional[str] = None) -> str:
    """The session state from one `/iserver/auth/status` answer. Pure."""
    if exc_type is not None or status is None:
        return GATEWAY_DOWN
    if int(status) in (401, 403):
        return NOT_AUTHENTICATED
    if int(status) != 200 or not isinstance(body, Mapping):
        return UNREAD
    auth = body.get("authenticated")
    if auth is True:
        return AUTHENTICATED
    if auth is False:
        return NOT_AUTHENTICATED
    return UNREAD


def _flag(body: Any, key: str) -> Optional[bool]:
    v = body.get(key) if isinstance(body, Mapping) else None
    return v if isinstance(v, bool) else None


def read_session(session, base: str, *, observed_at: str, timeout: float = 10.0) -> SessionReading:
    """One read of the gateway's own session word. Never raises."""
    try:
        r = session.post(base.rstrip("/") + AUTH_STATUS_PATH, timeout=timeout)
    except Exception as exc:                      # connection refused, timeout, TLS
        return SessionReading(observed_at, GATEWAY_DOWN, error=type(exc).__name__)
    try:
        body = r.json()
    except Exception:
        body = None
    status = int(r.status_code)
    return SessionReading(observed_at, classify(status, body), http_status=status,
                          authenticated=_flag(body, "authenticated"),
                          connected=_flag(body, "connected"),
                          competing=_flag(body, "competing"))


def tickle(session, base: str, *, timeout: float = 10.0) -> bool:
    """The documented keepalive. Its answer is NOT a health reading (see the
    module docstring); it returns only whether the call completed."""
    try:
        session.post(base.rstrip("/") + TICKLE_PATH, timeout=timeout)
        return True
    except Exception:
        return False


# ------------------------------------------------------------------ record

def _epoch(iso: str) -> float:
    return datetime.strptime(str(iso), "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc).timestamp()


def read_rows(path) -> list:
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


def should_record(prev: Optional[Mapping], reading: SessionReading, *, beat_s: int = BEAT_S) -> bool:
    if prev is None or prev.get("state") != reading.state:
        return True
    try:
        return _epoch(reading.observed_at) - _epoch(str(prev.get("observed_at"))) >= beat_s
    except (TypeError, ValueError):
        return True


def append(path, reading: SessionReading) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open_append(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(reading.as_record(), ensure_ascii=False) + "\n")
        fh.flush()


def note(path, reading: SessionReading, *, prev: Optional[Mapping] = None) -> bool:
    """Append `reading` when `should_record`; returns whether it wrote."""
    if prev is None:
        rows = read_rows(path)
        prev = rows[-1] if rows else None
    if should_record(prev, reading):
        append(path, reading)
        return True
    return False


def current(rows: Sequence[Mapping], *, now: float) -> Optional[dict]:
    """The state the record says NOW: the newest row's state, `since` = the
    first row of the trailing run of that state, `age_s` = how old the newest
    row is. None for an empty record."""
    rows = [r for r in rows if r.get("observed_at") and r.get("state") in STATES]
    if not rows:
        return None
    newest = rows[-1]
    since = newest["observed_at"]
    for r in reversed(rows):
        if r.get("state") != newest["state"]:
            break
        since = r["observed_at"]
    return {"state": newest["state"], "since": since, "observed_at": newest["observed_at"],
            "age_s": now - _epoch(newest["observed_at"]),
            "stood_s": now - _epoch(since), "http_status": newest.get("http_status")}


def failing_reads(runs: Sequence[Mapping], *, now: float) -> Optional[dict]:
    """The trailing streak of failed IBKR capture runs, when it has stood
    `UNREAD_PAGE_AFTER_S` and holds at least two runs; else None. Pure.
    A NO_CREDENTIALS row is not a read and is skipped."""
    ib = sorted((r for r in runs if str(r.get("venue", "")).lower() == "ibkr"
                 and r.get("captured_at") and r.get("status") in ("OK", "UNREACHABLE")),
                key=lambda r: str(r["captured_at"]))
    streak = []
    for r in reversed(ib):
        if r.get("status") != "UNREACHABLE":
            break
        streak.append(r)
    if len(streak) < 2:
        return None
    since = str(streak[-1]["captured_at"])
    if now - _epoch(since) < UNREAD_PAGE_AFTER_S:
        return None
    return {"since": since, "n": len(streak), "error": streak[0].get("error")}


def page_due(cur: Optional[Mapping]) -> bool:
    """Whether the record's current state is one the owner must be told of."""
    if cur is None or cur["age_s"] > STALE_S or cur["state"] == AUTHENTICATED:
        return False
    if cur["state"] == UNREAD:
        return cur["stood_s"] >= UNREAD_PAGE_AFTER_S
    return True
