r"""`notional_bps_min_v1` — a percentage of notional with a MINIMUM, which is
a FLOOR and never an addition.

`G37 CP-FEE-FLOOR` (2026-10-05, ledger addendum 573). **The third form this
estate's own code predicted:** `venue_fee_adapter_base.resolve_form` already
says of a row carrying both a notional commission and a per-share field that
*"a row using both is a third form"*, and raises `VenueFeeFormAmbiguous`
rather than guessing. This is that form.

WHY IT EXISTS — A MEASUREMENT, NOT A PREFERENCE
================================================
IBKR's own what-if arithmetic on account U-REDACTED, measured 2026-10-05 over
ISUS (conid 59731455, ISHARES MSCI USA ISLAMIC [LSEETF]) at eight sizes:

      qty    notional GBP      commission
        1          83.08    1.00 ... 1.06      the floor binds
       10         830.80    1.00 ... 1.06      the floor binds
       25       2,077.00    1.09 ... 1.15      5.25 - 5.54 bps
       36       2,990.88    1.57 ... 1.63      5.25 - 5.45 bps
       48       3,987.84    2.10 ... 2.16      5.27 - 5.42 bps
       54       4,486.32    2.36 ... 2.42      5.26 - 5.39 bps

Least squares on the six points above the floor gives **5.285 bps on both
bounds** with a zero intercept (-0.0087 and +0.0513) and a constant 0.06 GBP
band. So the venue charges

      commission = max( minimum , rate x notional )

**`notional_bps_v1` charges `rate + minimum/notional` instead** — the minimum
as an addition. Resolved against the registry at the same notionals, that
overstated ISUS commission by a near-constant +1.20 GBP, which is **2.15x at
GBP 2,077 falling to 1.50x at GBP 4,486** and unbounded as notional falls.

  **THE ERROR DIRECTION IS THE ADMITTING ONE**, which is why this form was
  measured and confirmed by the operator before it shipped rather than
  self-registered: a cost that was too high REFUSED cells, and correcting it
  lets them through. ISUS is the estate's only Sharia-screened equity, so
  every equity cell judged between 2026-07-31 and this date carried it.

THE ORDER OF OPERATIONS, AND WHY IT IS THIS ONE
================================================
The floor is applied in BPS SPACE, after the minimum is amortised over the
size being priced:

      floor_bps = (commission_min_usd / size_usd) * 10_000
      commission_bps = max(rate_bps, floor_bps)

That is `per_share_v1`'s own convention — *"the minimum FIRST and the maximum
SECOND, so at a small notional the minimum can dominate"* — and it is the only
order that reproduces the measurement: at GBP 830 the rate gives 0.44 GBP and
the venue charged 1.00, while at GBP 4,486 the rate gives 2.37 and the venue
charged 2.36. A sum would have charged 1.44 and 3.57.

**NO MAXIMUM IS MODELLED.** `per_share_v1` carries one because IBKR's US
per-share schedule caps at 1% of value; nothing in the measured LSE range
showed a cap, and inventing one would be a figure with no basis. A row of this
form carrying `commission_max_frac` is refused by `consumes`.

WHAT THIS FORM DOES NOT CAPTURE, STATED
========================================
* **The 0.06 GBP band.** IBKR returns a RANGE at every size, including on the
  floor (`1.00 ... 1.06`), and a `FeeQuote` carries one number. The quote's
  trace records that the figure is the range's LOWER bound, so a reader is not
  told a point estimate is the whole answer. Widening `FeeQuote` to a band is
  a change to every form and is not taken here.
* **The currency.** `commission_min_usd` is USD-named and the measured floor
  is **GBP 1.00**. ISUS v3 carries 1.30, the same USD convention ISUS v2 used
  for the same GBP 1.00, so the floor moves with GBPUSD and is exact only at
  1.30. That limitation is inherited rather than introduced, and closing it
  needs an FX-aware registry rather than a new adapter.
* **The sell side.** Every sell preview returned an em-dash because no ISUS
  position is held, so a sell would be a short. The 5.285 bps rate is
  **BUY-side only** and is not mirrored onto the sell leg by this adapter;
  `sell_regulatory_bps` stays 0.0, which is what the row declares.
"""
from __future__ import annotations

from typing import Optional

from .venue_fee_adapter_base import (
    NOTIONAL_MIN_FIELDS, NOTIONAL_MIN_FORM, FeeQuote, VenueFeeAdapter,
)


class NotionalBpsMinFeeAdapter(VenueFeeAdapter):
    """Commission = a rate on notional, floored at an amortised minimum."""

    form = NOTIONAL_MIN_FORM
    consumes = NOTIONAL_MIN_FIELDS

    def quote(self, schedule, *, side: str, size_usd: float,
              share_price_usd: Optional[float] = None) -> FeeQuote:
        self.check_consumes(schedule)
        # size_usd is validated by the caller (`CostSchedule.price` raises on
        # a non-positive size), the same assumption `notional_bps_v1` states.
        rate_bps = float(schedule.commission_bps)
        floor_bps = (float(schedule.commission_min_usd) / size_usd) * 10_000
        commission_bps = max(rate_bps, floor_bps)
        return FeeQuote(
            commission_bps=commission_bps,
            sell_regulatory_bps=0.0,
            form=self.form,
            trace={
                "form": self.form,
                "side": side,
                "size_usd": size_usd,
                "rate_bps": rate_bps,
                "min_usd": float(schedule.commission_min_usd),
                "floor_bps": floor_bps,
                # WHICH TERM IS DECIDING, recorded per quote. The whole defect
                # this form closes was a minimum that always contributed; here
                # it contributes only when it wins, and the trace says when.
                "floor_binds": floor_bps > rate_bps,
                # The crossover notional, so a reader can see where the
                # behaviour changes without re-deriving it.
                "crossover_usd": ((float(schedule.commission_min_usd)
                                   / rate_bps) * 10_000
                                  if rate_bps > 0 else None),
                # The published figure is the LOWER bound of the venue's own
                # returned range; see the module note.
                "band_not_modelled_usd": 0.06,
                "zero_commission": commission_bps == 0.0,
            },
        )
