r"""`per_share_v1` — per share, with a minimum, a maximum, and regulators.

`G05 CP-FEE-ADAPTERS` (ledger addendum 363 step 3: *"per-share, minimum, cap,
venue, regulatory legs, lifted unchanged from `CostSchedule.price()`. Pin:
identical output to the current registry for all four US equities, so the lift
provably changes no number."*)

FOUR registered schedules use this form, all IBKR US equities on the TIERED plan
— AMD.US, CHRW.US, AIQUY.US, ATEYY.US (registered 2026-09-22, ledger addendum
325).

THE FORM, AND WHY IT IS NOT A RATE
====================================
Five terms, and only the first is what most cost models assume a commission is:

      per-share commission     rate x shares
      a per-order MINIMUM      applied to the commission alone
      a MAXIMUM as a fraction  of trade value, applied after the minimum
      venue per-share          exchange remove-liquidity plus clearing, and
                               NOT subject to the minimum or the maximum
      sell-side regulators     SEC Section 31 as bps of value, plus FINRA TAF
                               per share with a per-trade CAP

**The minimum and the maximum make the cost non-linear in size, and the order
of their application is load-bearing.** `CostSchedule.price()` applies the
minimum FIRST and the maximum SECOND, so at a small notional the minimum can
exceed the maximum and the maximum wins. That is reproduced here exactly rather
than tidied: addendum 325's own finding is that per-unit cost varies **95.3x**
across realistic sizes for AMD, so any reordering shows up as a real number
moving.

THE ARITHMETIC IS LIFTED VERBATIM, IN ORDER
=============================================
      shares = size_usd / share_price_usd
      comm   = per_share * shares
      comm   = max(comm, minimum)        if minimum > 0
      comm   = min(comm, max_frac*size)  if max_frac > 0
      comm  += venue_per_share * shares
      per_share_bps = comm / size_usd * 1e4
      SELL: taf = taf_per_share * shares; capped; then
            sell_regulatory_bps + taf / size_usd * 1e4

IEEE-754 addition is not associative and this build's pin is that it changes no
number, so the term order above is preserved and
`scripts/mc_venue_fee_adapters.py` asserts bit-identity against a frozen copy of
the pre-refactor arithmetic over random worlds.

THE SHARE PRICE IS REQUIRED, AND THAT IS THE REGISTRY'S RULE NOT A CONVENIENCE
===============================================================================
A per-share fee at an unknown price is not a number. `CostRegistryMisuse` is
raised rather than a zero returned, which is the registry's no-silent-zero rule
and is why the T2 dial reads ABSENT with a reason instead of a free trade.
"""
from __future__ import annotations

from typing import Optional

from .venue_fee_adapter_base import (
    PER_SHARE_FIELDS, PER_SHARE_FORM, FeeQuote, VenueFeeAdapter,
)


class PerShareFeeAdapter(VenueFeeAdapter):
    """Commission = per-share, floored, capped, plus venue and regulator legs."""

    form = PER_SHARE_FORM
    consumes = PER_SHARE_FIELDS

    def quote(self, schedule, *, side: str, size_usd: float,
              share_price_usd: Optional[float] = None) -> FeeQuote:
        self.check_consumes(schedule)
        if share_price_usd is None or share_price_usd <= 0:
            # Imported here rather than at module scope: `cost_registry`
            # imports the factory, so a top-level import would be a cycle.
            from .cost_registry import CostRegistryMisuse
            raise CostRegistryMisuse(
                f"{schedule.schedule_id}@{schedule.version} prices per share: a "
                "positive share price is required (no silent zero)")

        shares = size_usd / share_price_usd
        comm = schedule.commission_per_share_usd * shares
        floored = False
        capped = False
        if schedule.commission_min_usd > 0:
            if schedule.commission_min_usd > comm:
                floored = True
            comm = max(comm, schedule.commission_min_usd)
        if schedule.commission_max_frac > 0:
            ceiling = schedule.commission_max_frac * size_usd
            if ceiling < comm:
                capped = True
            comm = min(comm, ceiling)
        comm += schedule.venue_per_share_usd * shares
        per_share_bps = comm / size_usd * 1e4

        sell_regulatory_bps = 0.0
        taf_usd = 0.0
        taf_capped = False
        if side == "SELL_TO_CLOSE":
            taf_usd = schedule.sell_regulatory_per_share_usd * shares
            if schedule.sell_regulatory_cap_usd > 0:
                if schedule.sell_regulatory_cap_usd < taf_usd:
                    taf_capped = True
                taf_usd = min(taf_usd, schedule.sell_regulatory_cap_usd)
            sell_regulatory_bps = (schedule.sell_regulatory_bps
                                   + taf_usd / size_usd * 1e4)

        return FeeQuote(
            commission_bps=per_share_bps,
            sell_regulatory_bps=sell_regulatory_bps,
            form=self.form,
            trace={
                "form": self.form,
                "side": side,
                "size_usd": size_usd,
                "share_price_usd": share_price_usd,
                "shares": shares,
                "commission_usd": comm,
                # WHICH TERM BOUND THE COST. At GBP 77 notional a flat
                # minimum dominated and the schedule's stated gaps say the
                # figure is only correct at one notional; these two flags are
                # how a reader of the trace sees that without re-deriving it.
                "minimum_applied": floored,
                "maximum_applied": capped,
                "taf_usd": taf_usd,
                "taf_capped": taf_capped,
            },
        )
