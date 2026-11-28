r"""Survivorship is a JOIN, not a purchase and not a wait.

`CP-SURV-2` (register F05). The pin: **"a departed name's prices are
fetchable for the window it existed; a breadth build as of a past date
includes names that have since delisted, and their absence is a FAULT
rather than a silent narrowing."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing: the wire between two modules that each already work.**

  * eodhd serves delisted US tickers with exact termination dates.
    Measured 2026-09-24: `SIVB.US` 8,306 bars to 2023-03-09, `FRC.US` to
    2023-05-02, `ATVI.US` to 2023-10-13, `TWTR.US` to 2022-10-27.
  * `data_vendors/index_membership.py` reconstructs point-in-time S&P
    membership from a 409-row published change log, and **deliberately
    keeps departed names** — `members_on` exists precisely so a past date
    returns the roster of that date.

**Nothing connects them.** So `members_on("2023-01-01")` returns SIVB and
the breadth build then fetches prices for the names it can, gets nothing
for SIVB, and proceeds. **Every breadth build and every test sees
survivors only** — and the point-in-time roster that was built to prevent
exactly that is the thing being silently discarded.

**This is the fifth built-and-unwired instance this session** after
`CP-RECON`, `CP-SESSION`, the kill switch and `SizingStage`. The pattern
is not that the estate fails to build; it is that a mechanism with no
caller looks identical to a mechanism that works.

WHY ABSENCE MUST BE A FAULT AND NOT A NARROWING
=================================================
A breadth build that quietly drops the names it could not price produces a
*smaller and cleaner* universe, which is the most dangerous possible
failure: the output looks better. **The narrowing is invisible in the
result and visible only in the count**, so the count is asserted and a
shortfall raises.

The distinction the module draws, and it is the whole of the honesty here:

      SERVED        bars came back for the window the name existed
      NOT_FETCHED   the join did not ask — a wiring fault, ours
      VENDOR_GAP    the join asked and the vendor had nothing — a data
                    fault, theirs, and NOT the same thing
      OUT_OF_WINDOW the name had already departed before the window
                    opened. Not a fault at all, and the only benign one

THE FETCH IS A SEAM
=====================
This module joins; it does not call a vendor. The same posture as
`listing_reconciliation`, and for the same reason: the whole mechanism is
then testable against planted responses, and the four measured delistings
above can be replayed without a network.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

SERVED = "SERVED"
NOT_FETCHED = "NOT_FETCHED"
VENDOR_GAP = "VENDOR_GAP"
OUT_OF_WINDOW = "OUT_OF_WINDOW"

OUTCOMES = (SERVED, NOT_FETCHED, VENDOR_GAP, OUT_OF_WINDOW)

#: Outcomes that mean the breadth build is missing a member it should have.
FAULTS = (NOT_FETCHED, VENDOR_GAP)


class BreadthNarrowed(RuntimeError):
    """The roster asked for more names than the build priced."""


@dataclass(frozen=True)
class JoinResult:
    symbol: str
    outcome: str
    bars: int
    last_bar: Optional[str]
    reason: str

    @property
    def is_fault(self) -> bool:
        return self.outcome in FAULTS


def join(roster: Iterable[str], as_of: str,
         fetch: Callable[[str], Optional[dict]]) -> List[JoinResult]:
    """Price every member of a POINT-IN-TIME roster, departed ones included.

    `fetch` returns `{"bars": int, "last": iso}` or None. None means the
    vendor had nothing — a VENDOR_GAP, which is their fault and is NOT the
    same as not having asked.

    **A name whose last bar predates `as_of` is OUT_OF_WINDOW**, which is
    the one benign outcome: it had already gone before the window opened,
    so its absence from the build is correct rather than a gap.
    """
    out: List[JoinResult] = []
    for symbol in sorted(set(roster)):
        try:
            served = fetch(symbol)
        except Exception as exc:
            out.append(JoinResult(
                symbol, NOT_FETCHED, 0, None,
                f"the join raised before the vendor answered: "
                f"{type(exc).__name__}: {exc}"))
            continue
        if served is None:
            out.append(JoinResult(
                symbol, VENDOR_GAP, 0, None,
                "the vendor was asked and had nothing — a data fault, not "
                "a wiring one"))
            continue
        bars = int(served.get("bars") or 0)
        last = served.get("last")
        if bars <= 0:
            out.append(JoinResult(
                symbol, VENDOR_GAP, 0, last,
                "the vendor answered with no bars"))
        elif last is not None and str(last) < as_of:
            out.append(JoinResult(
                symbol, OUT_OF_WINDOW, bars, str(last),
                f"last bar {last} predates the window opening {as_of}; it "
                "had already departed and its absence is correct"))
        else:
            out.append(JoinResult(symbol, SERVED, bars, last and str(last),
                                  "priced for the window it existed"))
    return out


def faults(results: Sequence[JoinResult]) -> List[JoinResult]:
    return [r for r in results if r.is_fault]


def assert_not_narrowed(roster: Iterable[str],
                        results: Sequence[JoinResult]) -> None:
    """**A silent narrowing is the most dangerous failure here.**

    A build that drops what it could not price produces a smaller and
    cleaner universe, and the output looks BETTER. The narrowing is
    invisible in the result and visible only in the count, so the count
    is what is checked.
    """
    asked = set(roster)
    answered = {r.symbol for r in results}
    missing = sorted(asked - answered)
    if missing:
        raise BreadthNarrowed(
            f"{len(missing)} roster member(s) never reached the join at "
            f"all: {missing[:8]}. A build that proceeds without them is "
            "narrower than the roster it claims to be built on")
    bad = faults(results)
    if bad:
        raise BreadthNarrowed(
            f"{len(bad)} of {len(asked)} roster member(s) could not be "
            f"priced: "
            + "; ".join(f"{r.symbol} {r.outcome}" for r in bad[:8])
            + ". Their absence is a FAULT, not a narrowing to proceed past")


def departed_members(historical: Iterable[str],
                     current: Iterable[str]) -> List[str]:
    """Names in the point-in-time roster that are not in today's.

    The set the whole row is about: these are exactly the names a
    survivor-only build silently loses.
    """
    return sorted(set(historical) - set(current))


def join_line(results: Sequence[JoinResult], departed: Sequence[str]) -> str:
    counts = {o: sum(1 for r in results if r.outcome == o) for o in OUTCOMES}
    body = ", ".join(f"{o} {counts[o]}" for o in OUTCOMES if counts[o])
    return (f"DELISTED JOIN (CP-SURV-2): {body} over {len(results)} roster "
            f"member(s), {len(departed)} of them departed since. "
            "Survivorship here is a JOIN, not a purchase and not a wait — "
            "and a member that cannot be priced is a FAULT, never a "
            "quieter universe.")
