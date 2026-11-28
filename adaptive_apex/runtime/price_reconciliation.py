"""When the venue and the data feed disagree about a price.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex holds ONE price per instrument.
`venue_reported_price` and `feed_observed_price` exist only in the ported
record schema and nothing writes either, so the two sources cannot disagree —
not because they agree, but because Apex never asks them separately.

**What Apex does today in its absence:** whichever price arrived is the price.
A feed that has drifted from the venue produces signals computed on prices
nobody can trade at, and positions valued at a number the account does not
hold — and both are invisible, because there is nothing to compare against.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**THE VENUE WINS, ALWAYS, AND THAT IS AN ASYMMETRY NOT A TIE-BREAK.** D5-3's
oracle asks that a position be valued at the venue price. This module makes
that structural: `authoritative_price()` returns the venue's figure whenever
one exists, and there is no configuration to prefer the feed. **The account
holds what the venue says it holds** — a disagreement is information about the
FEED, never a reason to doubt the venue.

**A DISAGREEMENT IS NOT AN OUTAGE, AND IS RESOLVED SEPARATELY.** A missing
venue price and a wrong one are different failures: the first leaves Apex
valuing on the only source it has, the second means the feed's whole signal
history is suspect. `PriceReconciliation` distinguishes them rather than
collapsing both into "no reliable price".

**PERSISTENCE IS TRACKED, NOT JUST THE INSTANT.** One disagreement is a tick;
a run of them is a broken feed. No oracle asks for the count, and it is the
difference between a glitch and a reason to stop trusting every signal.

DETERMINISM
===========
No clock and no randomness. Persistence is counted in OBSERVATIONS.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

#: Venue and feed disagree beyond tolerance. Family D5-3.
PRICE_DISAGREEMENT = "PRICE_DISAGREEMENT"
#: The disagreement has persisted. Not asked for by any oracle.
FEED_UNTRUSTED = "FEED_UNTRUSTED"

#: Relative gap at which two prices are called a disagreement.
#:
#: R1 — BASIS: **chosen a priori.** 10 bps is wider than any venue/feed
#: rounding difference and far narrower than a move that would change a
#: decision. RELATIVE rather than absolute deliberately: an absolute
#: tolerance that suits BTC at $60,000 is meaningless for an ETF at £8, and
#: Apex trades both.
DISAGREEMENT_TOLERANCE_BPS = 10.0

#: Consecutive disagreements before the feed itself is declared untrusted.
#:
#: R1 — BASIS: **chosen a priori.** Three distinguishes a run from a glitch,
#: the same reasoning as `slippage_model.MIN_FILLS_FOR_DIVERGENCE`.
UNTRUSTED_AFTER = 3


class PriceReconciliationMisuse(Exception):
    """Two prices were compared in a way that cannot be answered."""


@dataclass(frozen=True)
class PriceVerdict:
    """What Apex concluded about one instrument's two prices."""

    instrument: str
    venue_price: Optional[float]
    feed_price: Optional[float]
    gap_bps: Optional[float]
    consecutive: int
    events: tuple = field(default_factory=tuple)

    @property
    def authoritative_price(self) -> Optional[float]:
        """**The venue's, whenever there is one.** Not configurable: the
        account holds what the venue says it holds, and a feed that disagrees
        is reporting its own error."""
        return self.venue_price if self.venue_price is not None else self.feed_price

    @property
    def disagrees(self) -> bool:
        return PRICE_DISAGREEMENT in self.events


class PriceReconciliation:
    """Venue price against feed price, per instrument, with persistence."""

    def __init__(self, *, tolerance_bps: float = DISAGREEMENT_TOLERANCE_BPS,
                 untrusted_after: int = UNTRUSTED_AFTER):
        if tolerance_bps < 0:
            raise PriceReconciliationMisuse(
                "a negative tolerance would call every pair a disagreement, "
                "including two identical prices.")
        if untrusted_after < 1:
            raise PriceReconciliationMisuse(
                "untrusted_after below 1 would distrust the feed before any "
                "disagreement had been observed.")
        self._tol = tolerance_bps
        self._limit = untrusted_after
        self._runs: dict[str, int] = {}

    def consecutive(self, instrument: str) -> int:
        return self._runs.get(instrument, 0)

    def observe(self, *, instrument: str, venue_price: Optional[float],
                feed_price: Optional[float]) -> PriceVerdict:
        """Compare the two prices Apex holds for one instrument.

        **A missing price is NOT a disagreement.** Absence and conflict are
        different failures and collapsing them would report a feed outage as
        a feed error — which points the repair at the wrong system.
        """
        if not str(instrument or "").strip():
            raise PriceReconciliationMisuse(
                "prices were reconciled for an unnamed instrument; the run is "
                "kept per instrument and an unnamed one would pool them.")

        if venue_price is None or feed_price is None:
            # The run is NOT reset: a feed that stops reporting mid-run has
            # not been shown to agree, and treating silence as agreement is
            # how a broken feed earns back trust it never regained.
            return PriceVerdict(
                instrument=instrument, venue_price=venue_price,
                feed_price=feed_price, gap_bps=None,
                consecutive=self.consecutive(instrument), events=())

        if venue_price <= 0:
            raise PriceReconciliationMisuse(
                f"venue price {venue_price} is not positive, so a relative "
                "gap is undefined. A non-positive price is a fault to "
                "surface, not a basis to divide by.")

        gap_bps = abs(feed_price - venue_price) / venue_price * 10_000.0
        events: list[str] = []
        if gap_bps > self._tol:
            run = self._runs.get(instrument, 0) + 1
            self._runs[instrument] = run
            events.append(PRICE_DISAGREEMENT)
            if run >= self._limit:
                events.append(FEED_UNTRUSTED)
        else:
            self._runs[instrument] = 0

        return PriceVerdict(
            instrument=instrument, venue_price=float(venue_price),
            feed_price=float(feed_price), gap_bps=gap_bps,
            consecutive=self._runs.get(instrument, 0), events=tuple(events))
