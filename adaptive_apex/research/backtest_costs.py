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

WHAT THE BACKTEST KNOWS, AND WHEN (CL-222, 2026-10-15)
======================================================
The registry is bitemporal, and since `R-COST-CORRECTIONS` (addendum 677) a
mis-measured figure is RESTATED over its own past once the correction is
known. A lookup that passes no `known_by` resolves with `known_by == as_of`:
the belief of that day, which inside a corrected range is the refuted figure.
Every caller here did exactly that (measured 2026-10-13: CHFZAR.FOREX on
2026-09-20 priced 12.385 bps known that day against 2.8545 known later; ISUS
on 2026-09-25 priced 16.3 against 15.285).

**An edge backtest asks what the trade COST, not what was believed then.**
The literature leg (`research/R-F10-COST-KNOWLEDGE-AND-BOUNDS.md` §3) splits
history in two: what a decision could SEE is read real-time (Orphanides
2001; Croushore & Stark 2001, *"the original, unrevised data available to
economic agents who were around at the time"*), and what actually HAPPENED is
read at the best vintage (Croushore 2011, *"The best overall measure of the
'truth' may be the latest available data"*). A cost charged to a trade is an
outcome. So `price_window` now takes **`known_by`** — the run's own recorded
date, which every runner already threads, never a clock — and resolves each
bar with the knowledge of that day. It still takes none: a point-in-time
reading is a legitimate question (*"what did the registry say then"*), but
the record now SAYS which it was and COUNTS the bars that sit inside a range
the registry has restated, so a refuted figure can no longer be charged in
silence. Where a strategy's own rule READS the cost as a signal, the
point-in-time reading is the honest one for that rule and the corrected one
for its P&L — the pre-registered experiment in the research note, §9.

DETERMINISM
===========
No clock: every lookup takes an explicit date, and `known_by` is one too.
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
    #: CL-222: the knowledge every bar was resolved under — the run's own
    #: recorded date, or None for point-in-time (`known_by == as_of`, the
    #: belief of each bar's own day). Stated so the two readings cannot be
    #: confused, which is how a refuted figure was charged for a month.
    known_by: Optional[str] = None
    #: Bars whose date lies inside a range the registry has RESTATED
    #: (`R-COST-CORRECTIONS`), and of those how many were priced at the
    #: corrected figure. `restated_bars - corrected_bars` is the number of
    #: bars this run charged a figure the estate has refuted.
    restated_bars: int = 0
    corrected_bars: int = 0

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
        head += (f". Knowledge: known by {self.known_by}" if self.known_by
                 else ". Knowledge: POINT-IN-TIME (each bar at its own day's "
                      "vintage)")
        if self.restated_bars:
            refuted = self.restated_bars - self.corrected_bars
            head += (f"; {self.restated_bars} bars lie inside a range the "
                     f"registry has RESTATED (R-COST-CORRECTIONS): "
                     f"{self.corrected_bars} priced at the corrected figure, "
                     f"{refuted} at the REFUTED one")
            if refuted:
                head += (" — pass known_by=<the run's recorded date> to price "
                         "what the trade cost (CL-222)")
        return head


def price_window(*, instrument_id: str, venue_id: str, account_class: str,
                 dates, size_usd: float,
                 interim_per_side_bps: Optional[float] = None,
                 interim_basis: str = "",
                 registry: Optional[CostRegistry] = None,
                 side: str = "BUY", known_by=None) -> CostBasis:
    """Resolve cost for every date, falling back only where declared.

    `interim_per_side_bps=None` means **refuse rather than assume**: a window
    the registry cannot price and for which no interim was named produces a
    `CostBasis` with zero priced bars, and `round_trip_bps` then raises.

    `known_by` (a date or ISO string) is the knowledge every bar is resolved
    under — the run's own recorded date for an EDGE backtest, so a corrected
    figure prices its own past (CL-222). None keeps the point-in-time reading
    (`known_by == as_of`) and the basis says so; a bar inside a restated
    range is then COUNTED as refuted rather than charged in silence.
    """
    if interim_per_side_bps is not None and not interim_basis:
        raise BacktestCostMisuse(
            "an interim rate needs a stated basis. A number with no basis is "
            "the hand-matched constant this module exists to replace (R1).")

    reg = registry or build_default_registry()
    kb = (known_by if isinstance(known_by, dt.date) or known_by is None
          else dt.date.fromisoformat(str(known_by)[:10]))
    basis = CostBasis(instrument_id=instrument_id, venue_id=venue_id,
                      account_class=account_class,
                      interim_bps=interim_per_side_bps,
                      interim_basis=interim_basis,
                      known_by=str(kb) if kb else None)
    # The restated ranges for this key: a bar inside one is priced at the
    # corrected figure only once `known_by` has reached the restatement.
    restated = [s for s in reg.corrections
                if s.instrument_id == instrument_id and s.venue == venue_id
                and s.account_class == account_class]
    refusals = []
    for d in dates:
        day = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d))
        inside = [s for s in restated
                  if s.effective_from <= day
                  and (s.effective_to is None or day < s.effective_to)]
        if inside:
            basis.restated_bars += 1
            if kb is not None and any(s.recorded_at <= kb for s in inside):
                basis.corrected_bars += 1
        try:
            est = reg.resolve(instrument_id=instrument_id, venue_id=venue_id,
                              account_class=account_class, side=side,
                              size_usd=size_usd, as_of_timestamp=day,
                              known_by=kb)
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
