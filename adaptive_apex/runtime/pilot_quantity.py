"""F268 / CL-1118, CL-1260 — a GBP pilot notional as a quantity the venue can take.

Read `research/R-F268-pilot-quantity.md` before changing a rule here.

THE GAP (R3). Both live senders sized a pilot as `notional_gbp / price`
(`scripts/t2_live_run.py` *"GBP~USD 1:1 a priori, conservative"*;
`scripts/loop_bars.py` `_live_sender`, the broker close). The price is in the
venue's own quote unit, so a pence-quoted LSE line got 1/100 of the pilot, an
HKD line about a tenth and a USD line about 0.8 of it, and no quantity was
rounded to the venue's volume increment. `runtime/sizing.SizingStage` rounds and
checks a minimum, and had no live caller.

WHAT THIS DOES, ONE FUNCTION FOR BOTH SENDERS (`pilot_quantity`):
1. **The listing's currency** from `research.cell_cost.listing_currency` (the
   registry first, then the exchange; the reader creation and T2's ADV already
   use). None declared: REFUSED by name.
2. **The price unit**, DECLARED per (venue, venue symbol) in
   `cost_registry.PRICE_UNITS_PER_LISTING_UNIT` (derived from the account's own
   IBKR what-ifs; never parsed off the ticker). A listing in a currency that
   venues quote in a MINOR unit (`MINOR_UNIT_CURRENCIES`: pence, cents, agorot)
   with no declared factor is REFUSED: pounds and pence cannot be told apart
   from the price, and guessing is a 100x error either way. Any other currency
   is quoted in its own unit (factor 1).
3. **GBP to the listing currency** at `testing.budget_estimator.cached_gbp_rate`,
   the daily cross ON OR BEFORE the decision day, carried dated (`FxRate`). No
   cross: REFUSED by name. **No staleness bound is applied**, and the rate's
   age in days is written on the record: `sizing.MAX_FX_RATE_AGE_DAYS` (one day,
   PROVISIONAL, UNMEASURED) would refuse every Monday order on a weekday cache,
   and choosing a live bound is a new number in a decision path (a ruling).
4. **The venue's volume increments**, where the ADAPTER declares them
   (`venue_increments`: Kraken `AssetPairs` `lot_decimals`, `ordermin`,
   `costmin`), through `SizingStage` (always DOWN; below the minimum SKIPPED,
   never inflated). Where the adapter declares none (IBKR today), the quantity
   is not rounded and the record says so: an invented increment would be a venue
   rule AMOS cannot observe (`sizing.py`, "DECLARED, NEVER INFERRED").
5. **The cash price** each sender gives `account_cash.entry_refusals`, in the
   currency of the cash it is compared with, so CL-1501's check changes with the
   quantity (its own module note: "The conversion is CL-1118's, and it changes
   both sides together"): Kraken's balance is the pair's QUOTE asset, so the
   price per unit in the listing currency; IBKR's `totalcashvalue` is the
   account's base, GBP (`execution.account_conversion.ACCOUNTS`), so the price
   per unit in GBP.

DETERMINISM: no clock; the decision day is threaded; no randomness (S8).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Tuple

#: The rule named on every sized record (`SizingVerdict.provenance`).
RULE_ID = "SIZING-PILOT-GBP-1"

#: Currencies whose listings venues commonly quote in a MINOR unit: GBP in
#: pence (GBX/GBp, the LSE), ZAR in cents (ZAc, the JSE), ILS in agorot (ILA,
#: the TASE). R1 — CHOSEN A PRIORI as a REFUSAL list, not a conversion: the
#: estate's own records show the GBP case (ISUS fill 7681.00 on a GBP 76.81
#: trade, STRATEGY_HISTORY §32; the IBKR what-ifs behind
#: `PRICE_UNITS_PER_LISTING_UNIT`). A listing here with no declared factor is
#: refused; it can only make the senders refuse more, never size more.
MINOR_UNIT_CURRENCIES = frozenset({"GBP", "ZAR", "ILS"})

#: The venues whose account cash is held in the order's QUOTE asset
#: (`account_cash.available_cash`: Kraken reads the pair's quote balance).
#: Every other venue's cash is compared in GBP (IBKR `totalcashvalue`, base GBP).
QUOTE_ASSET_CASH_VENUES = frozenset({"kraken"})


@dataclass(frozen=True)
class PilotQuantity:
    """A sized pilot, or the reason it was refused. `record` goes on the order's
    SUBMIT_INTENT so every figure it stands on can be re-examined."""
    quantity: Optional[float]
    refused: Optional[str]
    cash_price: Optional[float] = None
    record: dict = field(default_factory=dict)


#: Vendor suffixes whose price is a PAIR's rate (`.FOREX` quote currency per base
#: unit; `.CC` quote currency per coin): a rate is quoted in the major unit, so
#: the minor-unit refusal does not apply (CHFZAR is rand per franc, not cents).
_PAIR_SUFFIXES = ("FOREX", "CC")


def _pair_quoted(instrument: str) -> bool:
    s = str(instrument)
    return "." in s and s.rsplit(".", 1)[-1].upper() in _PAIR_SUFFIXES


def _refuse(why: str, record: dict) -> PilotQuantity:
    return PilotQuantity(None, f"CL-1118: {why}", None, dict(record, refused=why))


def price_units(instrument: str, venue: str) -> Tuple[Optional[float], str]:
    """(price units per listing-currency unit, basis), or (None, why) where it is
    undeclared. Looked up by the vendor name, then by the venue's own name."""
    from adaptive_apex.execution.cost_registry import PRICE_UNITS_PER_LISTING_UNIT
    names = [str(instrument)]
    try:
        from adaptive_apex.execution.venue_symbol import venue_symbol
        names.append(venue_symbol(instrument, venue))
    except Exception:                                   # noqa: BLE001  an unplaceable name
        pass
    for n in names:
        f = PRICE_UNITS_PER_LISTING_UNIT.get((str(venue), n))
        if f is not None:
            return float(f), f"declared for ({venue}, {n}) in cost_registry.PRICE_UNITS_PER_LISTING_UNIT"
    return None, f"no price unit is declared for ({venue}, {' / '.join(dict.fromkeys(names))})"


def venue_increments(adapter, venue: str, vsym: str, price_quote: Optional[float] = None):
    """(VenueIncrements or None, basis) as the ADAPTER declares them for the venue
    symbol. An adapter with no `volume_increments` declares none. A declared
    `costmin` (quote currency) is folded into the minimum as costmin / price."""
    from adaptive_apex.runtime.sizing import VenueIncrements
    read = getattr(adapter, "volume_increments", None)
    if read is None:
        return None, f"{venue}: the adapter declares no volume increments; the quantity is not rounded"
    try:
        got = read(vsym)
    except Exception as exc:                            # noqa: BLE001
        return None, (f"{venue}: the volume increments could not be read "
                      f"({type(exc).__name__}: {str(exc)[:100]}); the quantity is not rounded")
    if not got:
        return None, f"{venue}: no volume increments declared for {vsym}; the quantity is not rounded"
    mult = got.get("lot_multiplier", 1)
    if mult not in (None, 1, 1.0, "1"):
        raise ValueError(f"{venue} {vsym}: lot_multiplier {mult!r}: the volume unit is not the base asset")
    lot = 10.0 ** -int(got["lot_decimals"])
    minimum = float(got.get("ordermin") or 0.0)
    basis = f"{venue} {vsym}: lot 1e-{int(got['lot_decimals'])}, ordermin {minimum:g}"
    costmin = got.get("costmin")
    if costmin not in (None, "") and price_quote:
        by_cost = float(costmin) / float(price_quote)
        if by_cost > minimum:
            minimum = by_cost
        basis += f", costmin {float(costmin):g} (quote) = {by_cost:.6g} at {float(price_quote):g}"
    return VenueIncrements(instrument=vsym, venue=venue, lot_size=lot,
                           venue_minimum=minimum), basis


def pilot_quantity(*, instrument: str, venue: str, notional_gbp, price,
                   decision_day: str, cache_dir, increments=None,
                   increments_basis: str = "", adapter=None,
                   vsym: Optional[str] = None) -> PilotQuantity:
    """The pilot's quantity: GBP notional -> listing currency -> the venue's
    price unit -> units of the instrument, rounded where the venue declares an
    increment. Refused by name at the first input that is missing.

    `increments` given are used as they are; otherwise, with an `adapter`, they
    are read from it for `vsym` (the venue's name) at this order's quote price."""
    from adaptive_apex.research.cell_cost import listing_currency
    from adaptive_apex.runtime.sizing import FxRate, SizingStage
    from adaptive_apex.testing.budget_estimator import cached_gbp_rate
    day = str(decision_day or "")[:10]
    rec = {"rule": RULE_ID, "notional_gbp": notional_gbp, "price": price, "decision_day": day}
    try:
        n, px = float(notional_gbp), float(price)
    except (TypeError, ValueError):
        return _refuse(f"notional {notional_gbp!r} or price {price!r} is not a number", rec)
    if not (math.isfinite(n) and math.isfinite(px)) or n <= 0 or px <= 0:
        return _refuse(f"notional {n!r} and price {px!r} must be finite and positive", rec)

    ccy, ccy_basis = listing_currency(instrument)
    rec.update(currency=ccy, currency_basis=ccy_basis)
    if not ccy:
        return _refuse(f"no listing currency for {instrument}: {ccy_basis}", rec)

    units, units_basis = price_units(instrument, venue)
    if units is None:
        if ccy in MINOR_UNIT_CURRENCIES and not _pair_quoted(instrument):
            return _refuse(f"{instrument} lists in {ccy}, which venues quote in a minor unit, "
                           f"and {units_basis}: pence and pounds cannot be told apart", rec)
        units, units_basis = 1.0, f"{ccy} is quoted in its own unit"
    rec.update(price_units=units, price_units_basis=units_basis)

    fx, fx_why = cached_gbp_rate(ccy, on=day, cache_dir=cache_dir)
    if fx is None:
        return _refuse(f"no GBP rate for {ccy} on or before {day}: {fx_why}", rec)
    age = SizingStage._staleness_days(fx.as_of, day)
    rec.update(fx_pair=fx.pair, fx_rate=fx.rate, fx_as_of=fx.as_of, fx_age_days=age,
               fx_basis=fx_why)
    if age is None or age < 0:
        return _refuse(f"the {fx.pair} rate as at {fx.as_of!r} cannot be read against {day!r}", rec)

    price_ccy = px / units                    # listing currency per unit of the instrument
    raw = (n / fx.rate) / price_ccy
    rec.update(notional_listing=n / fx.rate, quantity_unrounded=raw)
    cash_price = price_ccy if str(venue) in QUOTE_ASSET_CASH_VENUES else price_ccy * fx.rate
    rec.update(cash_price=cash_price,
               cash_currency=(ccy if str(venue) in QUOTE_ASSET_CASH_VENUES else "GBP"))

    if increments is None and adapter is not None:
        try:
            increments, increments_basis = venue_increments(
                adapter, str(venue), str(vsym or instrument), price_quote=price_ccy)
        except (KeyError, TypeError, ValueError) as exc:
            return _refuse(f"the venue's volume increments cannot be used: {exc}", rec)
    if increments is None:
        rec.update(increments=None, increments_basis=increments_basis or
                   f"{venue}: no volume increments declared; the quantity is not rounded")
        return PilotQuantity(raw, None, cash_price, rec)
    v = SizingStage(rule_id=RULE_ID).size(computed_qty=raw, increments=increments,
                                          decision_date=day, fx=None)
    rec.update(increments={"lot_size": increments.lot_size,
                           "venue_minimum": increments.venue_minimum},
               increments_basis=increments_basis, provenance=v.provenance)
    if not v.sizeable:
        return _refuse(f"{v.reason}: {v.detail.get('basis', '')}", rec)
    rec.update(quantity=v.rounded_qty)
    return PilotQuantity(v.rounded_qty, None, cash_price, rec)
