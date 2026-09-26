r"""What exactly did the vendor refuse, and which vendor was it?

`HC-DQ-0`, the prerequisite for the whole data-quality chain. Its pin:
**"every refusal row carries `(vendor, http_status, body_code)`; a row that
cannot be classified is FAULT, never silently dropped."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** a refusal is recorded as a sentence. Nothing carries the
vendor, the status or the body code as FIELDS, so no gate can be computed
over them.

**What the system does today in its absence**, measured 2026-09-25 over
`data/loop_state/bg_progress.jsonl`:

      141,718   progress rows
       28,494   refusal rows (26,383 "no data", 2,111 "vendor-blocked")
       23,159   of those carry NO extractable HTTP status at all - 81%
            0   carry the vendor anywhere

The 2026-09-24 handler fix (`scripts/loop_background.py`, ledger addendum
383) stopped discarding the exception MESSAGE, so newer rows read
*"no data: HTTPError: HTTP Error 400: Bad Request"* instead of
*"no data: HTTPError"*. **That put the status into PROSE, which is progress
and is not a field.** Anything computing over it would be parsing English —
the language judgement `REG-35e`'s break-test refuted.

WHY `body_code` IS NOT OPTIONAL DECORATION
============================================
Addendum 404 measured it: **Kraken returns HTTP 200 with
`{"error":["EQuery:Unknown asset pair"]}`.** It does not use HTTP status as a
fault channel at all, so a status-only record is structurally blind to every
Kraken fault. Binance adds a third shape again — HTTP 200 with an empty list.
Three vendors, three places the refusal lives, and only one of them is the
status line.

THIS RECORDS. IT DOES NOT CLASSIFY.
=====================================
**The scope line matters and is drawn deliberately.** `HC-DQ-1` is the
per-vendor taxonomy — REFUSAL / THROTTLE / QUOTA / FAULT, keyed on
`(vendor, status, body_code)` — and it is a separate row. A field that has
been thrown away cannot be classified later, which is why this is the
prerequisite; but classifying here would build `HC-DQ-1` inside `HC-DQ-0`
and leave neither reviewable.

WHAT IT DOES THAT THE PIN DOES NOT REQUIRE
============================================
  1. **An unrecognised exception still produces a record**, with
     `classified=False` and the raw text kept. The pin says a row that
     cannot be classified is FAULT and never dropped; the mechanism makes
     "could not read this" a VALUE rather than a missing row, so the
     unknown shapes are countable instead of invisible.
  2. **The vendor comes from ONE declaration**, `market_data.vendor_for`,
     which the routing itself uses. A second copy of the routing rule in
     the loop would be R-002's shape, and it would drift the first time a
     vendor moved.
  3. **It reads the BODY, not only the status.** A status-only design never
     opens the response on a 200 and so can never see Kraken's fault at all.

BACKFILL IS IMPOSSIBLE AND SAYING SO IS PART OF THE BUILD
===========================================================
The 23,159 rows that kept only a class name cannot be repaired: the status
and body were never read, so there is nothing to recover them from. This
works FORWARD, which is the same honest floor `REG-36b` records for the done
index, and the register row says so in its own blocked-on field — *"this is
the backfill-impossible note."*
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from typing import Optional

#: A vendor's own error code, where the vendor puts one in the body.
#: Kraken: {"error":["EQuery:Unknown asset pair"]}. Binance: {"code":-1121}.
_KRAKEN_ERROR = re.compile(r'"error"\s*:\s*\[\s*"([^"]+)"')
_BINANCE_CODE = re.compile(r'"code"\s*:\s*(-?\d+)')

#: `HTTP Error 400: Bad Request` — the shape `urllib`'s HTTPError str() takes,
#: used ONLY as a fallback when the exception object itself is unavailable.
_STATUS_IN_TEXT = re.compile(r"HTTP Error (\d{3})\b")


@dataclass(frozen=True)
class RefusalRecord:
    """One refusal, as fields. The sentence is kept beside them, never instead.

    `classified` is False when the shape was not recognised. **That is a
    value, not an absence** — an unrecognised refusal is a FAULT to be
    counted, and dropping it would make the unknown shapes the invisible
    ones.
    """

    vendor: str
    http_status: Optional[int]
    body_code: Optional[str]
    symbol: str
    interval: str
    detail: str
    classified: bool
    #: The vendor's own Retry-After header, verbatim, when it sent one.
    #: `HC-DQ-1`'s pin is that THROTTLE *honours Retry-After* — which it
    #: cannot do if the header is dropped at the point the refusal is
    #: recorded. Added when the taxonomy was built and the gap showed:
    #: the classifier was reading a field no real record carried, so the
    #: clause would have been true in the tests and dead in production.
    retry_after: Optional[str] = None

    def as_row(self) -> dict:
        return asdict(self)


def body_code_of(body: str) -> Optional[str]:
    """A vendor's own error code from a response body, or None.

    Reads the two shapes the estate has measured. **A vendor that signals in
    the body and is not read here returns None, which is honest** — None
    means "no code found", and `classified` is what says whether the refusal
    was understood.
    """
    if not body:
        return None
    m = _KRAKEN_ERROR.search(body)
    if m:
        return m.group(1)
    m = _BINANCE_CODE.search(body)
    if m:
        return m.group(1)
    try:
        parsed = json.loads(body)
    except Exception:
        return None
    if isinstance(parsed, list) and not parsed:
        # Binance's third shape: HTTP 200, well-formed, empty. Not an error
        # code and not nothing — a distinguishable answer, named.
        return "EMPTY_LIST"
    return None


def refusal_from_exception(exc: BaseException, *, vendor: str, symbol: str,
                           interval: str) -> RefusalRecord:
    """A structured record from whatever the vendor raised.

    **It always returns a record.** The pin's second clause is that a row
    which cannot be classified is FAULT and never silently dropped, so an
    exception shape this does not recognise still produces a row — with
    `classified=False` and its text intact.
    """
    status: Optional[int] = None
    body = ""
    classified = False

    code = getattr(exc, "code", None)
    if isinstance(code, int):
        status, classified = code, True
    headers = getattr(exc, "headers", None)
    retry_after = None
    if headers is not None:
        try:
            retry_after = headers.get("Retry-After")
        except Exception:                                      # pragma: no cover
            retry_after = None
    read = getattr(exc, "read", None)
    if callable(read):
        try:
            raw = read()
            body = raw.decode("utf-8", "replace") if isinstance(
                raw, (bytes, bytearray)) else str(raw)
        except Exception:                                      # pragma: no cover
            body = ""

    text = f"{type(exc).__name__}: {exc}"
    if status is None:
        m = _STATUS_IN_TEXT.search(text)
        if m:
            status, classified = int(m.group(1)), True

    return RefusalRecord(
        vendor=vendor, http_status=status, body_code=body_code_of(body),
        symbol=symbol, interval=interval, detail=text[:200],
        classified=classified, retry_after=retry_after)


def refusal_from_response(body: str, *, vendor: str, symbol: str,
                          interval: str, http_status: int = 200,
                          detail: str = "") -> RefusalRecord:
    """A refusal a 200 carried in its BODY — the shape a status gate misses.

    Kraken's measured behaviour: HTTP 200 with
    `{"error":["EQuery:Unknown asset pair"]}`. Nothing raised, nothing
    failed, and the request did not succeed.
    """
    code = body_code_of(body)
    return RefusalRecord(
        vendor=vendor, http_status=http_status, body_code=code,
        symbol=symbol, interval=interval,
        detail=(detail or f"{vendor} returned {http_status} with "
                          f"body code {code!r}")[:200],
        classified=code is not None)
