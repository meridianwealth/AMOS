r"""What a trade outside the account's own currency pays to CONVERT — F93 / CL-330.

Read `research/R-F93-fx-conversion-build.md` before changing a rule here, and
`research/R-F93-fx-conversion-uncharged.md` for the rulings' own evidence.

THE GAP, NAMED (R3)
===================
`CostSchedule.fx_conversion_bps` read 0.0 on every schedule in
`execution/cost_registry.py`, and creation computed one conversion a leg for a
non-US equity and did NOT charge it (`cell_cost.CHARGE_FX_CONVERSION = False`,
R-CL282-2). The IBKR account is a CASH account in GBP (its own what-if: *"you
are using a cash account"*, *"Available settled cash converted to base:
4987.67 GBP"*, `data/health/ibkr_cost_previews.jsonl`), so every buy of a name
listed in another currency pays a currency conversion that no cost source
charged: up to 29.8 bps a round trip at GBP 1,000 (prod-e0's simulation).

WHAT IS RULED (Hussain, relayed by amos-assistant)
=================================================
* **838** — charge it in creation AND the registry in one act, sized to the
  order, wherever the listing is not in pounds, on the account's ACTUAL route.
* **839** — proceeds of a non-GBP close are HELD in that currency and converted
  back only to rebalance. So a close pays no conversion, and a buy that a held
  balance covers pays none either.
* **841, corrected by 844** — AutoFX is not a switch. The account's own field
  reads `autoFx` false; Hussain, after speaking to IBKR, reports it is on. Under
  R4 (a) that contradiction is the finding, and a real fill settles it.
* **908** — R-F93-1 RULED against (Hussain, *"yes"*, 2026-10-26): the account
  is a cash account and AutoFX is on automatically in cash accounts, so the
  ROUTE IS AUTOFX. A buy is charged AutoFX's 3 bps, no explicit order is
  placed, and the larger-of-two rule and its band are retired. The `autoFx`
  field still reads false: recorded as a contradiction, and the first real
  non-GBP fill read against the mid is the check.
* **920** — CL-398 RULED (Hussain, *"yes"*, 2026-10-26): the Kraken account
  holds GBP and no dollars, so each BUY of a USD-quoted Kraken pair is charged
  Kraken's FX-pair rate, 0.20%, for the GBP-to-USD trade. Proceeds stay in
  dollars, so a close adds nothing. The spread is unpublished, so it is a FLOOR.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
==============================================
1. **THE CONVERSION IS A PROPERTY OF THE ACCOUNT, NOT OF A FEE SCHEDULE.** One
   declared record per (venue, account class) — base currency, route, what
   happens to proceeds, when the estate learned it — and ONE function, `leg`,
   that the registry calls at lookup and creation calls for every source it
   charges. Nothing else computes a conversion.
2. **SIZE-AWARE.** An explicit order is priced by the registry's OWN fx
   builder on its minimum form (`fx_cross_ibkr_interim`, `minimum_form`, the
   fee adapter): max(USD 2.00, 0.20 bps x value), so it is about 15 bps at GBP
   1,000 and 1.5 at GBP 10,000. A flat bps field is right at one size only.
3. **THE ROUTE IS READ FROM THE RECORD.** The IBKR record's route is AUTOFX
   (ruling 908). Built under addendum 887, the record read UNSETTLED and was
   charged at the larger of its two prices (`R-F93-1`, provisional); 908
   retired that rule. The UNSETTLED branch stays in `leg` only as the
   ONE-WORD REVERT: set the record's `route` back and the old charge returns.
   A buy whose asset class AutoFX is not known to cover (an FX cross, a
   metal) still converts by an explicit order.
4. **A CORRECTION, NOT A CHANGE.** The account converted all along; the estate
   did not know. The leg applies to every valid-time date but only to a lookup
   whose `known_by` has reached `IBKR_ACCOUNT_RECORDED`, so "what did we believe
   then" stays answerable (`R-COST-CORRECTIONS`).
5. **AN UNREAD ACCOUNT IS A STATED GAP, NEVER A BARE ZERO.** Built under
   addendum 887 for Kraken, whose practice was then unread. Since ruling 920
   Kraken is a READ account: an explicit GBP/USD order at the venue's own
   flat rate (`explicit_rate_bps`), its unpublished spread carried as the
   leg's stated gap (`explicit_gap`). The rule stands for any record that is
   unread.
6. **A HELD ROUTE** (`ROUTE_HELD`) is an account that holds the listing
   currency: no buy converts. It is the one-word revert for Kraken if the
   account later holds dollars.

DETERMINISM: no clock; `known_by` is threaded by the caller; no randomness.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from typing import Optional

#: ONE SWITCH for the registry AND creation together (838: "in one act"). It
#: replaces `cell_cost.CHARGE_FX_CONVERSION`, which could flip creation alone.
CONVERSION_CHARGED = True

ROUTE_EXPLICIT = "EXPLICIT"      # a separate FX order before the buy
ROUTE_AUTOFX = "AUTOFX"          # IBKR converts at the buy, inside the rate
ROUTE_UNSETTLED = "UNSETTLED"    # the owners disagree; a fill settles it
ROUTE_HELD = "HELD"              # the account holds the listing currency
ROUTES = (ROUTE_EXPLICIT, ROUTE_AUTOFX, ROUTE_UNSETTLED, ROUTE_HELD)

PROCEEDS_HOLD = "HOLD"                   # ruling 839 (a)
PROCEEDS_CONVERT_BACK = "CONVERT_BACK"   # 839 (b), kept as the twin
PROCEEDS = (PROCEEDS_HOLD, PROCEEDS_CONVERT_BACK)

#: AutoFX's markup. R1 — PRIMARY: IBKR `commissions-spot-currencies.php`,
#: saved and hashed by prod-e0 under `artifacts/f93_fx_conversion_2026-10-20/`:
#: *"IB will typically add or subtract (at its discretion) 0.03% to the exchange
#: rate ... IB does not separately charge a commission on these auto-conversion
#: trades"*. A TYPICAL figure, not a bound: the first real AutoFX buy is to be
#: measured against the mid (a stated gap on every AutoFX leg).
AUTOFX_MARKUP_BPS = 3.0

#: Kraken's FX-pair rate (ruling 920) is declared in the registry, the one
#: place a cost rate lives; its R1 basis is beside it there.
from adaptive_apex.execution.cost_registry import KRAKEN_FX_PAIR_TAKER_BPS  # noqa: E402

#: The currencies that are the account's own at a fixed ratio: pence are GBP.
_SAME = {("GBX", "GBP"), ("GBP", "GBX")}


@dataclass(frozen=True)
class AccountCurrency:
    """What one (venue, account class) holds and how it converts."""
    venue: str
    account_class: str
    base_currency: str           # "" = UNREAD
    route: str
    proceeds: str
    #: the asset classes AutoFX can convert for; elsewhere the route is explicit
    autofx_classes: tuple
    #: transaction time: the day the estate LEARNED this
    recorded_at: date
    basis: str
    #: non-empty = the practice is unread; the leg is 0 and says why
    unread: str = ""
    #: the explicit order's flat rate at THIS venue, in bps; None = IBKR's own
    #: fx builder on its minimum form (`explicit_order_bps`)
    explicit_rate_bps: Optional[float] = None
    #: the stated gap an explicit leg carries at this venue ("" = none)
    explicit_gap: str = ""


#: The day this record entered the estate (2026-10-26, F93's build).
IBKR_ACCOUNT_RECORDED = date(2026, 10, 26)

ACCOUNTS = {
    ("ibkr", "retail_spot"): AccountCurrency(
        venue="ibkr", account_class="retail_spot", base_currency="GBP",
        #: RULED AUTOFX (addendum 908). One-word revert: ROUTE_UNSETTLED.
        route=ROUTE_AUTOFX, proceeds=PROCEEDS_HOLD,
        #: IBKR Campus "Dual FX Display": AutoFX engages "only for cash accounts
        #: and only for buy orders"; the IBKR notice relayed in prod-e0's note
        #: speaks of settling a STOCK trade. ~~Its coverage of buying an FX cross
        #: or a metal is stated nowhere read, so those convert explicitly.~~
        #: RULED by Hussain, addendum 928 and its dated note of 2026-10-28
        #: (superseding 914): AutoFX covers EVERY non-GBP buy on this cash
        #: account, fx crosses and spot gold included, on IBKR FAQ 642225504
        #: ("only for cash accounts and only for buy orders", no instrument
        #: qualifier), saved under `artifacts/f93_fx_conversion_2026-10-28/`.
        #: The explicit order stays as the price of a conversion a person places
        #: (the EXPLICIT route, a convert-back) and of a class not listed here.
        #: Known gap: the FAQ says AutoFX occurs "only on the equity segment";
        #: whether London spot gold sits there is on no page read - the first
        #: real XAUUSD and cross buys against the mid are the check (908).
        autofx_classes=("equity", "fx", "commodity"),
        recorded_at=IBKR_ACCOUNT_RECORDED,
        basis=("IBKR account ...019, read 2026-10-20 by prod-7a (read-only): a "
               "CASH account (tradingType STKCASH), base GBP, no foreign "
               "balance, acctProps.autoFx false, allowFXConv true; the "
               "account's own what-if says 'you are using a cash account'. "
               "Hussain after speaking to IBKR: AutoFX is on for cash accounts "
               "(addendum 844). Proceeds HELD (ruling 839 a). Route AUTOFX, "
               "RULED by Hussain (addendum 908: 'yes'), against the field; "
               "the first real non-GBP fill read against the mid is the check. "
               "Coverage: every non-GBP buy, fx crosses and spot gold included, "
               "RULED by Hussain (addendum 928, superseding 914) on IBKR FAQ "
               "642225504")),
    ("kraken", "retail_spot"): AccountCurrency(
        venue="kraken", account_class="retail_spot", base_currency="GBP",
        #: RULED (addendum 920). One-word revert if it holds dollars: ROUTE_HELD.
        route=ROUTE_EXPLICIT, proceeds=PROCEEDS_HOLD, autofx_classes=(),
        recorded_at=IBKR_ACCOUNT_RECORDED,
        basis=("Kraken account: holds GBP and no dollars (Hussain, addendum "
               "920: 'yes'), so a USD-quoted pair is bought after a GBP/USD "
               "order book trade at Kraken's FX-pair taker rate; proceeds held "
               "in dollars (a convert-back is a second order, charged only "
               "under CONVERT_BACK). Balances not read; fault CL-398 (F93)"),
        explicit_rate_bps=KRAKEN_FX_PAIR_TAKER_BPS,
        explicit_gap=("CONVERSION CHARGED AT A FLOOR: Kraken's FX-pair taker "
                      "fee (0.20%, its $0+ tier) only; the GBP/USD book's spread "
                      "is unpublished and unmeasured (ruling 920)")),
}


@dataclass(frozen=True)
class ConversionLeg:
    """One leg's conversion, in bps of the ORDER's value."""
    bps: float
    band_bps: float
    route: str
    note: str
    gap: str = ""


def _zero(note: str, gap: str = "") -> ConversionLeg:
    return ConversionLeg(0.0, 0.0, "", note, gap)


@lru_cache(maxsize=1)
def _explicit_schedule():
    """IBKR's explicit FX order as the registry itself prices it: the fx
    builder on the MINIMUM form (CL-300), spread zero. No figure is re-typed."""
    from adaptive_apex.execution.cost_registry import (
        fx_cross_ibkr_interim, minimum_form,
    )
    return minimum_form(fx_cross_ibkr_interim("CONVERSION.FOREX", 0.0))


def explicit_order_bps(order_usd: float, *, of_usd: Optional[float] = None) -> float:
    """One explicit FX order converting `order_usd`, in bps of `of_usd` (the
    trade it funds; default the order itself)."""
    from adaptive_apex.execution.venue_fee_factory import adapter_for
    s = _explicit_schedule()
    q = adapter_for(s).quote(s, side="BUY", size_usd=float(order_usd),
                             share_price_usd=None)
    bps = float(q.commission_bps)
    return bps * float(order_usd) / float(of_usd) if of_usd else bps


def explicit_rate_bps() -> float:
    """The explicit order's RATE (size-invariant part), 0.20 bps."""
    return float(_explicit_schedule().commission_bps)


def _explicit_bps(acct: AccountCurrency, order_usd: float, of_usd: float) -> float:
    """An explicit conversion order at THIS account's venue, in bps of `of_usd`."""
    if acct.explicit_rate_bps is not None:
        return float(acct.explicit_rate_bps) * float(order_usd) / float(of_usd)
    return explicit_order_bps(order_usd, of_usd=of_usd)


def same_currency(a: str, b: str) -> bool:
    return a == b or (a, b) in _SAME


def leg(*, venue: str, account_class: str, listing_currency: str,
        asset_class: str, side: str, size_usd: float, known_by: date,
        held_listing_usd: Optional[float] = None,
        account: Optional[AccountCurrency] = None) -> ConversionLeg:
    """The conversion one leg pays, in bps of `size_usd`.

    `held_listing_usd` is the balance already held in the listing currency, in
    USD. None means UNKNOWN, and the buy is then charged on its whole value -
    the upper bound ruling 839 names, and what creation and T2 (which hold no
    balance) must charge. `account` overrides the declared record (a planted
    world).
    """
    acct = account if account is not None else ACCOUNTS.get((venue, account_class))
    if acct is None:
        return _zero("no account record for this venue",
                     f"CONVERSION NOT CHARGED: no account currency record for "
                     f"{venue}/{account_class} (account_conversion.ACCOUNTS)")
    if known_by < acct.recorded_at:
        # what was believed then: no conversion was charged anywhere
        return _zero(f"known by {known_by}, before the account record "
                     f"({acct.recorded_at})")
    if not CONVERSION_CHARGED:
        return _zero("CONVERSION_CHARGED is off")
    if acct.unread:
        return _zero("account currency practice unread", acct.unread)
    if not listing_currency:
        return _zero("listing currency undeclared",
                     "CONVERSION NOT CHARGED: this schedule declares no listing "
                     "currency (cost_registry.LISTING_CURRENCY), so whether a "
                     "conversion applies cannot be read")
    if same_currency(listing_currency, acct.base_currency):
        return _zero(f"listed in {listing_currency}, the account's own currency")
    if acct.route == ROUTE_HELD:
        return _zero(f"the account holds {listing_currency} (route HELD)")
    size = float(size_usd)
    if size <= 0:
        raise ValueError("size must be positive")
    if side != "BUY":
        if acct.proceeds == PROCEEDS_HOLD:
            return _zero(f"proceeds held in {listing_currency} (ruling 839 a)")
        # AutoFX is buy-only, so a return leg is always an explicit order
        e = _explicit_bps(acct, size, size)
        return ConversionLeg(e, 0.0, ROUTE_EXPLICIT,
                             f"proceeds converted back {listing_currency}->"
                             f"{acct.base_currency} by an explicit order",
                             acct.explicit_gap)
    short = size if held_listing_usd is None else max(0.0, size - float(held_listing_usd))
    if short <= 0:
        return _zero(f"a held {listing_currency} balance covers the buy (ruling 839 a)")
    e = _explicit_bps(acct, short, size)
    a = AUTOFX_MARKUP_BPS * short / size
    autofx_can = asset_class in acct.autofx_classes
    whole = "" if held_listing_usd is None else f" (the {short:,.2f} USD not held)"
    if acct.route == ROUTE_EXPLICIT or not autofx_can:
        why = ("" if autofx_can else
               f"; AutoFX's coverage of a {asset_class or 'undeclared'} buy is "
               "stated nowhere read, so the explicit order")
        return ConversionLeg(e, 0.0, ROUTE_EXPLICIT,
                             f"{acct.base_currency}->{listing_currency} by an "
                             f"explicit order{whole}: {e:.4f} bps{why}",
                             acct.explicit_gap)
    if acct.route == ROUTE_AUTOFX:
        return ConversionLeg(a, 0.0, ROUTE_AUTOFX,
                             f"{acct.base_currency}->{listing_currency} by AutoFX"
                             f"{whole}: {a:.4f} bps (typical, at IBKR's discretion)",
                             "AutoFX's markup is IBKR's TYPICAL 0.03%, uncapped; "
                             "unmeasured until a real AutoFX buy is read against the mid. "
                             "Route RULED AutoFX (addendum 908) while the account's "
                             "autoFx field reads false: a contradiction the first "
                             "real non-GBP fill settles")
    # RETIRED by ruling 908 as the record's route. Kept only as the one-word
    # revert (the record's `route`), so the retired charge is reproducible.
    hi = max(e, a)
    return ConversionLeg(
        hi, abs(e - a), ROUTE_UNSETTLED,
        f"{acct.base_currency}->{listing_currency}, route UNSETTLED (R-F93-1): the "
        f"larger of an explicit order {e:.4f} and AutoFX {a:.4f} bps{whole}",
        "ROUTE UNSETTLED (addendum 844): the account's autoFx field reads false "
        "and IBKR told Hussain AutoFX is on; charged at the larger of the two "
        "routes until a real non-GBP fill shows which (R-F93-1, provisional)")


def round_trip_bps(*, venue: str, account_class: str, listing_currency: str,
                   asset_class: str, size_usd: float, known_by: date,
                   account: Optional[AccountCurrency] = None) -> ConversionLeg:
    """Both legs at one size, as creation charges a cell: the BUY with no held
    balance (unknown) plus the close. The band adds linearly (one route)."""
    b = leg(venue=venue, account_class=account_class,
            listing_currency=listing_currency, asset_class=asset_class,
            side="BUY", size_usd=size_usd, known_by=known_by, account=account)
    s = leg(venue=venue, account_class=account_class,
            listing_currency=listing_currency, asset_class=asset_class,
            side="SELL_TO_CLOSE", size_usd=size_usd, known_by=known_by,
            account=account)
    note = b.note if not s.bps else f"{b.note}; close: {s.note}"
    return ConversionLeg(b.bps + s.bps, b.band_bps + s.band_bps,
                         b.route or s.route, note,
                         b.gap or s.gap)
