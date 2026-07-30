"""DEPRECATED — superseded by ``execution/cost_registry.py`` at Milestone 4.

This table is the pre-M4 cost source. It must not be reached from any live,
paper or research execution path: two cost sources for one number is R-002, the
defect this programme exists to close. Nothing imports it, and
``test_single_venue_discipline`` and ``test_cost_registry_conformance``'s T2
both hold that line.

It is kept, unimported, only so the superseded figures remain legible next to
the registry's measured ones. A venue appearing here confers nothing: pricing
requires a registered ``CostSchedule``, and its absence raises
``CostScheduleAbsent`` rather than falling back to anything below.

The ``coinbase`` entry was removed 2026-07-29 — it was never costed under M4,
never had an eligibility record, and its presence here let a hardcoded
``venue="coinbase"`` in ``run_paper_bot.py`` resolve a cost before M4 landed.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class FeeSchedule:
    venue: str
    maker_bps: float
    taker_bps: float


DEFAULT_FEE_SCHEDULES = {
    # "coinbase" removed 2026-07-29 — see the module docstring. Do not re-add a
    # venue here to make it tradeable; register a measured CostSchedule instead.
    "binance": FeeSchedule(venue="binance", maker_bps=10.0, taker_bps=10.0),
# Measured 2026-05-31 against real Kraken spot fills (lowest volume tier):
    # taker fee = 40 bps/side. Maker = 25 bps/side per Kraken's published
    # lowest-tier schedule (not yet independently measured). Previous values
    # (16/26) understated taker by 14 bps/side and were never validated.
    "kraken": FeeSchedule(venue="kraken", maker_bps=25.0, taker_bps=40.0),
    "ibkr": FeeSchedule(venue="ibkr", maker_bps=5.0, taker_bps=5.0),
    "paper_default": FeeSchedule(venue="paper_default", maker_bps=10.0, taker_bps=10.0),
}


class FeeEngine:
    def __init__(self, schedules=None):
        self.schedules = schedules or DEFAULT_FEE_SCHEDULES

    def get_schedule(self, venue: str) -> FeeSchedule:
        return self.schedules.get((venue or "").lower(), self.schedules["paper_default"])

    def get_fee_bps(self, venue: str, *, liquidity_role: str) -> float:
        schedule = self.get_schedule(venue)
        if liquidity_role in {"taker", "taker_like"}:
            return float(schedule.taker_bps)
        return float(schedule.maker_bps)

    def calc_fee_quote(
        self,
        venue: str,
        qty: float,
        price: float,
        *,
        liquidity_role: str,
    ) -> float:
        fee_bps = self.get_fee_bps(venue=venue, liquidity_role=liquidity_role)
        notional = float(qty) * float(price)
        return notional * fee_bps / 10000.0