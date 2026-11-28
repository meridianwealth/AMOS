"""What did the vendor say LAST time we asked, and may we ask again yet?

F14 / CL-66 (2026-10-19). THE GAP, NAMED BEFORE BUILDING (R3)
================================================================
**What is missing:** memory between sweeps. The creation loop catches every
fetch exception as one exception, records it, and asks the same
(instrument, interval) again on the next sweep whatever the vendor said.
`response_taxonomy` (REFUSAL / THROTTLE / QUOTA / FAULT) existed and was read
only by the health SLO, never by the path that decides whether to ask.

**What the system did in its absence** (`data/loop_state/bg_progress.jsonl`,
measured 2026-10-19): 107,151 of 342,254 rows carry a fetch exception; 3,015
(cell, error) pairs repeat ten or more times, the worst 209 times; 1,426 keys
were refused and only 4 of them ever answered later (one new listing with 3
bars). EODHD's own limits page says *"Failed lookups are charged"*.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
* It decides per BUCKET, not per exception class: a refusal is parked, a
  throttle and a spent quota pause the whole VENDOR (both vendors limit by IP
  or plan, not by symbol), a fault backs off on its own key and feeds a
  per-vendor breaker.
* **Refusals never trip the breaker.** The vendor is sharded by symbol, so a
  breaker that counted refusals would turn 78,000 per-symbol answers into a
  whole-vendor outage (Brooker 2022, *"Circuit breakers are designed to turn
  partial failures into complete failures"*).
* A deferral is NOT a failure and writes no failure: the cell is asked again
  when its time comes. Nothing is thinned silently — every park and every
  deferral reason is a field.

THE POLICY, EACH NUMBER WITH ITS BASIS (R1)
=============================================
``PARK_DAYS = 28`` — a REFUSAL is re-asked after four weeks. RFC 9110
§15.5.5 (A): a 404 *"does not indicate whether this lack of representation is
temporary or permanent"*, so never forever. Chosen a priori at 28 and checked
against data: of 1,426 refused keys 4 answered later, all a new listing that
needs 504 days of history before any cell could use it.

``FAULT_BASE_S = 3600``, ``FAULT_CAP_S = 7 days`` — capped exponential
backoff with FULL jitter (Brooker 2015, B: *"The no-jitter exponential backoff
approach is the clear loser"*). The base is one hour because a sweep takes
hours; the cap is a week. Both chosen a priori.

``BREAKER_K = 5`` consecutive FAULTs on one vendor open the breaker for
``BREAKER_COOL_S`` (30 minutes, doubling per reopening, capped at 6 hours);
one probe is allowed half-open. Chosen a priori (CL-66's own row states k=5).

``RETRY_RATIO = 0.10`` of a run's asks may be re-asks of a key that failed
before, floored at ``RETRY_FLOOR = 10``. Google SRE ch. 21 (B): *"A request
will only be retried as long as this ratio is below 10%"*. Its basis there is
a server fleet under overload; here it is chosen a priori as a cap on wasted
quota, which is what a single serial client has to protect.

QUOTA waits until the next 00:00 UTC — EODHD's limits page (B, vendor):
*"Wait for midnight GMT"*. THROTTLE honours Retry-After, seconds or
HTTP-date (RFC 9110 §10.2.3, A), else falls to the fault backoff.

DETERMINISM
===========
No clock is read here: every decision takes `now` from the caller, which is
the loop's ORCHESTRATION moment (when to ask the vendor), never a decision
input of any trial. The jitter is a hash of (key, attempt) — reproducible,
never `random`.
"""

from __future__ import annotations

import email.utils
import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, Mapping, Optional

from adaptive_apex.data_vendors import response_taxonomy as T
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

STORE = os.path.join("data", "loop_state", "fetch_memory.jsonl")

PARK_DAYS = 28
FAULT_BASE_S = 3600.0
FAULT_CAP_S = 7 * 86400.0
BREAKER_K = 5
BREAKER_COOL_S = 1800.0
BREAKER_COOL_CAP_S = 6 * 3600.0
RETRY_RATIO = 0.10
RETRY_FLOOR = 10

ASK = "ASK"
PROBE = "PROBE"                  # the breaker's single half-open ask
DEFER = "DEFER"

#: Phrases that mean "the vendor answered and the answer is: nothing here".
#: Each is a shape this estate has MEASURED on the creation loop's record;
#: none carries an HTTP status, which is why the taxonomy alone called them
#: FAULT. Matched on the recorded detail, case-insensitively.
REFUSAL_PHRASES = (
    "ticker not found",          # EODHD 404 body, measured 2026-10-19
    "served no",                 # IntradayUnavailable: no bars at this interval
    "returned nothing",          # MarketDataMisuse: the vendor returned nothing
    "may not be listed",         # Binance: no bars from the public source
)
#: Shapes that are the link's fault, not the vendor's answer.
FAULT_TYPES = ("URLError", "TimeoutError", "RemoteDisconnected",
               "VendorTimeoutError", "VendorConnectionDroppedError",
               "ConnectionResetError", "IncompleteRead")


def _iso(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat()


def _parse(t) -> Optional[datetime]:
    if not t:
        return None
    try:
        v = datetime.fromisoformat(str(t))
    except ValueError:
        return None
    return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


def _jitter(key: str, attempt: int) -> float:
    """A uniform in [0, 1), fixed by (key, attempt). Full jitter without an
    unseeded generator: the same history gives the same schedule."""
    h = hashlib.sha256(f"{key}|{attempt}".encode("utf-8")).hexdigest()
    return int(h[:13], 16) / float(16 ** 13)


def fault_delay_s(key: str, attempt: int) -> float:
    """Full jitter: uniform in [0, min(cap, base * 2^(attempt-1))].

    Floored at a tenth of the base so a fault is never re-asked inside the
    same minute it failed (a jitter draw of 0 would otherwise mean 'now')."""
    span = min(FAULT_CAP_S, FAULT_BASE_S * (2 ** max(0, attempt - 1)))
    return max(FAULT_BASE_S / 10.0, span * _jitter(key, attempt))


def retry_after_s(value, now: datetime) -> Optional[float]:
    """Retry-After as seconds from `now`: delta-seconds or an HTTP-date
    (RFC 9110 §10.2.3). None when absent or unreadable."""
    if value in (None, ""):
        return None
    text = str(value).strip()
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return max(0.0, (when - now).total_seconds())


def next_utc_midnight(now: datetime) -> datetime:
    d = (now.astimezone(timezone.utc) + timedelta(days=1)).date()
    return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)


def bucket_for(refusal: Optional[Mapping], *, exc_type: str = "",
               detail: str = "") -> T.Classification:
    """One failure to one bucket — the taxonomy's answer first, then the
    measured no-status shapes.

    The taxonomy is asked on the refusal row's own fields (vendor, status,
    body code), so a 404, a -1121 or a 402 is decided where `HC-DQ-1` decides
    it. Only a row the taxonomy files as FAULT for want of a status is read
    further: a recorded phrase that means 'nothing here' is a REFUSAL, and
    everything else stays FAULT — the taxonomy's own loud default."""
    row = dict(refusal or {})
    text = f"{exc_type} {detail} {row.get('detail') or ''}".lower()

    class _R:
        pass
    r = _R()
    for k in ("vendor", "http_status", "body_code", "retry_after"):
        setattr(r, k, row.get(k))
    c = T.classify(r)
    if c.bucket != T.FAULT:
        return c
    if row.get("http_status") is None:
        for phrase in REFUSAL_PHRASES:
            if phrase in text:
                return T.Classification(
                    bucket=T.REFUSAL,
                    reason=f"{row.get('vendor') or 'vendor'} answered with "
                           f"nothing for this key ({phrase!r}); a correct no, "
                           "not a fault")
    return c


@dataclass
class KeyState:
    bucket: str
    failures: int
    first_failed: str
    last_failed: str
    next_ask: str
    reason: str


@dataclass
class VendorState:
    consecutive_faults: int = 0
    open_until: Optional[str] = None
    cool_s: float = BREAKER_COOL_S
    throttled_until: Optional[str] = None
    quota_until: Optional[str] = None


@dataclass(frozen=True)
class Decision:
    verdict: str                  # ASK, PROBE or DEFER
    reason: str
    until: Optional[str] = None
    retry: bool = False           # a re-ask of a key that failed before

    @property
    def ask(self) -> bool:
        return self.verdict in (ASK, PROBE)


class FetchMemory:
    """The memory, folded from its own append-only store.

    One row per FAILURE and one per SUCCESS of a key that had failed; a key
    that never failed writes nothing, so the store grows with the problems,
    not with the sweep."""

    def __init__(self, path: Optional[str] = STORE, *, root: str = "."):
        self.path = os.path.join(root, path) if path else None
        self.keys: Dict[str, KeyState] = {}
        self.vendors: Dict[str, VendorState] = {}
        self.asks = 0
        self.retries = 0
        self.deferred: Dict[str, int] = {}
        self._probing: set = set()
        if self.path and os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                for line in _jsonl_rows.lines(fh):
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        self._apply(json.loads(line))
                    except (ValueError, KeyError, TypeError):
                        continue

    # -- folding ---------------------------------------------------------
    def _apply(self, row: Mapping) -> None:
        vendor = str(row.get("vendor") or "")
        vs = self.vendors.setdefault(vendor, VendorState())
        for k in ("consecutive_faults", "open_until", "cool_s",
                  "throttled_until", "quota_until"):
            if k in (row.get("vendor_state") or {}):
                setattr(vs, k, row["vendor_state"][k])
        if row.get("event") == "ok":
            self.keys.pop(row["key"], None)
        elif row.get("event") == "fail":
            self.keys[row["key"]] = KeyState(
                bucket=row["bucket"], failures=int(row["failures"]),
                first_failed=row["first_failed"], last_failed=row["t"],
                next_ask=row["next_ask"], reason=row.get("reason", ""))

    def _write(self, row: dict) -> None:
        self._apply(row)
        if not self.path:
            return
        try:
            from adaptive_apex.governance.locked_append import append_line
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            append_line(self.path, json.dumps(row, ensure_ascii=False))
        except Exception:                               # noqa: BLE001
            pass       # a record failure never stops a fetch; the fold above held

    # -- the decision ----------------------------------------------------
    def decide(self, key: str, *, vendor: str, now: datetime) -> Decision:
        vs = self.vendors.setdefault(vendor, VendorState())
        for label, until in (("quota spent", vs.quota_until),
                             ("throttled", vs.throttled_until)):
            u = _parse(until)
            if u is not None and now < u:
                return self._defer(vendor, f"{vendor} {label} until {until}",
                                   until)
        probe = False
        u = _parse(vs.open_until)
        if u is not None:
            if now < u:
                return self._defer(vendor, f"{vendor} breaker OPEN until "
                                           f"{vs.open_until}", vs.open_until)
            if vendor in self._probing:
                return self._defer(vendor, f"{vendor} breaker HALF-OPEN: one "
                                           "probe already in flight", None)
            probe = True
        ks = self.keys.get(key)
        retry = ks is not None
        if ks is not None:
            na = _parse(ks.next_ask)
            if na is not None and now < na:
                return self._defer(vendor, f"{ks.bucket}: {ks.reason[:80]}; "
                                           f"next ask {ks.next_ask}",
                                   ks.next_ask)
            allowance = max(RETRY_FLOOR, RETRY_RATIO * max(1, self.asks))
            if self.retries + 1 > allowance:
                return self._defer(vendor, f"retry budget: {self.retries} "
                                           f"re-asks of {self.asks} asks "
                                           f"(allowance {allowance:.0f})", None)
        self.asks += 1
        if retry:
            self.retries += 1
        if probe:
            self._probing.add(vendor)
            return Decision(PROBE, f"{vendor} breaker half-open probe",
                            retry=retry)
        return Decision(ASK, "no memory against this key" if not retry
                        else f"re-ask after {ks.bucket}", retry=retry)

    def _defer(self, vendor: str, reason: str, until) -> Decision:
        self.deferred[vendor] = self.deferred.get(vendor, 0) + 1
        return Decision(DEFER, reason, until)

    # -- recording -------------------------------------------------------
    def record_success(self, key: str, *, vendor: str, now: datetime) -> None:
        vs = self.vendors.setdefault(vendor, VendorState())
        self._probing.discard(vendor)
        was_open = vs.open_until is not None or vs.consecutive_faults
        if key not in self.keys and not was_open:
            return                                   # nothing to forget
        vs.consecutive_faults, vs.open_until = 0, None
        vs.cool_s = BREAKER_COOL_S
        self._write({"t": _iso(now), "event": "ok", "key": key,
                     "vendor": vendor, "vendor_state": vs.__dict__.copy()})

    def record_failure(self, key: str, *, vendor: str, now: datetime,
                       refusal: Optional[Mapping] = None, exc_type: str = "",
                       detail: str = "") -> KeyState:
        c = bucket_for(refusal, exc_type=exc_type, detail=detail)
        vs = self.vendors.setdefault(vendor, VendorState())
        was_probe = vendor in self._probing
        self._probing.discard(vendor)
        prior = self.keys.get(key)
        n = (prior.failures + 1) if prior else 1
        first = prior.first_failed if prior else _iso(now)
        if c.bucket == T.REFUSAL:
            nxt = now + timedelta(days=PARK_DAYS)
        elif c.bucket == T.QUOTA:
            nxt = next_utc_midnight(now)
            vs.quota_until = _iso(nxt)
        elif c.bucket == T.THROTTLE:
            ra = retry_after_s((refusal or {}).get("retry_after"), now)
            wait = ra if ra is not None else fault_delay_s(key, n)
            nxt = now + timedelta(seconds=wait)
            vs.throttled_until = _iso(nxt)
        else:                                        # FAULT
            nxt = now + timedelta(seconds=fault_delay_s(key, n))
            vs.consecutive_faults += 1
            if was_probe or vs.consecutive_faults >= BREAKER_K:
                if was_probe:
                    vs.cool_s = min(BREAKER_COOL_CAP_S, vs.cool_s * 2)
                vs.open_until = _iso(now + timedelta(seconds=vs.cool_s))
        row = {"t": _iso(now), "event": "fail", "key": key, "vendor": vendor,
               "bucket": c.bucket, "reason": c.reason[:200],
               "failures": n, "first_failed": first, "next_ask": _iso(nxt),
               "exc_type": exc_type, "detail": str(detail)[:160],
               "vendor_state": vs.__dict__.copy()}
        self._write(row)
        return self.keys[key]

    # -- reading ---------------------------------------------------------
    def summary(self) -> dict:
        by = {}
        for ks in self.keys.values():
            by[ks.bucket] = by.get(ks.bucket, 0) + 1
        return {"keys_remembered": len(self.keys), "by_bucket": by,
                "asks_this_run": self.asks, "retries_this_run": self.retries,
                "deferred_this_run": dict(self.deferred),
                "vendors": {v: s.__dict__.copy()
                            for v, s in self.vendors.items()}}

    def line(self) -> str:
        s = self.summary()
        return (f"FETCH MEMORY (CL-66): {s['keys_remembered']} key(s) "
                f"remembered {s['by_bucket']}; this run {s['asks_this_run']} "
                f"ask(s), {s['retries_this_run']} re-ask(s), deferred "
                f"{s['deferred_this_run']}")


_SHARED: Dict[str, FetchMemory] = {}


def shared(root: str = ".") -> FetchMemory:
    """One memory per process per root — the creation loop's. Folded from
    the store once, then kept current by its own writes."""
    key = os.path.abspath(root)
    if key not in _SHARED:
        _SHARED[key] = FetchMemory(STORE, root=root)
    return _SHARED[key]


def cache_answers(spec: Mapping, interval: str) -> bool:
    """Would `market_data.get_bars(spec, interval=...)` be served from the
    cache WITHOUT asking the vendor? A deferred key with a cache keeps its
    cell: memory decides when to ask the VENDOR, never whether to use the
    data already held."""
    from adaptive_apex.data_vendors import market_data as md
    symbol = (spec.get("symbol") or "").strip()
    if not symbol:
        return False
    if interval in ("1d", "daily"):
        safe = symbol.replace("/", "-").replace(".", "_")
        return (md.CACHE / f"{safe}_daily.csv").exists()
    return md.cache_path(symbol, interval).exists()


def orchestration_now() -> datetime:
    """The loop's I/O-boundary moment: WHEN to ask the vendor. Read where the
    vendor is called, never inside a trial's decision path — the same
    posture `market_data._observed_now` declares."""
    return datetime.now(timezone.utc)
