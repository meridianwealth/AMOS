r"""`notional_bps_v1` — a percentage of notional, plus an optional flat fee.

`G05 CP-FEE-ADAPTERS` (ledger addendum 363 step 2, deviating from its
venue-keyed naming on the grounds recorded in `venue_fee_adapter_base`).

**EIGHT of the twelve registered schedules use this form, across TWO VENUES**
— Kraken spot crypto (BTC-USD v1 and v2, XRP-USD), IBKR's ISUS (v1 and v2) and
the three IBKR fx crosses. That is why the form and not the venue is the unit:
a `venue_fee_kraken.py` and a `venue_fee_ibkr.py` would each hold a copy of the
arithmetic below.

THE ARITHMETIC IS LIFTED, NOT REWRITTEN
=========================================
`CostSchedule.price()` computed, in this exact order:

      flat_bps = (commission_flat_usd / size_usd) * 10_000
      commission = commission_bps + flat_bps + per_share_bps

and `per_share_bps` is 0.0 for every schedule of this form. **The term order is
preserved deliberately**: IEEE-754 addition is not associative, and this build's
whole pin is that it changes no number. `scripts/mc_venue_fee_adapters.py`
asserts bit-identity against a frozen copy of the pre-refactor arithmetic over
random worlds, which is the only way the claim is worth anything — the twelve
registered rows are too few per form to sweep the input space.

WHAT THIS ADAPTER DOES NOT HOLD
=================================
**No rate, and no ladder.** Addendum 363 step 2 asks for the *"volume rung"*
here. It is not here, and the reason is on the record: addendum 360 struck its
own guess at the next rung because *"that public schedule does not apply to this
account"*. Every rate this adapter uses comes off the dated schedule row it is
handed. The account's own measured ladder is `G07 CP-FEE-STATE`.

**Maker is absent because the registry has no maker schedule.** Addendum 360
measured maker at 0.4000% against taker 0.8000% at today's rung and recorded
that *"the registry carries no maker schedule"*. That is a registration act with
a ruling behind it (crypto priced at MAKER is on the build order's STRUCK list —
TREND families need aggressive execution), so it is not this row's to add. This
adapter prices whatever `liquidity_role` the row it is given declares, which is
how a maker row would price the day one is registered, with no code change.
"""
from __future__ import annotations

from typing import Optional

from .venue_fee_adapter_base import (
    NOTIONAL_FIELDS, NOTIONAL_FORM, FeeQuote, VenueFeeAdapter,
)


class NotionalBpsFeeAdapter(VenueFeeAdapter):
    """Commission = a rate on notional, plus a flat fee amortised over size."""

    form = NOTIONAL_FORM
    consumes = NOTIONAL_FIELDS

    def quote(self, schedule, *, side: str, size_usd: float,
              share_price_usd: Optional[float] = None) -> FeeQuote:
        self.check_consumes(schedule)
        # size_usd is validated by the caller (`CostSchedule.price` raises on
        # a non-positive size). Asserted rather than re-checked, so there is
        # one refusal for one condition and not two that can disagree.
        flat_bps = (schedule.commission_flat_usd / size_usd) * 10_000
        commission_bps = schedule.commission_bps + flat_bps
        return FeeQuote(
            commission_bps=commission_bps,
            sell_regulatory_bps=0.0,
            form=self.form,
            trace={
                "form": self.form,
                "side": side,
                "size_usd": size_usd,
                "rate_bps": schedule.commission_bps,
                "flat_usd": schedule.commission_flat_usd,
                "flat_bps": flat_bps,
                # A flat fee is a RATE only at one notional. ISUS v2's own
                # stated gaps say so; surfaced per quote so a reader of the
                # trace sees which part of the figure is size-dependent.
                "flat_dominates": (flat_bps > schedule.commission_bps
                                   if schedule.commission_flat_usd else False),
                "zero_commission": commission_bps == 0.0,
            },
        )
