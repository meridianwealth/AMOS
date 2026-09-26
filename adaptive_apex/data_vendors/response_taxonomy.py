r"""What KIND of no was that? Four buckets, keyed on the whole triple.

`HC-DQ-1`. The pin: **"REFUSAL (Binance 400/-1121; Kraken 200+error;
Binance 200+[]) is NEVER a ticket; THROTTLE honours Retry-After; QUOTA is a
resource reading; FAULT tickets."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing classifies a vendor's refusal. `HC-DQ-0`
(addendum 418) made the discriminator persist — `(vendor, http_status,
body_code)` as fields — and deliberately stopped there: *"a field that has
been thrown away cannot be classified later, which is why this is the
prerequisite; but classifying here would build HC-DQ-1 inside HC-DQ-0 and
leave neither reviewable."*

**What the system does today in its absence:** every refusal is the same
refusal. 28,494 of them, indistinguishable, so *"the symbol is not listed"*
and *"the vendor is down"* produce identical rows and neither can be acted
on differently.

WHY THE KEY IS THE TRIPLE AND NEVER THE STATUS CLASS
======================================================
Measured, and this is the whole reason the row exists: **Kraken returns
HTTP 200 with `{"error":["EQuery:Unknown asset pair"]}`.** It does not use
HTTP status as a fault channel at all, so a status-code gate is
structurally blind to every Kraken fault. Binance adds a third shape — HTTP
200, well-formed, empty list. **Two of the three measured refusal shapes
carry status 200**, and a classifier keyed on status class would call them
successes.

THE FOUR BUCKETS, AND WHAT EACH ONE IS FOR
============================================
      REFUSAL   the vendor answered correctly and the answer is no: this
                symbol, at this interval, does not exist there. **NEVER a
                ticket.** There is nothing to fix, and 287 unlisted crypto
                symbols filing 287 tickets is the alert-fatigue failure
                Google's SRE Workbook prices as receiving alerts while
                still meeting the SLO
      THROTTLE  we asked too fast. Honours Retry-After when the vendor
                sends one, and is a SCHEDULING fact rather than a defect —
                treating it as permanent unavailability is precisely the
                hazard addendum 383 caught, where a rate limit would have
                blacklisted 287 instruments
      QUOTA     the budget is spent. A RESOURCE READING, not a fault: the
                system is working exactly as bought
      FAULT     none of the above, including everything unrecognised.
                **Tickets.** An unclassifiable response is a FAULT rather
                than a silence, which is `HC-DQ-0`'s own rule carried
                forward

**FAULT IS THE DEFAULT AND THAT IS DELIBERATE.** A taxonomy whose unknown
bucket is benign hides every shape nobody anticipated; this one makes them
the loudest. The cost is stated: a new vendor's ordinary refusal will
ticket once, be recognised, and be added — which is a visible cost paid
once, against an invisible one paid forever.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

REFUSAL = "REFUSAL"
THROTTLE = "THROTTLE"
QUOTA = "QUOTA"
FAULT = "FAULT"

BUCKETS = (REFUSAL, THROTTLE, QUOTA, FAULT)

#: Buckets that never cut a work order. `HC-DQ-5`'s ruled default is that a
#: FAULT files and everything else reports.
NEVER_A_TICKET = (REFUSAL, THROTTLE, QUOTA)


@dataclass(frozen=True)
class Classification:
    bucket: str
    reason: str
    retry_after: Optional[str] = None   #: THROTTLE only, verbatim.

    @property
    def tickets(self) -> bool:
        return self.bucket not in NEVER_A_TICKET


#: DECLARED per vendor, keyed on the FULL triple. Every row here is a shape
#: this estate has MEASURED, and the addendum that measured it is named.
#:
#: `None` in a key position means "any". A more specific row wins, which
#: `classify` implements by trying exact before wildcard — so a vendor's
#: one-off code can never be swallowed by its own catch-all.
RULES: Dict[str, Tuple[Tuple[Optional[int], Optional[str], str, str], ...]] = {
    "binance": (
        # Measured 2026-09-25 (addendum 418): HTTP 400 with the vendor's
        # own -1121 in the body. "Invalid symbol" — a correct no.
        (400, "-1121", REFUSAL, "binance -1121: symbol not listed there"),
        # Measured: HTTP 200, well-formed body, empty list.
        (200, "EMPTY_LIST", REFUSAL,
         "binance 200 with an empty list: no bars at this interval"),
        (429, None, THROTTLE, "binance 429: asked too fast"),
        (418, None, THROTTLE, "binance 418: banned for rate abuse"),
    ),
    "kraken": (
        # Measured (addendum 404): HTTP 200 carrying the fault in the body.
        # THE REASON THE KEY IS THE TRIPLE.
        (200, "EQuery:Unknown asset pair", REFUSAL,
         "kraken 200 with EQuery:Unknown asset pair — kraken does not use "
         "HTTP status as a fault channel"),
        (200, "EGeneral:Invalid arguments", REFUSAL,
         "kraken 200 with EGeneral:Invalid arguments — measured on the "
         "interval=480 probe (addendum 403)"),
        (None, "EAPI:Rate limit exceeded", THROTTLE, "kraken rate limit"),
        (None, "EGeneral:Temporary lockout", THROTTLE, "kraken lockout"),
    ),
    "eodhd": (
        (404, None, REFUSAL, "eodhd 404: no such symbol"),
        (429, None, THROTTLE, "eodhd 429: asked too fast"),
        (402, None, QUOTA, "eodhd 402: the plan's allowance is spent"),
    ),
}


def classify(record) -> Classification:
    """One `RefusalRecord` to one bucket.

    **Unrecognised is FAULT, never REFUSAL.** Guessing that an unknown
    shape is a benign no is how a real outage reads as a missing symbol —
    and `HC-DQ-0` already established that a row which cannot be classified
    is a FAULT rather than a silence.
    """
    vendor = (getattr(record, "vendor", "") or "").lower()
    status = getattr(record, "http_status", None)
    code = getattr(record, "body_code", None)
    retry = getattr(record, "retry_after", None)

    for rule_status, rule_code, bucket, reason in RULES.get(vendor, ()):
        if rule_status is not None and rule_status != status:
            continue
        if rule_code is not None and rule_code != code:
            continue
        return Classification(
            bucket=bucket, reason=reason,
            retry_after=retry if bucket == THROTTLE else None)

    if status == 429:
        # A status every vendor uses the same way. Kept as a fallback
        # rather than a per-vendor row so a vendor with no rules at all
        # still gets its throttling right — the one case where the status
        # class IS the answer, and it is named as the exception it is.
        return Classification(
            bucket=THROTTLE, reason=f"{vendor or 'vendor'} 429 (generic "
                                    "rule: 429 is throttling everywhere)",
            retry_after=retry)

    return Classification(
        bucket=FAULT,
        reason=(f"unrecognised for {vendor or 'unknown vendor'}: "
                f"status={status!r} body_code={code!r}. FAULT is the "
                "default so an unanticipated shape is the loudest, not the "
                "quietest"))


def is_ticketable(record) -> bool:
    """`HC-DQ-5`'s ruled default: a FAULT files a work order, the rest
    report. Read from the bucket so the two cannot drift apart."""
    return classify(record).tickets


def taxonomy_line(counts: Dict[str, int]) -> str:
    """The report's own words, per bucket."""
    body = ", ".join(f"{b} {counts.get(b, 0)}" for b in BUCKETS)
    return (f"VENDOR RESPONSES (HC-DQ-1): {body}. Keyed on "
            "(vendor, http_status, body_code) — never status class alone, "
            "because two of the three measured refusal shapes arrive on a "
            "200. Only FAULT tickets.")
