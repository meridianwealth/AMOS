from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from adaptive_apex.execution.cost_registry import (
    CostRegistry,
    RegistryCostEstimate,
    build_default_registry,
)


@dataclass(frozen=True)
class CostEstimate:
    """The pipeline-facing cost object. Shape unchanged from Phase 1 so that
    `economics.py`, `kernel.py`, `paper_bot.py` and the run record keep
    reading the same field names — but every number in it is now produced by
    `CostRegistry.resolve()`, not by this class.

    `liquidity_role` is reported, no longer accepted. It reads off the
    resolved schedule. A caller passing `maker_like` while the venue fills as
    a taker is exactly R-002, and the only way to make that unrepresentable
    is to stop letting callers say it.
    """
    entry_cost_bps: float
    exit_cost_bps: float
    round_trip_cost_bps: float
    spread_bps: float
    fees_bps: float
    slippage_bps: float
    liquidity_role: str

    # Registry provenance — Fix 2 §5.1/§9 (`test_run` records the schedule
    # version resolved, not the values, so a run stays reproducible when
    # schedules change). Feeds PipelineResult's cost-provenance fields.
    schedule_id: str
    schedule_version: str
    schedule_effective_from: str
    schedule_recorded_at: str
    as_of: str
    source_values: dict[str, Any]
    exclusions: tuple = ()


class CostModel:
    """Thin adapter over the canonical cost registry.

    It no longer computes anything. It resolves the buy leg and the sell leg
    against `CostRegistry` and adds them; that is the whole of its arithmetic.
    The previous implementation held its own formula
    (`0.5*spread + fee + 0.5*slippage`) fed by a caller-supplied
    `liquidity_role` and a `FeeEngine` lookup — a second cost source alongside
    `config/system.yaml`'s canonical 80bps, which is R-002. `FeeEngine` still
    exists as the record of the raw venue schedule table; nothing calls it on
    the decision path any more.

    Failure is loud. An instrument/venue/account tuple with no registered
    schedule raises `CostScheduleAbsent` out of here, uncaught — Fix 2 §4.1.
    """

    def __init__(self, registry: CostRegistry | None = None):
        self.registry = registry or build_default_registry()

    def estimate(
        self,
        *,
        instrument_id: str,
        venue: str,
        account_class: str,
        size_usd: float,
        as_of: date,
        purification_required: bool = False,
        known_by: date | None = None,
    ) -> CostEstimate:
        entry = self.registry.resolve(
            instrument_id=instrument_id,
            venue_id=venue,
            account_class=account_class,
            side="BUY",
            size_usd=size_usd,
            as_of_timestamp=as_of,
            purification_required=purification_required,
            known_by=known_by,
        )
        exit_ = self.registry.resolve(
            instrument_id=instrument_id,
            venue_id=venue,
            account_class=account_class,
            side="SELL_TO_CLOSE",
            size_usd=size_usd,
            as_of_timestamp=as_of,
            purification_required=purification_required,
            known_by=known_by,
        )

        return CostEstimate(
            entry_cost_bps=entry.total_bps,
            exit_cost_bps=exit_.total_bps,
            round_trip_cost_bps=entry.total_bps + exit_.total_bps,
            # Per-leg component figures, reported for continuity with the old
            # shape. They are the schedule's, not the market event's.
            spread_bps=entry.spread_cost.bps,
            fees_bps=entry.commission.bps,
            slippage_bps=entry.slippage.bps,
            liquidity_role=entry.liquidity_role,
            schedule_id=entry.schedule_id,
            schedule_version=entry.schedule_version,
            schedule_effective_from=entry.effective_from.isoformat(),
            schedule_recorded_at=entry.recorded_at.isoformat(),
            as_of=entry.as_of.isoformat(),
            source_values={"BUY": entry.source_values,
                           "SELL_TO_CLOSE": exit_.source_values},
            exclusions=tuple(entry.exclusions),
        )

    def resolve_legs(
        self, **kwargs
    ) -> tuple[RegistryCostEstimate, RegistryCostEstimate]:
        """Both registry estimates, for callers that need the itemisation
        rather than the flattened pipeline object."""
        entry = self.registry.resolve(side="BUY", **kwargs)
        exit_ = self.registry.resolve(side="SELL_TO_CLOSE", **kwargs)
        return entry, exit_
