r"""Is this symbol permanently unavailable, or did we just ask badly once?

`M14-32b` (register G01) — **THE GATE on the availability probe**. The pin:
**"a transient status never yields a permanent verdict."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the read. 28,780 intraday refusals sit in
`data/loop_state/bg_progress.jsonl` and nothing has classified them, so
the probe that would record *"never targeted again"* has no evidence base
and would be built blind.

**What the system does today in its absence:** a permanent verdict from a
transient failure would be *"the same one-way ratchet hazard caught on the
relook — it narrows the estate without a decision."*

WHAT THE READ FOUND, AND IT DECIDES THE ROW
=============================================
Measured 2026-09-26 over all 28,780 refusal rows:

      24,624   carry NO HTTP status at all — **86%**
      18,191   of those read exactly "no data: HTTPError", the exception
               CLASS NAME and nothing else (the pre-2026-09-24 handler)
       4,156   carry HTTP 400
           0   carry 429, 502, 503 or 504 — **not one transient status
               anywhere in the corpus**

**So the probe cannot be justified from this history — and NOT because the
history says "permanent".** It is because 86% of it says nothing at all.
Of the 14% that speak, every one is 400, which is permanent.

**AND ZERO 429s IS NOT EVIDENCE THAT THROTTLING NEVER HAPPENED.** The
18,191 class-name-only rows could contain every rate limit the estate ever
received; the two readings are indistinguishable from the data, exactly as
`CP-SURV-1`'s zero departures were. `verdict_basis` says which, because
reporting "no throttling observed" would be a claim the record cannot
support.

WHY UNKNOWN IS NOT PERMANENT
==============================
The whole gate is one refusal: **a row that does not carry a status yields
NO VERDICT.** Not permanent, not transient. A probe that treated silence as
permanence would blacklist 287 instruments on the strength of a handler
that threw the reason away — which is the defect `CP-VENDOR-2` exists to
undo, arriving from the other direction.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

PERMANENT = "PERMANENT"
TRANSIENT = "TRANSIENT"
NO_VERDICT = "NO_VERDICT"
VERDICTS = (PERMANENT, TRANSIENT, NO_VERDICT)

#: Statuses that mean the thing asked for does not exist there. A verdict
#: may be drawn from these.
PERMANENT_STATUSES = (400, 404, 410)

#: Statuses that mean we asked too fast or the vendor stumbled. **A
#: verdict may NEVER be drawn from these** — that is the pin.
TRANSIENT_STATUSES = (408, 429, 500, 502, 503, 504)

_STATUS_IN_TEXT = re.compile(r"HTTP Error (\d{3})\b")


@dataclass(frozen=True)
class Verdict:
    kind: str
    status: Optional[int]
    reason: str

    @property
    def may_blacklist(self) -> bool:
        """Whether a probe may record 'never target this again'."""
        return self.kind == PERMANENT


def status_of(outcome: str) -> Optional[int]:
    """The HTTP status a refusal row carries, or None.

    None is the common case — 86% of the corpus — and it is a VALUE. The
    2026-09-24 handler fix put the status into the message for rows after
    it; nothing can recover it for rows before, which is `HC-DQ-0`'s
    backfill-impossible note.
    """
    m = _STATUS_IN_TEXT.search(str(outcome or ""))
    return int(m.group(1)) if m else None


def verdict_for(status: Optional[int]) -> Verdict:
    """**The gate.** A transient status never yields a permanent verdict.

    And neither does an absent one. Silence is not permanence.
    """
    if status is None:
        return Verdict(
            NO_VERDICT, None,
            "no HTTP status on the row — the handler recorded only the "
            "exception class. Silence is NOT permanence: a probe that "
            "blacklisted on this would condemn an instrument on the "
            "strength of a discarded reason")
    if status in TRANSIENT_STATUSES:
        return Verdict(
            TRANSIENT, status,
            f"HTTP {status} is transient — we asked too fast or the vendor "
            "stumbled. A permanent verdict here is the one-way ratchet "
            "that narrows the estate without a decision")
    if status in PERMANENT_STATUSES:
        return Verdict(
            PERMANENT, status,
            f"HTTP {status}: the vendor does not have this at this "
            "interval. A verdict may be drawn")
    return Verdict(
        NO_VERDICT, status,
        f"HTTP {status} is in neither declared set — unclassified, so no "
        "verdict. Adding it to a set is a decision with a reason, not a "
        "default")


def read_corpus(outcomes: Iterable[str]) -> Dict[str, int]:
    """Classify a whole refusal corpus. Counts, never a rate."""
    counts = {k: 0 for k in VERDICTS}
    for outcome in outcomes:
        counts[verdict_for(status_of(outcome)).kind] += 1
    return counts


def verdict_basis(counts: Dict[str, int]) -> str:
    """**Whether the corpus can support a probe at all, and why not.**

    The honest part: an absence of transient statuses is reported as
    UNOBSERVABLE rather than as an absence, whenever most of the corpus
    carries no status. Reporting "no throttling observed" from a record
    that mostly records nothing is a claim the data cannot support.
    """
    total = sum(counts.values())
    if not total:
        return "no refusals read"
    silent = counts[NO_VERDICT]
    if silent * 2 > total:
        return (f"UNUSABLE AS A BASIS: {silent} of {total} rows carry no "
                f"status ({100 * silent // total}%). A probe built on this "
                "would be inferring permanence from a discarded reason. "
                "Zero transient statuses here means UNOBSERVED, never "
                "'throttling did not happen' — the silent rows could "
                "contain every rate limit the estate ever received.")
    return (f"usable: {counts[PERMANENT]} permanent, "
            f"{counts[TRANSIENT]} transient, {silent} without a status "
            f"of {total}")


def gate_line(counts: Dict[str, int]) -> str:
    total = sum(counts.values())
    body = ", ".join(f"{k} {counts[k]}" for k in VERDICTS if counts[k])
    return (f"AVAILABILITY GATE (M14-32b): {body} of {total} refusal(s). "
            + verdict_basis(counts))
