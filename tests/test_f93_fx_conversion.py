"""F93 / CL-330: the currency conversion a non-GBP trade pays is charged by the
registry and by creation, from ONE function, on the account's route.

Rulings: 838 (charge it, both places, sized per trade), 839 (proceeds held),
841 corrected by 844 (the route is unsettled until a fill). R-F93-1 (provisional):
an unsettled route is charged at the larger of its two prices. 908 (2026-10-26)
RULED against it: the route is AutoFX, 3 bps on an equity buy; the unsettled
branch is kept only as the one-word revert (I5) and I11 pins the ruling. Evidence:
`research/R-F93-fx-conversion-build.md`, gate `scripts/mc_f93_fx_conversion.py`.
"""
import dataclasses
from datetime import date

import pytest

from adaptive_apex.execution import account_conversion as ac
from adaptive_apex.execution.cost_registry import (
    CostRegistry, CostRegistryMisuse, build_default_registry, isus_ibkr_measured,
    listing_currency_of,
)
from adaptive_apex.research import cell_cost as cl
from adaptive_apex.testing.cost_dial import resolve_cost_dial

KNOWN = date(2026, 10, 26)          # the account record's own date
BEFORE = date(2026, 10, 25)
IBKR = ("ibkr", "retail_spot")
PRICE = {"AMD.US": 150.0, "CHRW.US": 90.0, "AIQUY.US": 20.0, "ATEYY.US": 15.0,
         "SPY.US": 600.0}


def _resolve(reg, inst, side, size, known_by=KNOWN, **kw):
    return reg.resolve(instrument_id=inst, venue_id="ibkr" if inst not in
                       ("BTC-USD", "XRP-USD") else "kraken",
                       account_class="retail_spot", side=side, size_usd=size,
                       as_of_timestamp=known_by, known_by=known_by,
                       share_price_usd=PRICE.get(inst), **kw)


def _ibkr_instruments(reg, on=KNOWN):
    # *Dated 2026-11-04 (F128 / CL-504):* the sweeps below ask about a fixed date,
    # so they read the rows in force by it. Five names first registered on
    # 2026-11-04 raise `CostScheduleAbsent` here, correctly. What these sweeps
    # assert is pinned for those five on their own date, in
    # tests/test_cost_registry_cl504.py.
    return sorted({s.instrument_id for s in reg.schedules
                   if s.venue == "ibkr" and s.effective_from <= on})


def _leg(side="BUY", size=5000.0, ccy="USD", cls="equity", account=None, **kw):
    return ac.leg(venue="ibkr", account_class="retail_spot", listing_currency=ccy,
                  asset_class=cls, side=side, size_usd=size, known_by=KNOWN,
                  account=account, **kw)


def _account(**changes):
    return dataclasses.replace(ac.ACCOUNTS[IBKR], **changes)


# ── I1: a GBP name pays nothing, anywhere ───────────────────────────────────

@pytest.mark.parametrize("size", [100.0, 1331.0, 13309.0, 1e6])
def test_I1_a_GBP_listed_name_is_charged_no_conversion(size):
    reg = build_default_registry()
    for side in ("BUY", "SELL_TO_CLOSE"):
        assert _resolve(reg, "ISUS", side, size).fx_conversion.bps == 0.0
    assert cl.conversion_for_cell("SGLN.LSE", kind="equity", as_of=KNOWN)[0] == 0.0


def test_I1_plant_a_GBP_name_charged_is_caught():
    planted = _account(base_currency="USD")       # the plant: the wrong base
    assert _leg(ccy="GBP", account=planted).bps > 0


# ── I2: every non-GBP IBKR row is charged on the buy ────────────────────────

def test_I2_every_non_GBP_IBKR_schedule_is_charged_on_the_buy():
    reg = build_default_registry()
    for inst in _ibkr_instruments(reg):
        e = _resolve(reg, inst, "BUY", 5000.0)
        ccy = listing_currency_of(reg.row_for(e))
        assert ccy, f"{inst} declares no listing currency"
        if ccy == "GBP":
            assert e.fx_conversion.bps == 0.0, inst
        else:
            assert e.fx_conversion.bps > 0.0, inst


def test_I2_every_registered_instrument_declares_its_listing_currency():
    reg = build_default_registry()
    missing = sorted({s.instrument_id for s in reg._rows() if not listing_currency_of(s)})
    assert missing == []


# ── I3: size-aware ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("usd", [100.0, 500.0, 1331.0, 5000.0, 9999.0, 10000.0,
                                 13309.0, 1e5, 1e7])
def test_I3_the_explicit_leg_is_the_USD2_minimum_or_the_rate(usd):
    want = max(2.00 / usd * 1e4, 0.20)
    assert ac.explicit_order_bps(usd) == pytest.approx(want, rel=1e-12)
    # an explicit conversion order (one a person places). Re-pointed 2026-10-28:
    # ruling 928 (superseding 914) puts an fx cross on AutoFX by default, so the
    # explicit price is read on the EXPLICIT route, where it still applies.
    explicit = _account(route=ac.ROUTE_EXPLICIT)
    assert _leg(size=usd, ccy="ZAR", cls="fx", account=explicit).bps == pytest.approx(
        want, rel=1e-12)


def test_I3_plant_a_flat_bps_across_sizes_reads_differently():
    explicit = _account(route=ac.ROUTE_EXPLICIT)    # ruling 928: see I3 above
    small = _leg(size=1331.0, cls="fx", account=explicit).bps
    large = _leg(size=13309.0, cls="fx", account=explicit).bps
    assert small == pytest.approx(15.0263, abs=1e-3)
    assert large == pytest.approx(1.5027, abs=1e-3)
    assert small != large


# ── I4: creation and the registry agree ─────────────────────────────────────

def test_I4_creation_charges_exactly_the_registrys_conversion():
    reg = build_default_registry()
    n = cl.CREATION_NOTIONAL_USD
    for inst in _ibkr_instruments(reg):
        r = sum(_resolve(reg, inst, side, n).fx_conversion.bps
                for side in ("BUY", "SELL_TO_CLOSE"))
        kind = reg.row_for(_resolve(reg, inst, "BUY", n)).asset_class
        c = cl.conversion_for_cell(inst, kind=kind, as_of=KNOWN, registry=reg)[0] * 1e4
        assert c == pytest.approx(r, abs=1e-12), inst


def test_I4_the_registry_path_already_carries_it_through_T2s_oracle():
    rc = cl.registry_cost("AMD.US", as_of=KNOWN, share_price_usd=150.0)
    before = cl.registry_cost("AMD.US", as_of=BEFORE, share_price_usd=150.0)
    conv = cl.conversion_for_cell("AMD.US", kind="equity", as_of=KNOWN)[0]
    # the same as-of with the record known adds exactly the conversion
    later = resolve_cost_dial(instrument="AMD.US", on=BEFORE, known_by=KNOWN,
                              notional_usd=cl.CREATION_NOTIONAL_USD,
                              share_price_usd=150.0)
    assert later.at_notional["total_round_trip_bps"] / 1e4 == pytest.approx(
        before.round_trip + conv, abs=1e-12)
    assert rc.priced


# ── I5 / I7: the route ──────────────────────────────────────────────────────

def test_I5_an_EXPLICIT_account_never_charges_the_AutoFX_figure():
    for usd in (1331.0, 5000.0, 13309.0, 1e6):
        got = _leg(size=usd, account=_account(route=ac.ROUTE_EXPLICIT)).bps
        assert got == pytest.approx(ac.explicit_order_bps(usd), rel=1e-12)


def test_I5_UNSETTLED_charges_the_larger_route_with_the_gap_as_its_band():
    """RE-POINTED 2026-10-26 (ruling 908): the record's route is no longer
    UNSETTLED, so this reads a PLANTED unsettled account. It pins the one-word
    revert: set the route back and the retired larger-of-two charge returns."""
    unsettled = _account(route=ac.ROUTE_UNSETTLED)
    for usd in (1331.0, 5000.0, 6667.0, 13309.0):
        e, a = ac.explicit_order_bps(usd), ac.AUTOFX_MARKUP_BPS
        got = _leg(size=usd, account=unsettled)
        assert got.bps == pytest.approx(max(e, a), rel=1e-12)
        assert got.band_bps == pytest.approx(abs(e - a), rel=1e-12)
        assert got.route == ac.ROUTE_UNSETTLED and "R-F93-1" in got.gap


def test_I7_AutoFX_is_never_charged_on_a_sell():
    back = _account(route=ac.ROUTE_AUTOFX, proceeds=ac.PROCEEDS_CONVERT_BACK)
    s = _leg(side="SELL_TO_CLOSE", size=50000.0, account=back)
    assert s.route == ac.ROUTE_EXPLICIT
    assert s.bps == pytest.approx(ac.explicit_order_bps(50000.0), rel=1e-12)


# ── I6: ruling 839, proceeds held ───────────────────────────────────────────

def test_I6_a_buy_a_held_balance_covers_is_charged_nothing():
    assert _leg(size=5000.0, held_listing_usd=5000.0).bps == 0.0
    assert _leg(size=5000.0, held_listing_usd=9000.0).bps == 0.0


def test_I6_only_the_part_not_held_is_converted():
    got = _leg(size=5000.0, held_listing_usd=4000.0, account=_account(route=ac.ROUTE_EXPLICIT))
    assert got.bps == pytest.approx(2.00 / 5000.0 * 1e4, rel=1e-12)   # USD 2 on 1,000, of 5,000


def test_I6_a_close_is_charged_nothing_when_proceeds_are_held():
    assert _leg(side="SELL_TO_CLOSE").bps == 0.0
    reg = build_default_registry()
    assert _resolve(reg, "AMD.US", "SELL_TO_CLOSE", 1331.0).fx_conversion.bps == 0.0


def test_I6_twin_converting_back_charges_every_close():
    back = _account(proceeds=ac.PROCEEDS_CONVERT_BACK)
    for usd in (1331.0, 13309.0):
        assert _leg(side="SELL_TO_CLOSE", size=usd, account=back).bps == pytest.approx(
            ac.explicit_order_bps(usd), rel=1e-12)


def test_I6_the_registry_reads_a_held_balance():
    reg = build_default_registry()
    assert _resolve(reg, "AMD.US", "BUY", 5000.0,
                    held_listing_usd=5000.0).fx_conversion.bps == 0.0


# ── I8: a correction, not a change ──────────────────────────────────────────

def test_I8_a_lookup_known_before_the_record_charges_nothing_and_adds_no_gap():
    reg = build_default_registry()
    for inst in _ibkr_instruments(reg, on=BEFORE) + ["BTC-USD"]:
        e = _resolve(reg, inst, "BUY", 1331.0, known_by=BEFORE)
        assert e.fx_conversion.bps == 0.0
        assert tuple(e.stated_gaps) == tuple(reg.row_for(e).stated_gaps), inst


def test_I8_a_PAST_as_of_known_today_is_restated():
    reg = build_default_registry()
    e = reg.resolve(instrument_id="AMD.US", venue_id="ibkr", account_class="retail_spot",
                    side="BUY", size_usd=1331.0, as_of_timestamp=date(2026, 10, 1),
                    known_by=KNOWN, share_price_usd=150.0)
    assert e.fx_conversion.bps > 0


# ── I9: T2's dial ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("inst", ["AMD.US", "CHFZAR.FOREX", "XAUUSD.FOREX", "ISUS"])
def test_I9_the_rate_dial_stays_exactly_size_invariant(inst):
    dials = {resolve_cost_dial(instrument=inst, on=KNOWN, notional_usd=n,
                               share_price_usd=PRICE.get(inst)).dial_bps
             for n in (200.0, 1331.0, 5000.0, 13309.0, 250000.0)}
    assert len(dials) == 1


@pytest.mark.parametrize("inst", ["AMD.US", "CHFZAR.FOREX", "XAUUSD.FOREX", "ISUS"])
def test_I9_the_dial_and_flat_are_unchanged_and_the_conversion_sits_beside_them(inst):
    """The dial is "the quantity the paper twin charges", and paper charges no
    conversion: the leg moves no T2 threshold, and the all-in total carries it."""
    for n in (200.0, 1331.0, 13309.0):
        now = resolve_cost_dial(instrument=inst, on=BEFORE, known_by=KNOWN, notional_usd=n,
                                share_price_usd=PRICE.get(inst))
        was = resolve_cost_dial(instrument=inst, on=BEFORE, known_by=BEFORE, notional_usd=n,
                                share_price_usd=PRICE.get(inst))
        assert now.dial_bps == was.dial_bps
        for k in ("flat_round_trip_bps", "impact_round_trip_bps"):
            assert now.at_notional[k] == was.at_notional[k]
        conv = now.at_notional["conversion_round_trip_bps"]
        assert was.at_notional["conversion_round_trip_bps"] == 0.0
        assert now.at_notional["total_round_trip_bps"] == pytest.approx(
            was.at_notional["total_round_trip_bps"] + conv, abs=1e-9)
        assert (conv > 0) == (inst != "ISUS")


# ── I10: an unread account is a stated gap ──────────────────────────────────

def test_I10_Kraken_is_charged_its_FX_pair_rate_on_a_USD_buy_and_says_it_is_a_floor():
    """RE-POINTED 2026-10-26 (ruling 920, CL-398) from
    `test_I10_Kraken_is_charged_nothing_and_says_why`: the account holds GBP,
    so a USD-quoted pair's buy pays Kraken's FX-pair taker rate, a floor."""
    reg = build_default_registry()
    for usd in (100.0, 5000.0, 13309.0, 1e6):
        e = _resolve(reg, "BTC-USD", "BUY", usd)
        assert e.fx_conversion.bps == pytest.approx(ac.KRAKEN_FX_PAIR_TAKER_BPS, rel=1e-12)
        assert any("CONVERSION CHARGED AT A FLOOR" in g for g in e.stated_gaps)
    assert _resolve(reg, "BTC-USD", "SELL_TO_CLOSE", 5000.0).fx_conversion.bps == 0.0
    f, note = cl.conversion_for_cell("ACA-USD.CC", kind="crypto", as_of=KNOWN)
    assert f * 1e4 == pytest.approx(ac.KRAKEN_FX_PAIR_TAKER_BPS, rel=1e-12)
    assert "NOT MEASURED AT ZERO" not in note


def test_I10_plant_an_account_with_no_record_is_never_a_bare_zero():
    g = ac.leg(venue="nowhere", account_class="retail_spot", listing_currency="USD",
               asset_class="equity", side="BUY", size_usd=5000.0, known_by=KNOWN)
    assert g.bps == 0.0 and g.gap


# ── one owner ───────────────────────────────────────────────────────────────

def test_a_schedule_rate_beside_the_account_leg_is_refused():
    reg = CostRegistry()
    reg.register(dataclasses.replace(isus_ibkr_measured(), fx_conversion_bps=3.0))
    with pytest.raises(CostRegistryMisuse, match="charge it twice"):
        reg.resolve(instrument_id="ISUS", venue_id="ibkr", account_class="retail_spot",
                    side="BUY", size_usd=1000.0, as_of_timestamp=KNOWN)


def test_the_one_switch_turns_off_the_registry_and_creation_together(monkeypatch):
    monkeypatch.setattr(ac, "CONVERSION_CHARGED", False)
    reg = build_default_registry()
    assert _resolve(reg, "AMD.US", "BUY", 1331.0).fx_conversion.bps == 0.0
    assert cl.conversion_for_cell("AMD.US", kind="equity", as_of=KNOWN)[0] == 0.0
    assert not hasattr(cl, "CHARGE_FX_CONVERSION")


# ── I11: the route is RULED AutoFX (addendum 908) ───────────────────────────

def test_I11_the_IBKR_record_is_RULED_AutoFX():
    rec = ac.ACCOUNTS[IBKR]
    assert rec.route == ac.ROUTE_AUTOFX
    # ruling 928 (2026-10-28, superseding 914): every non-GBP buy is AutoFX's
    assert "908" in rec.basis and "928" in rec.basis
    assert rec.autofx_classes == ("equity", "fx", "commodity")


@pytest.mark.parametrize("usd", [100.0, 1331.0, 5000.0, 6667.0, 13309.0, 1e6])
def test_I11_an_equity_buy_is_charged_AutoFXs_3bps_with_no_band_at_every_size(usd):
    got = _leg(size=usd)
    assert got.bps == pytest.approx(ac.AUTOFX_MARKUP_BPS, rel=1e-12)
    assert got.band_bps == 0.0 and got.route == ac.ROUTE_AUTOFX
    assert "908" in got.gap and "autoFx field reads false" in got.gap


def test_I11_a_GBP_1000_buy_moves_from_15_bps_to_3():
    """The figure ruling 908 was restated with: USD 1,331 (GBP 1,000)."""
    now = _leg(size=1331.0).bps
    was = _leg(size=1331.0, account=_account(route=ac.ROUTE_UNSETTLED)).bps
    assert now == pytest.approx(3.0, rel=1e-12)
    assert was == pytest.approx(15.0263, abs=1e-3)


@pytest.mark.parametrize("usd", [100.0, 1331.0, 5000.0, 13309.0, 1e6])
def test_I11_an_fx_cross_or_metal_buy_is_charged_AutoFXs_3bps(usd):
    """RE-POINTED 2026-10-28 from
    `test_I11_an_fx_cross_or_metal_buy_still_converts_by_an_explicit_order`
    by ruling 928 and its dated note (Hussain, "yes"), which SUPERSEDES 914:
    IBKR FAQ 642225504 says AutoFX runs "only for cash accounts and only for
    buy orders", with no instrument qualifier, so a cross or spot gold buy pays
    AutoFX's 3 bps, no band, at every size; the explicit order is retired as a
    charge on these classes. Route R-F118-2 (a pin a ruling made stale)."""
    for cls in ("fx", "commodity"):
        got = _leg(size=usd, ccy="ZAR" if cls == "fx" else "USD", cls=cls)
        assert got.route == ac.ROUTE_AUTOFX
        assert got.bps == pytest.approx(ac.AUTOFX_MARKUP_BPS, rel=1e-12)
        assert got.band_bps == 0.0


def test_I11_a_class_no_ruling_covers_still_converts_by_an_explicit_order():
    """The not-covered branch outlives 928: a class AutoFX is not ruled for
    (here an undeclared one) still pays the explicit order and says why."""
    got = _leg(size=5000.0, cls="")
    assert got.route == ac.ROUTE_EXPLICIT
    assert got.bps == pytest.approx(ac.explicit_order_bps(5000.0), rel=1e-12)
    assert "stated nowhere read" in got.note


def test_I11_plant_the_one_word_revert_is_caught():
    reverted = _account(route=ac.ROUTE_UNSETTLED)
    assert _leg(size=1331.0, account=reverted).bps != pytest.approx(ac.AUTOFX_MARKUP_BPS)


# ── I10 (ruling 920): the Kraken account holds GBP ──────────────────────────

KRAKEN = ("kraken", "retail_spot")


def _kleg(side="BUY", size=5000.0, ccy="USD", account=None, **kw):
    return ac.leg(venue="kraken", account_class="retail_spot", listing_currency=ccy,
                  asset_class="crypto", side=side, size_usd=size, known_by=KNOWN,
                  account=account, **kw)


def test_I10_the_Kraken_record_is_RULED_GBP_with_the_FX_pair_rate():
    rec = ac.ACCOUNTS[KRAKEN]
    assert rec.base_currency == "GBP" and rec.unread == ""
    assert rec.route == ac.ROUTE_EXPLICIT and rec.proceeds == ac.PROCEEDS_HOLD
    assert rec.explicit_rate_bps == ac.KRAKEN_FX_PAIR_TAKER_BPS == 20.0
    assert "920" in rec.basis


def test_I10_a_GBP_quoted_Kraken_pair_pays_no_conversion():
    assert _kleg(ccy="GBP").bps == 0.0
    assert cl.conversion_for_cell("BTC-GBP.CC", kind="crypto", as_of=KNOWN)[0] == 0.0


def test_I10_Kraken_charges_a_flat_rate_with_no_minimum():
    for usd in (10.0, 100.0, 5000.0, 1e7):
        assert _kleg(size=usd).bps == pytest.approx(20.0, rel=1e-12)


def test_I10_a_held_dollar_balance_covers_a_Kraken_buy():
    assert _kleg(held_listing_usd=5000.0).bps == 0.0
    assert _kleg(held_listing_usd=4000.0).bps == pytest.approx(4.0, rel=1e-12)


def test_I10_a_Kraken_convert_back_twin_charges_the_same_rate():
    back = dataclasses.replace(ac.ACCOUNTS[KRAKEN], proceeds=ac.PROCEEDS_CONVERT_BACK)
    assert _kleg(side="SELL_TO_CLOSE", account=back).bps == pytest.approx(20.0, rel=1e-12)


def test_I10_the_one_word_revert_HELD_charges_nothing():
    held = dataclasses.replace(ac.ACCOUNTS[KRAKEN], route=ac.ROUTE_HELD)
    g = _kleg(account=held)
    assert g.bps == 0.0 and "route HELD" in g.note


def test_I10_the_IBKR_legs_carry_no_Kraken_gap():
    # an IBKR explicit order (ruling 928 moved a cross's default to AutoFX,
    # whose own gap is not Kraken's; the explicit leg is the one compared here)
    g = _leg(size=5000.0, cls="fx", account=_account(route=ac.ROUTE_EXPLICIT))
    assert g.gap == "" and g.bps == pytest.approx(ac.explicit_order_bps(5000.0), rel=1e-12)
