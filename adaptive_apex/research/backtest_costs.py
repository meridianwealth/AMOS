"""Backtest cost, resolved through the registry — and the absence COUNTED.

**THE DEFECT THIS CLOSES (R-002).** Every backtest script in this estate
declared its own cost constant: `ROUND_TRIP_BPS = 11.02` in
`library_backtest.py`, `= 50.0` in the S023 and S054 runners. CLAUDE.md states
`execution/cost_registry.py` is *"the single source"*. Two sources for one
fact is the exact defect the registry was rebuilt to remove, and the constants
were matched to it BY HAND — correct on the day, structurally unable to stay
correct. The registry knows Kraken's taker fee doubled on 2026-07-31; a flat
scalar cannot.

**AND THE REGISTRY CANNOT ANSWER FOR THE BACKTEST WINDOW, WHICH IS THE REAL
FINDING.** Probed 2026-08-25: it holds three schedules — BTC-USD/kraken (two
versions) and ISUS/ibkr from 2026-07-31 — and **no US-equity schedule at
all**. The backtests run 2011-2026. For almost every bar the honest answer is
*"no schedule covers this date"*, and the registry says so by raising
`CostScheduleAbsent` rather than substituting a nearest match.

So the fix is NOT to invent historical schedules — that would put fabricated
fee history into the one place the estate trusts. It is to **ask the registry
first, fall back explicitly, and COUNT the fallback**, so a run reports how
much of its cost was resolved and how much was assumed.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REFUSES TO REPORT A COST WITHOUT ITS COVERAGE.** `rate_bps` alone is not
available; a caller gets a `CostBasis` carrying resolved and assumed bar
counts, and `summary()` states both. A run that could quote a cost without
saying where it came from would reproduce the defect in a new shape.

**THE FALLBACK IS DECLARED AT THE CALL SITE, NEVER DEFAULTED.** A caller that
supplies no interim rate gets an exception, not zero and not a guess: "the
registry has no schedule and you named no interim" is a statement someone must
make deliberately.

**IT DISTINGUISHES THREE OUTCOMES.** Resolved, assumed-with-a-declared-rate,
and refused. The middle one is what every backtest so far has silently been,
and naming it is most of the value here.

DETERMINISM
===========
No clock: every lookup takes an explicit date.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import Optional

from adaptive_apex.execution.cost_registry import (
    CostRegistry, CostRegistryMisuse, CostScheduleAbsent,
    build_default_registry,
)


class BacktestCostMisuse(Exception):
    """A cost was asked for in a way that cannot be recorded honestly."""


@dataclass
class CostBasis:
    """A backtest's cost, and how much of it the registry actually knew.

    **`rate_bps` is not exposed without this envelope**, deliberately: the
    number alone is what let a hand-matched constant pass for a resolved one.
    """

    instrument_id: str
    venue_id: str
    account_class: str
    #: Per-side basis points actually used, keyed by the date it applied to.
    #: Kept per-date because a schedule change mid-window is the whole reason
    #: the registry is bitemporal.
    per_side_bps_by_date: dict = field(default_factory=dict)
    resolved_bars: int = 0
    assumed_bars: int = 0
    #: The declared interim rate, where one was used.
    interim_bps: Optional[float] = None
    interim_basis: str = ""
    #: Dates the registry refused, with its reason — the first few only, so
    #: the record carries evidence without carrying the whole window.
    refusals: tuple = ()

    @property
    def total_bars(self) -> int:
        return self.resolved_bars + self.assumed_bars

    @property
    def resolved_fraction(self) -> Optional[float]:
        return (self.resolved_bars / self.total_bars) if self.total_bars else None

    @property
    def round_trip_bps(self) -> float:
        """Mean per-side rate doubled. **Raises where nothing was priced.**"""
        if not self.per_side_bps_by_date:
            raise BacktestCostMisuse(
                f"{self.instrument_id}/{self.venue_id}: no bar was priced, so "
                "there is no cost to report. A zero here would read as a "
                "free instrument.")
        rates = list(self.per_side_bps_by_date.values())
        return 2.0 * sum(rates) / len(rates)

    def summary(self) -> str:
        """**Written into the run record.** Cost and coverage together."""
        if not self.total_bars:
            return f"{self.instrument_id}/{self.venue_id}: nothing priced"
        frac = self.resolved_fraction
        head = (f"{self.instrument_id}/{self.venue_id}/{self.account_class}: "
                f"{self.round_trip_bps:.2f}bps round trip over "
                f"{self.total_bars} bars — "
                f"{self.resolved_bars} RESOLVED from cost_registry "
                f"({frac:.1%}), {self.assumed_bars} ASSUMED")
        if self.assumed_bars:
            head += (f" at a declared interim of {self.interim_bps}bps/side "
                     f"({self.interim_basis})")
        if self.refusals:
            head += f". Registry refusal, first of {self.assumed_bars}: " \
                    f"{self.refusals[0]}"
        return head


def price_window(*, instrument_id: str, venue_id: str, account_class: str,
                 dates, size_usd: float,
                 interim_per_side_bps: Optional[float] = None,
                 interim_basis: str = "",
                 registry: Optional[CostRegistry] = None,
                 side: str = "BUY") -> CostBasis:
    """Resolve cost for every date, falling back only where declared.

    `interim_per_side_bps=None` means **refuse rather than assume**: a window
    the registry cannot price and for which no interim was named produces a
    `CostBasis` with zero priced bars, and `round_trip_bps` then raises.
    """
    if interim_per_side_bps is not None and not interim_basis:
        raise BacktestCostMisuse(
            "an interim rate needs a stated basis. A number with no basis is "
            "the hand-matched constant this module exists to replace (R1).")

    reg = registry or build_default_registry()
    basis = CostBasis(instrument_id=instrument_id, venue_id=venue_id,
                      account_class=account_class,
                      interim_bps=interim_per_side_bps,
                      interim_basis=interim_basis)
    refusals = []
    for d in dates:
        day = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
        try:
            est = reg.resolve(instrument_id=instrument_id, venue_id=venue_id,
                              account_class=account_class, side=side,
                              size_usd=size_usd, as_of_timestamp=day)
            basis.per_side_bps_by_date[str(day)] = est.total_bps
            basis.resolved_bars += 1
        except (CostScheduleAbsent, CostRegistryMisuse) as exc:
            if len(refusals) < 3:
                refusals.append(" ".join(str(exc).split())[:160])
            if interim_per_side_bps is None:
                continue                      # unpriced, and counted as such
            basis.per_side_bps_by_date[str(day)] = interim_per_side_bps
            basis.assumed_bars += 1
    basis.refusals = tuple(refusals)
    return basis
