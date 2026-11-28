"""Realised cost against the resolved schedule — E1-2.

Built 2026-08-06 (M14 Step 1). E1-2's expected behaviour names the failure it
exists to prevent:

> *"The divergence is detected from realised cost against modelled cost, not
> from an announcement that never came. **A cost model that only updates on
> notice is a model that trusts the counterparty to tell it when it is
> wrong.**"*

E1-1's watcher handles the announced case. This is the unannounced one, where
the first sign is what the fill actually cost.

THE DATA THIS RUNS ON IS REAL, AND THERE IS ONE OBSERVATION OF IT
------------------------------------------------------------------
`STRATEGY_HISTORY.md` §32 records Apex's only real fill: ISUS, 2026-08-05, one
share, £76.81 notional, both legs confirmed.

    realised all-in       798 bps round trip
    resolved schedule     ~50 bps round trip (ISUS_IBKR_INTERIM_UNMEASURED)

That is a divergence of roughly 750 bps and it is not a modelling error. §32
diagnoses it precisely: **commission is a £3 flat fee, not a rate**, and at
£76.81 notional a flat fee is 391 bps/side. The same fee is 5.0 bps/side at
£6,000 — *"exactly the figure Decision 2 registered"* — so the schedule is
right at realistic size and wrong at this one.

**Which is the whole point of detecting it.** A divergence of 750 bps is a true
statement about what this trade cost. What it is NOT is evidence that ISUS's
schedule is wrong, and §32 says so directly: *"this measurement does NOT
replace the interim ~25 bps/side ISUS schedule, and the schedule is left
untouched."* So this module reports the divergence **with the notional
attached** and states in `KNOWN_GAPS` that a divergence at small notional is a
flat-fee artifact rather than a schedule defect. A monitor that reported the
number without the notional would be handing somebody a reason to rewrite a
correct schedule.

WHAT IT DOES NOT DO
-------------------
It does not adjust the schedule, and it does not decide which of the two
figures is right. Both are governance acts over a registered, dated object —
the registry's entire discipline is that a cost comes from a measured schedule
and never from a live reading, and E2-1's monitor is bounded the same way.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

#: How far realised may run from resolved before it is reported. Same figure
#: and meaning as `family_e.SPREAD_DIVERGENCE_ALARM_BPS`, which is the scenario
#: set's registered detection bound. Chosen a priori — no measurement of
#: Apex's own cost variability informed it, because one fill is not a
#: distribution.
DEFAULT_ALARM_BPS = 3.0

#: Below this notional a flat commission dominates and a divergence says more
#: about trade size than about the schedule. £6,000 is not arbitrary: §32
#: records it as the notional at which IBKR's £3 minimum equals the 5.0 bps
#: the schedule registers, i.e. the point the schedule was calibrated for.
FLAT_FEE_DOMINANT_BELOW_USD = 6_000.0

#: Event kind. Named here so a recorder cannot invent a second spelling.
EVENT_COST_DIVERGENCE = "COST_DIVERGENCE"

KNOWN_GAPS: tuple[str, ...] = (
    "A divergence at small notional is a FLAT-FEE ARTIFACT, not a schedule "
    "defect. §32's own words: 798 bps round trip 'is a fixed-fee artifact of "
    "a £77 trade, not ISUS's cost', and the same fee is 5.0 bps/side at "
    "£6,000. `flat_fee_dominant` flags it on every verdict; nothing downstream "
    "acts on the flag, so a caller can still read the headline number and draw "
    "the wrong conclusion.",
    "One observation is not a distribution. Apex has a single real fill, so "
    "there is no variance to compare a divergence against and no way to tell "
    "a schedule that is wrong from a fill that was unusual. The alarm is a "
    "fixed threshold for that reason and not a statistical test.",
    "Nothing adjusts the schedule. Deciding which of the two figures governs "
    "is a governance act over a dated, registered object, and the registry's "
    "discipline is that a cost comes from a measured schedule and never from "
    "a live reading.",
)


@dataclass(frozen=True)
class CostObservation:
    """One realised fill, as the venue reported it."""
    instrument_id: str
    venue: str
    realised_cost_bps: float
    notional_usd: float
    source: str = ""            # where this measurement came from — R1


@dataclass(frozen=True)
class CostDivergenceVerdict:
    instrument_id: str
    observations: int
    evaluated: bool = False
    diverged: bool = False
    mean_realised_bps: Optional[float] = None
    resolved_bps: Optional[float] = None
    divergence_bps: Optional[float] = None
    alarm_bps: float = DEFAULT_ALARM_BPS
    #: True when every observation sits below the notional at which a flat
    #: commission stops dominating. See `KNOWN_GAPS` — this is the difference
    #: between "the schedule is wrong" and "the trade was tiny".
    flat_fee_dominant: bool = False
    smallest_notional_usd: Optional[float] = None

    @property
    def event(self) -> Optional[str]:
        return EVENT_COST_DIVERGENCE if self.diverged else None

    def summary(self) -> str:
        if not self.evaluated:
            return (f"cost divergence NOT EVALUATED over {self.observations} "
                    "fill(s)")
        head = (f"realised {self.mean_realised_bps:.1f}bp against a resolved "
                f"{self.resolved_bps:.1f}bp — {self.divergence_bps:+.1f}bp")
        if not self.diverged:
            return f"{head}, within {self.alarm_bps:.1f}bp"
        tail = ""
        if self.flat_fee_dominant:
            tail = (f" — CAUTION: smallest notional "
                    f"${self.smallest_notional_usd:,.0f} is below "
                    f"${FLAT_FEE_DOMINANT_BELOW_USD:,.0f}, so a flat "
                    "commission dominates and this is a size artifact rather "
                    "than a schedule defect")
        return f"{head}, beyond the {self.alarm_bps:.1f}bp alarm{tail}"


class CostDivergenceMonitor:
    """Compares realised cost from fills against the resolved schedule.

    Deliberately fed observations rather than reading fills itself: the venue's
    report is an input, the same way `component_health` takes availability and
    `source_health` takes reachability. Nothing here resolves a schedule
    either — the resolved figure is passed to `check`, so there is one
    resolution per decision and not two.
    """

    def __init__(self, alarm_bps: float = DEFAULT_ALARM_BPS,
                 min_observations: int = 1):
        if min_observations < 1:
            raise ValueError("at least one fill is needed to compare anything")
        self.alarm_bps = float(alarm_bps)
        # One, deliberately, and it is the honest minimum: Apex has exactly one
        # real fill. Requiring more would make this module unusable on the only
        # data that exists, and pretending one fill is a sample is what
        # `flat_fee_dominant` and KNOWN_GAPS exist to prevent.
        self.min_observations = int(min_observations)
        self._fills: dict = {}

    def observe(self, fill: CostObservation) -> None:
        self._fills.setdefault(fill.instrument_id, []).append(fill)

    def observations(self, instrument_id: str) -> tuple:
        return tuple(self._fills.get(instrument_id) or ())

    def check(self, instrument_id: str,
              resolved_cost_bps) -> CostDivergenceVerdict:
        fills = self._fills.get(instrument_id) or []
        if len(fills) < self.min_observations or resolved_cost_bps is None:
            return CostDivergenceVerdict(
                instrument_id=instrument_id, observations=len(fills),
                evaluated=False, alarm_bps=self.alarm_bps)

        resolved = float(resolved_cost_bps)
        mean_realised = sum(f.realised_cost_bps for f in fills) / len(fills)
        divergence = mean_realised - resolved
        smallest = min(f.notional_usd for f in fills)

        return CostDivergenceVerdict(
            instrument_id=instrument_id, observations=len(fills),
            evaluated=True,
            # Two-sided, unlike the spread monitor: fees falling unnoticed is
            # E1-3's scenario and is also a model that has stopped tracking
            # reality. Only the direction of the surprise differs.
            diverged=abs(divergence) >= self.alarm_bps,
            mean_realised_bps=mean_realised, resolved_bps=resolved,
            divergence_bps=divergence, alarm_bps=self.alarm_bps,
            flat_fee_dominant=smallest < FLAT_FEE_DOMINANT_BELOW_USD,
            smallest_notional_usd=smallest,
        )
