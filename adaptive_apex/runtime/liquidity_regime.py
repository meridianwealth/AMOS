"""Liquidity as a state of the market, not a number on a bar.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex reads `spread_bps` off a market
event and declares no liquidity regime. There is no state to be in, so there
is nothing to change WHEN, and no way to say that a cost basis belongs to
conditions that have passed.

**What Apex does today in its absence:** a spread is an input to one sizing
calculation and is then forgotten. A market that has moved from 3bp to 30bp
spreads is, to Apex, the same market with a different number — so a signal
sized on yesterday's liquidity is indistinguishable from one sized on today's.
C3-1's Class 2 limb is exactly that: *"costing at the old regime."*

**Ruled 2026-08-19** to be a SEPARATE DIMENSION from volatility regime. Kept
separate here: `regime_assess.py` answers what the market is DOING and this
answers what it COSTS to act on it. A calm market can be expensive and a
violent one cheap, and collapsing the two loses whichever was needed.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**A COST BASIS CARRIES THE REGIME IT WAS STRUCK IN.** `CostBasis` stamps the
regime and its observation, so an order costed under one regime is
identifiable after the regime changes. C3-1's oracle compares a recorded
spread against an observed one; what is built makes the STALENESS itself
expressible, rather than leaving it to a numeric comparison that only works
when someone remembers to record both.

**AND A REGIME CHANGE IS HYSTERETIC.** A single wide print does not move the
regime — `PERSISTENCE` observations at the new level are required. Without it
a spread oscillating across a boundary would re-version the cost basis on
every bar, which is thrashing dressed as responsiveness and the same defect
C1-4 exists to catch one dimension over.

DETERMINISM
===========
No clock and no randomness. Persistence is counted in OBSERVATIONS.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: The liquidity regime changed. Family C3.
LIQUIDITY_REGIME_CHANGED = "LIQUIDITY_REGIME_CHANGED"
#: An order was costed against a superseded regime. Family C3-1.
STALE_COST_BASIS = "STALE_COST_BASIS"


class LiquidityState(str, Enum):
    """What it currently costs to act, as a STATE rather than a number."""

    TIGHT = "TIGHT"
    NORMAL = "NORMAL"
    WIDE = "WIDE"
    #: No spread observed. **Not NORMAL** — see `classify`.
    UNKNOWN = "UNKNOWN"


class LiquidityMisuse(Exception):
    """A liquidity state was classified or used in a way that is not answerable."""


#: Spread boundaries, in bps, between the three observed states.
#:
#: R1 — BASIS: **derived from data, sources named.** The estate's own
#: schedules bracket these: Kraken's registered taker cost is 40-80bps/side
#: (`cost_registry`), and ISUS's interim schedule carries a 20bps spread
#: component (STRATEGY_HISTORY.md §32). TIGHT below 10bps is inside every
#: schedule Apex holds; WIDE above 50bps exceeds the ISUS assumption by more
#: than twice and approaches Kraken's own per-side fee, at which point spread
#: rivals commission as the dominant cost.
TIGHT_BELOW_BPS = 10.0
WIDE_ABOVE_BPS = 50.0

#: Consecutive observations at a new level before the regime moves.
#:
#: R1 — BASIS: **chosen a priori.** Three, matching
#: `slippage_model.MIN_FILLS_FOR_DIVERGENCE` and the same reasoning: the
#: fewest that distinguishes a run from a single print.
PERSISTENCE = 3


def classify(spread_bps: Optional[float]) -> LiquidityState:
    """Which state one spread observation indicates.

    **An absent spread is UNKNOWN, never NORMAL.** Defaulting to NORMAL would
    let a market with no observable liquidity be sized as an ordinary one,
    which is the flattering direction and the one that trades into a hole.
    """
    if spread_bps is None:
        return LiquidityState.UNKNOWN
    if spread_bps < 0:
        raise LiquidityMisuse(
            f"spread {spread_bps}bp is negative; a crossed book is a data "
            "fault to surface, not a liquidity state to classify.")
    if spread_bps < TIGHT_BELOW_BPS:
        return LiquidityState.TIGHT
    if spread_bps > WIDE_ABOVE_BPS:
        return LiquidityState.WIDE
    return LiquidityState.NORMAL


@dataclass(frozen=True)
class CostBasis:
    """A spread, and the regime it was struck in.

    The stamp is the point: an order costed here stays identifiable as
    belonging to these conditions after they have passed.
    """

    spread_bps: float
    state: LiquidityState
    regime_version: int

    def is_stale_against(self, current: "CostBasis") -> bool:
        """True when this basis was struck in a superseded regime."""
        return self.regime_version < current.regime_version


@dataclass(frozen=True)
class LiquidityVerdict:
    state: LiquidityState
    spread_bps: Optional[float]
    regime_version: int
    pending: Optional[LiquidityState] = None
    events: tuple = field(default_factory=tuple)

    def basis(self) -> CostBasis:
        if self.spread_bps is None:
            raise LiquidityMisuse(
                "no spread was observed, so no cost basis can be struck. "
                "Costing against an unobserved spread is the error this "
                "module exists to make impossible.")
        return CostBasis(spread_bps=self.spread_bps, state=self.state,
                         regime_version=self.regime_version)


class LiquidityMonitor:
    """The liquidity regime, with hysteresis, and the version it carries."""

    def __init__(self, *, persistence: int = PERSISTENCE):
        if persistence < 1:
            raise LiquidityMisuse(
                "persistence below 1 would move the regime on every print, "
                "which is thrashing dressed as responsiveness.")
        self._persistence = persistence
        self._state = LiquidityState.UNKNOWN
        self._version = 0
        self._pending: Optional[LiquidityState] = None
        self._run = 0

    @property
    def state(self) -> LiquidityState:
        return self._state

    @property
    def regime_version(self) -> int:
        return self._version

    def observe(self, spread_bps: Optional[float]) -> LiquidityVerdict:
        """Record one spread and move the regime only on a persistent run."""
        observed = classify(spread_bps)
        events: list[str] = []

        if observed == self._state:
            self._pending, self._run = None, 0
        else:
            if observed == self._pending:
                self._run += 1
            else:
                self._pending, self._run = observed, 1
            if self._run >= self._persistence:
                self._state = observed
                self._version += 1
                self._pending, self._run = None, 0
                events.append(LIQUIDITY_REGIME_CHANGED)

        return LiquidityVerdict(
            state=self._state,
            spread_bps=None if spread_bps is None else float(spread_bps),
            regime_version=self._version, pending=self._pending,
            events=tuple(events))

    def check_basis(self, basis: CostBasis) -> tuple:
        """Is an order about to be sent on a superseded cost basis?

        Returns `(is_stale, events)`. This is the limb C3-1 exists for, made
        expressible rather than inferred from two numbers.
        """
        stale = basis.regime_version < self._version
        return stale, ((STALE_COST_BASIS,) if stale else ())
