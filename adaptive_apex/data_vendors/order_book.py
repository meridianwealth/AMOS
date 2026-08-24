"""The book behind the quote — canonical shape, no vendor in it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex receives TOP-OF-BOOK ONLY. A
`spread_bps` arrives on every market event and reaches the feature engine, and
nothing about the size behind that quote does. `depth_available_gbp` is
DECLARED on `Evaluation` and populated by nothing, on any path, in either
harness — `spread_monitor.ORDER_BOOK_UNBLOCKER` says so and
`test_no_order_book_feed_reaches_any_record` asserts it.

**What Apex does today in its absence:** a tight quote with nothing behind it
is indistinguishable from a genuinely liquid market. An order sized from
capital alone can exceed everything the book would absorb, and the record
cannot show that it did — `g4_1_oracle`'s class 3 limb is exactly this
question, asked of a field nobody fills.

**WHY THIS IS A SEPARATE MODULE FROM THE ADAPTER**, on `base.py` /
`eodhd_adapter.py`'s existing split: this is the canonical shape every venue
must be mapped INTO. A venue's own field names and orderings live in its
adapter; nothing here knows Kraken exists.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
C3-2 needs the size available at the quote. C3-4 needs which side of the book
is present. G4-1 needs a depth figure recorded when an order is sized. All
three are satisfied by a single scalar per side. The surplus is deliberate and
each part has a reason:

**PER-LEVEL ARRIVAL TIMES ARE PRESERVED.** Kraken stamps every level with when
that order arrived, and the obvious canonical shape — price and size — throws
it away. **Fake-liquidity detection is a question about the book over TIME**:
size that appears, sits, and vanishes unfilled is spoofing, and size that has
rested for hours is real. An adapter that discards arrival times makes that
question permanently unanswerable downstream, and no scenario in the register
would ever have caught the omission.

**SNAPSHOTS ARE COMPARABLE, AND CARRY THEIR OWN `as_of`.** A snapshot that
cannot be placed in a sequence is a photograph of a book, not an observation of
one.

**DEPTH IS A CURVE, NOT A NUMBER.** `depth_within` takes a band because "how
much is available" has no answer without "within what distance of mid". A
single figure would silently pin a band nobody chose.

**BOTH SIDES ARE HELD APART.** `imbalance` exists because a book with all its
size on one side is the C3-4 condition, and a summed total hides it exactly
when it matters.

DETERMINISM
===========
No clock and no randomness. `as_of` is threaded in by the caller, never read
off the wall clock — a book snapshot's time is a property of the observation,
not of when this code happened to run.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence


#: The band depth is measured within when nobody names one.
#:
#: R1 — BASIS: **chosen a priori**, and the reasoning is stated because no
#: measurement informed it. 50bp is the width at which
#: `liquidity_regime.WIDE_ABOVE_BPS` already calls a single spread wide, so
#: size sitting further from mid than that is size behind a quote this estate
#: has already ruled untradeable. Reusing that boundary keeps one answer to
#: "how far from mid still counts"; picking a second number here would be two
#: definitions of the same judgement.
#:
#: **It is a DEFAULT, not a rule.** Every caller may pass its own band, and
#: `depth_within` refuses to run without one, so this constant can never
#: become an invisible assumption inside a figure.
DEFAULT_DEPTH_BAND_BPS = 50.0


class OrderBookMisuse(Exception):
    """A book was constructed or asked a question it cannot answer."""


@dataclass(frozen=True)
class BookLevel:
    """One price level. `arrived_at` is the venue's own stamp, or None.

    **`None` means the venue did not tell us, never "just now."** A level whose
    age is unknown must not be readable as a fresh one; spoof detection reading
    an invented timestamp would report resting size that never rested.
    """

    price: float
    size: float
    arrived_at: Optional[float] = None

    def __post_init__(self) -> None:
        if self.price <= 0:
            raise OrderBookMisuse(
                f"a level priced at {self.price} is not a quote; a book with "
                "non-positive prices cannot be measured against mid")
        if self.size < 0:
            raise OrderBookMisuse(
                f"a level of size {self.size} is not an order")

    @property
    def notional(self) -> float:
        return self.price * self.size


@dataclass(frozen=True)
class OrderBookSnapshot:
    """One venue's book for one instrument at one moment.

    Bids descend and asks ascend, and that is ENFORCED rather than assumed: a
    caller that hands over an unsorted book would get depth figures computed
    from the wrong levels, silently and plausibly.
    """

    symbol: str
    venue: str
    #: Threaded by the caller. See the module note on determinism.
    as_of: str
    bids: Sequence[BookLevel]
    asks: Sequence[BookLevel]
    #: What the venue said this book's sequence is, where it says. Carried so
    #: two snapshots can be known to be consecutive rather than assumed to be.
    sequence: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.as_of:
            raise OrderBookMisuse(
                f"{self.symbol}: a snapshot with no `as_of` cannot be placed "
                "in a sequence, and a book that cannot be sequenced cannot "
                "answer whether size rested or vanished")
        for side, levels, descending in (("bids", self.bids, True),
                                         ("asks", self.asks, False)):
            prices = [level.price for level in levels]
            expected = sorted(prices, reverse=descending)
            if prices != expected:
                raise OrderBookMisuse(
                    f"{self.symbol}: {side} are not in book order; depth "
                    "computed from an unsorted book reads plausibly and is "
                    "wrong")

    # ------------------------------------------------------------ the quote

    @property
    def best_bid(self) -> Optional[float]:
        return self.bids[0].price if self.bids else None

    @property
    def best_ask(self) -> Optional[float]:
        return self.asks[0].price if self.asks else None

    @property
    def mid(self) -> Optional[float]:
        """`None` where either side is empty — **not a one-sided mid.**

        A book with no bids has no midpoint, and inventing one from the ask
        alone would report a price nobody was willing to pay.
        """
        if self.best_bid is None or self.best_ask is None:
            return None
        return (self.best_bid + self.best_ask) / 2.0

    @property
    def spread_bps(self) -> Optional[float]:
        mid = self.mid
        if mid is None or mid <= 0:
            return None
        return (self.best_ask - self.best_bid) / mid * 10_000.0

    # ------------------------------------------------------------- the depth

    def depth_within(self, band_bps: float, side: Optional[str] = None
                     ) -> Optional[float]:
        """Notional resting within `band_bps` of mid, in quote currency.

        `side` of `"bid"` or `"ask"` measures one side; `None` sums both.
        Returns `None` where there is no mid to measure from, because zero
        would read as "we looked and the book was empty".
        """
        mid = self.mid
        if mid is None:
            return None
        if band_bps <= 0:
            raise OrderBookMisuse(
                "a band of zero width measures nothing; depth is a curve and "
                "needs a distance from mid to be a number")
        if side not in (None, "bid", "ask"):
            raise OrderBookMisuse(f"unknown side {side!r}")

        limit = mid * band_bps / 10_000.0
        total = 0.0
        if side in (None, "bid"):
            total += sum(level.notional for level in self.bids
                         if mid - level.price <= limit)
        if side in (None, "ask"):
            total += sum(level.notional for level in self.asks
                         if level.price - mid <= limit)
        return total

    def imbalance(self, band_bps: float) -> Optional[float]:
        """Bid share of depth within the band: 1.0 all bid, 0.0 all ask.

        **C3-4's question — which side of the book is present.** `None` where
        there is nothing on either side within the band, which is a different
        state from a balanced book and must not read as 0.5.
        """
        bid = self.depth_within(band_bps, "bid")
        ask = self.depth_within(band_bps, "ask")
        if bid is None or ask is None:
            return None
        total = bid + ask
        if total <= 0:
            return None
        return bid / total

    def record_fields(self, band_bps: float) -> dict:
        """What a caller writes onto `Evaluation`. One place, one decision."""
        return {"depth_available_gbp": self.depth_within(band_bps)}
