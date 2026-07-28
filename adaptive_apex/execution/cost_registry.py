"""
Canonical cost registry — the single place a cost figure may come from.

Ported from the Meridian reference `cost_registry/cost_registry.py` (ARCH-06
Fix 2, closing R-002). Structure is unchanged; the adaptations to Apex are:

  * Size units are USD notional, not GBP — Apex is a USD-quoted crypto book.
    `size_gbp` -> `size_usd`, `commission_flat_gbp` -> `commission_flat_usd`.
  * The reference's `CostEstimate` is named `RegistryCostEstimate` here.
    `execution/cost_model.py` already owns a class called `CostEstimate` with
    a different shape; two same-named cost objects in adjacent modules is a
    wrong-import waiting to happen.
  * `CostSchedule` carries `liquidity_role`. In the reference the caller never
    states one. In Apex the caller used to (`liquidity_role="maker_like"`),
    and that caller-supplied default *was* R-002. The role is a property of
    the measured schedule, so the schedule owns it and no caller can override.
  * `CostSchedule` carries `stated_gaps` — Fix 2 §5.3: an unmeasured component
    is a gap that is recorded and reported, never interpolated and never a
    silent zero. The gaps surface on every estimate via `exclusions`.
  * `purification` is tri-state rather than the reference's present/absent.
    See `UnresolvedComponent` below.

Three rules, enforced in code rather than by convention:
  1. Asked for a cost it does not have, it raises. No default, no nearest
     match, no last-known value.
  2. Every lookup carries a date. It returns the fee that applied then, using
     only schedules that were known by then.
  3. Fields that do not apply are absent, not zero. There are no borrow or
     financing fields anywhere in this file.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Optional, Union

REGISTRY_VERSION = "1.0"


class CostScheduleAbsent(Exception):
    """No schedule covers the request. Deliberately fatal — see rule 1."""


class CostRegistryMisuse(Exception):
    """Caller broke the contract, e.g. omitted a date."""


# --------------------------------------------------------------------- values

@dataclass(frozen=True)
class Amount:
    """A cost component: best estimate plus its spread, both in basis points.

    Spread is not decoration. A single number understates bad days, and the
    sizing logic that consumes this needs to see the tail.
    """
    bps: float
    spread_bps: float = 0.0

    def __post_init__(self):
        if self.bps < 0:
            raise CostRegistryMisuse("cost cannot be negative")
        if self.spread_bps < 0:
            raise CostRegistryMisuse("spread cannot be negative")


@dataclass(frozen=True)
class UnresolvedComponent:
    """A cost component that applies but whose rate is not yet knowable.

    Distinct from absent (`None`, the component does not apply to this
    instrument) and from `Amount(0.0)` (the component applies and has been
    measured at zero). Fix 2 §7 is explicit that the purification exclusion is
    "a gap disclosure, not a zero", and Apex can already tell the two apart:
    `InstrumentSpec.purification_required` says whether the component applies,
    while the rate awaits a Sharia ruling.

    An unresolved component contributes nothing to `total_bps` — there is no
    number to contribute — and always contributes a line to `exclusions`.
    """
    reason: str


Component = Union[Amount, UnresolvedComponent]


@dataclass(frozen=True)
class RegistryCostEstimate:
    """What a lookup returns. Every field populated or the lookup failed."""
    commission: Amount
    spread_cost: Amount
    slippage: Amount
    market_impact: Amount
    transaction_tax: Amount
    fx_conversion: Amount
    custody_platform: Amount
    purification: Optional[Component]   # None = N/A; Unresolved = awaiting ruling

    schedule_id: str
    schedule_version: str
    venue: str
    instrument_id: str
    account_class: str
    liquidity_role: str
    effective_from: date
    recorded_at: date
    as_of: date
    resolved_at: date
    side: str
    size_usd: float
    stated_gaps: tuple = ()

    # NOTE: there are deliberately no borrow_cost or financing_cost fields.
    # Adding one requires editing this class, which requires a review.

    @property
    def components(self) -> dict:
        d = {"commission": self.commission, "spread_cost": self.spread_cost,
             "slippage": self.slippage, "market_impact": self.market_impact,
             "transaction_tax": self.transaction_tax,
             "fx_conversion": self.fx_conversion,
             "custody_platform": self.custody_platform}
        if isinstance(self.purification, Amount):
            d["purification"] = self.purification
        return d

    @property
    def total_bps(self) -> float:
        return sum(a.bps for a in self.components.values())

    @property
    def total_spread_bps(self) -> float:
        """Independent components, so spreads combine in quadrature."""
        return math.sqrt(sum(a.spread_bps ** 2 for a in self.components.values()))

    @property
    def exclusions(self) -> list:
        out = list(self.stated_gaps)
        if isinstance(self.purification, UnresolvedComponent):
            out.append(self.purification.reason)
        return out

    @property
    def source_values(self) -> dict:
        """Itemised provenance, for the run record's `cost_source_values`.

        Every number the estimate is built from, keyed by component, so a
        recorded decision can be re-derived without the registry object.
        """
        out = {k: {"bps": v.bps, "spread_bps": v.spread_bps}
               for k, v in self.components.items()}
        if isinstance(self.purification, UnresolvedComponent):
            out["purification"] = {"status": "unresolved",
                                   "reason": self.purification.reason}
        elif self.purification is None:
            out["purification"] = {"status": "not_applicable"}
        return out

    def summary(self) -> str:
        lines = [f"{self.total_bps:.1f}bp total (spread {self.total_spread_bps:.1f}bp)"]
        for k, v in self.components.items():
            lines.append(f"    {k:<18}{v.bps:>7.1f}bp  +/-{v.spread_bps:.1f}")
        for e in self.exclusions:
            lines.append(f"    EXCLUDED: {e}")
        return "\n".join(lines)


# ------------------------------------------------------------------ schedules

@dataclass
class CostSchedule:
    """One fee arrangement, valid over a date range, known from a date.

    effective_from/to  — when this fee applied in the world.
    recorded_at        — when Apex learned of it. A schedule learned after a
                         decision was made was not available to that decision.
    """
    schedule_id: str
    version: str
    venue: str
    account_class: str
    instrument_id: str
    liquidity_role: str
    effective_from: date
    effective_to: Optional[date]
    recorded_at: date

    commission_bps: float
    commission_flat_usd: float
    spread_bps: float
    spread_spread_bps: float
    slippage_bps: float
    slippage_spread_bps: float
    impact_coefficient: float          # impact_bps = coeff * sqrt(size_usd/1000)
    transaction_tax_bps: float
    fx_conversion_bps: float
    custody_annual_bps: float
    typical_hold_days: float

    stated_gaps: tuple = ()

    def covers(self, as_of: date, known_by: date) -> bool:
        if as_of < self.effective_from:
            return False
        if self.effective_to is not None and as_of >= self.effective_to:
            return False
        return self.recorded_at <= known_by

    def price(self, side: str, size_usd: float) -> dict:
        if size_usd <= 0:
            raise CostRegistryMisuse("size must be positive")
        flat_bps = (self.commission_flat_usd / size_usd) * 10_000
        impact = self.impact_coefficient * math.sqrt(size_usd / 1000.0)
        custody = self.custody_annual_bps * (self.typical_hold_days / 365.0)
        tax = self.transaction_tax_bps if side == "BUY" else 0.0
        return {
            "commission": Amount(self.commission_bps + flat_bps),
            "spread_cost": Amount(self.spread_bps, self.spread_spread_bps),
            "slippage": Amount(self.slippage_bps, self.slippage_spread_bps),
            "market_impact": Amount(impact, impact * 0.5),
            "transaction_tax": Amount(tax),
            "fx_conversion": Amount(self.fx_conversion_bps),
            "custody_platform": Amount(custody),
        }


# ------------------------------------------------------------------- registry

PURIFICATION_UNRESOLVED = UnresolvedComponent(
    reason="purification cost not modelled — awaiting Sharia ruling (Fix 2 §7)"
)


class CostRegistry:
    def __init__(self):
        self._schedules: list = []
        self._lookups: list = []          # provenance trail, used by T2

    def register(self, s: CostSchedule) -> None:
        self._schedules.append(s)

    @property
    def schedules(self) -> list:
        return list(self._schedules)

    def resolve(self, *, instrument_id: str, venue_id: str, account_class: str,
                side: str, size_usd: float, as_of_timestamp: date,
                purification_required: bool = False,
                known_by: Optional[date] = None) -> RegistryCostEstimate:
        if side not in ("BUY", "SELL_TO_CLOSE"):
            raise CostRegistryMisuse(
                f"side must be BUY or SELL_TO_CLOSE, got {side!r}. "
                "Long-only spot: there is no short side.")
        if not isinstance(as_of_timestamp, date):
            raise CostRegistryMisuse(
                "as_of_timestamp date is required on every lookup")
        as_of = as_of_timestamp
        known_by = known_by or as_of

        matches = [s for s in self._schedules
                   if s.instrument_id == instrument_id
                   and s.venue == venue_id
                   and s.account_class == account_class
                   and s.covers(as_of, known_by)]

        if not matches:
            # Rule 1. This is the whole point.
            raise CostScheduleAbsent(
                f"No cost schedule for {instrument_id}/{venue_id}/{account_class} "
                f"as of {as_of} known by {known_by}. "
                "No default is applied and no nearest match is substituted.")
        if len(matches) > 1:
            raise CostRegistryMisuse(
                f"{len(matches)} schedules overlap for {instrument_id}/{venue_id} "
                f"at {as_of}: {[m.schedule_id + '@' + m.version for m in matches]}. "
                "Overlapping schedules are a registry defect, not a tie to break.")

        sch = matches[0]
        parts = sch.price(side, size_usd)
        est = RegistryCostEstimate(
            **parts,
            purification=PURIFICATION_UNRESOLVED if purification_required else None,
            schedule_id=sch.schedule_id, schedule_version=sch.version,
            venue=sch.venue, instrument_id=sch.instrument_id,
            account_class=sch.account_class, liquidity_role=sch.liquidity_role,
            effective_from=sch.effective_from, recorded_at=sch.recorded_at,
            as_of=as_of, resolved_at=known_by, side=side, size_usd=size_usd,
            stated_gaps=tuple(sch.stated_gaps),
        )
        self._lookups.append({
            "schedule": f"{sch.schedule_id}@{sch.version}", "as_of": as_of,
            "known_by": known_by, "total_bps": est.total_bps,
        })
        return est

    @property
    def lookup_trail(self) -> list:
        return list(self._lookups)


# ------------------------------------------------------------ date coercion

def as_of_date(ts) -> date:
    """Coerce a market event's `ts` into the `as_of_timestamp` a lookup needs.

    Accepts what Apex's event sources actually emit: an epoch float/int (live
    Kraken connector, CSV replay) or an ISO-8601 string (recorded fixtures and
    JSONL market-event files). Reads no clock — a missing `ts` raises rather
    than defaulting to today, which would silently make every historical
    lookup resolve against the newest schedule (Fix 2 §5.2, and the same
    wall-clock-fallback shape Milestone 3 closed elsewhere).
    """
    if ts is None:
        raise CostRegistryMisuse(
            "market event has no 'ts'; cost cannot be resolved point-in-time")
    if isinstance(ts, datetime):
        return ts.date()
    if isinstance(ts, date):
        return ts
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).date()
    if isinstance(ts, str):
        text = ts.strip()
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
        except ValueError:
            pass
        try:
            return datetime.fromtimestamp(float(text), tz=timezone.utc).date()
        except ValueError as exc:
            raise CostRegistryMisuse(
                f"cannot interpret ts {ts!r} as a timestamp") from exc
    raise CostRegistryMisuse(f"cannot interpret ts {ts!r} as a timestamp")


# ----------------------------------------------------------------- schedules

# The one measured schedule Apex has. Everything else raises, by design —
# Fix 2 §4.1: absence of a schedule is a stated gap, not something to fill
# with a house default.
#
# 40 bps/side taker was measured 2026-05-31 against real Kraken spot fills
# (two 0.0001 BTC market orders, lowest volume tier) — the same measurement
# `execution/fees.py` and `config/system.yaml`'s `round_trip_cost_bps: 80.0`
# record. 40 x 2 legs = the canonical 80 bps round trip.
KRAKEN_BTC_USD_MEASURED_2026_05_31 = date(2026, 5, 31)

_KRAKEN_STATED_GAPS = (
    "spread_cost, slippage and market_impact are not separately measured for "
    "Kraken BTC-USD; the schedule prices exchange commission only. The "
    "measurement note in config/system.yaml estimates all-in market-order cost "
    "at ~85-95bps, so the resolved figure is a floor, not a central estimate.",
)


def kraken_btc_usd_spot_taker() -> CostSchedule:
    return CostSchedule(
        schedule_id="KRAKEN_BTC_USD_SPOT_TAKER",
        version="1",
        venue="kraken",
        account_class="retail_spot",
        instrument_id="BTC-USD",
        liquidity_role="taker",
        effective_from=KRAKEN_BTC_USD_MEASURED_2026_05_31,
        effective_to=None,
        recorded_at=KRAKEN_BTC_USD_MEASURED_2026_05_31,
        commission_bps=40.0,
        commission_flat_usd=0.0,
        # Not zero because they were measured at zero — zero because they were
        # not measured. Declared in stated_gaps rather than guessed at.
        spread_bps=0.0,
        spread_spread_bps=0.0,
        slippage_bps=0.0,
        slippage_spread_bps=0.0,
        impact_coefficient=0.0,
        transaction_tax_bps=0.0,
        fx_conversion_bps=0.0,
        custody_annual_bps=0.0,
        typical_hold_days=0.0,
        stated_gaps=_KRAKEN_STATED_GAPS,
    )


def build_default_registry() -> CostRegistry:
    """The production registry: exactly one populated schedule, by design."""
    reg = CostRegistry()
    reg.register(kraken_btc_usd_spot_taker())
    return reg


def load_schedules(config: dict) -> CostRegistry:
    """Build a registry from configuration.

    Configuration is where a second venue's measured schedule goes when one
    exists. Until then the only conformant registry is the one above.
    """
    reg = CostRegistry()
    for row in config.get("schedules", []):
        reg.register(CostSchedule(**row))
    return reg
