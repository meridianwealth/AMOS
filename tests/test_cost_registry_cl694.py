"""F128 / CL-694 — the 32 hold-route instruments T2 refused, registered as ruled.

R-CL694-1, RULED by Hussain 2026-11-16 ("yes"; ledger note "CL-694 RULED",
addendum 1250): each row on R-CL504-1's footing (addendum 1044), the spread
point the one-sided 99% Roll-15m upper bound of the name's own 15m closes over
the year ending 2026-11-16, interim, UNMEASURED and stated as a BOUND; the 7
IDENTIFIED names at the bound with the point stated; FAST.US (CONTRADICTED) at
19.72, the largest 15m bound of five year-stepped windows; minimums in USD
rounded up. Research: research/R-CL694-hold-route-registrations.md.

Pinned here:
  * each point recomputed from a COMMITTED fixture of its window, never data/cache;
  * the TO per-share form and the HK levies, which the CL-504 builder refused;
  * every fee leg and tax read from the one table, never re-typed;
  * none resolves before 2026-11-16; the CL-504 rows are untouched.
NOT pinned: that any figure is accurate. What closes each is a venue quote sample.
The plants are RED on dc1cb645 (no schedule: `CostScheduleAbsent`).
"""
from __future__ import annotations

import csv
import pathlib
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import spread_estimate as se
from adaptive_apex.execution.cost_registry import CostScheduleAbsent, build_default_registry
from adaptive_apex.execution.venue_fee_factory import (
    NOTIONAL_MIN_FORM, PER_SHARE_FORM, resolve_form,
)

REPO = pathlib.Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "fixtures"
DAY = date(2026, 11, 16)
ACCT = "retail_spot"

US = ("AAPL ADI AVGO AZO CAH CAT COR COST CTAS DE EXPD FAST GWW LIN LRCX MSFT "
      "ORLY RSG SCCO TJX TT WM").split()
NAMES = ([f"{s}.US" for s in US] + ["DOL.TO", "IMO.TO", "STN.TO", "TIH.TO",
         "BHP.AU", "PME.AU", "005930.KO", "1308.HK", "AI.PA", "ASML.AS"])
IDENTIFIED = {"1308.HK", "ADI.US", "DOL.TO", "IMO.TO", "LRCX.US", "PME.AU", "STN.TO"}
#: The listing's own last close in each committed window (what `_price_of`
#: hands the dial: the listing currency's price, CAD for Toronto).
PX = {}


def _closes(inst, tag=""):
    p = FIX / f"{inst.replace('.', '_')}_15m_roll_window{tag}.csv"
    assert p.exists(), f"{p.name}: the committed fixture is missing; never fall back to data/cache"
    with p.open(encoding="utf-8") as fh:
        return [float(r["value"]) for r in csv.DictReader(fh) if float(r["value"]) > 0]


def _px(inst):
    if inst not in PX:
        PX[inst] = _closes(inst)[-1]
    return PX[inst]


def _row(inst):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == inst and s.effective_from == DAY)


def _leg(inst, side, size=5000.0, as_of=DAY):
    return build_default_registry().resolve(
        instrument_id=inst, venue_id="ibkr", account_class=ACCT, side=side,
        size_usd=size, as_of_timestamp=as_of, share_price_usd=_px(inst))


# ------------------------------------------------------------- the plants

@pytest.mark.parametrize("inst", NAMES)
def test_plant_each_of_the_32_resolves_on_the_registration_day(inst):
    assert _leg(inst, "BUY").total_bps > 0
    assert _leg(inst, "SELL_TO_CLOSE").total_bps > 0


def test_plant_the_registry_tuple_is_the_ruled_32_once_each():
    got = [r[0] for r in cr.CL694_ROLL_BOUNDS]
    assert sorted(got) == sorted(NAMES) and len(set(got)) == 32
    assert [i for i, _b in cr.CL694_SCHEDULES] == got


@pytest.mark.parametrize("inst", NAMES)
def test_plant_each_point_is_the_bound_of_its_committed_window(inst):
    inst_, bound, band, raw, n, z, verdict = next(r for r in cr.CL694_ROLL_BOUNDS if r[0] == inst)
    if inst == "FAST.US":
        here = se.roll_upper_bound_bps(_closes(inst))
        assert here.identification.verdict == "CONTRADICTED" == verdict
        assert round(here.bound_bps, 2) == 4.98
        b = se.roll_upper_bound_bps(_closes(inst, "_2022"))
        assert round(b.bound_bps, 2) == bound == cr.FAST_US_REGISTERED_BPS == 19.72
    else:
        b = se.roll_upper_bound_bps(_closes(inst))
        assert round(b.bound_bps, 2) == bound
        assert b.identification.verdict == verdict
        assert (verdict == "IDENTIFIED") == (inst in IDENTIFIED)
        assert len(_closes(inst)) == n
    assert _row(inst).spread_bps == bound and _row(inst).spread_spread_bps == band
    assert 0.0 < band


@pytest.mark.parametrize("inst", sorted(IDENTIFIED))
def test_plant_identified_rows_charge_the_bound_and_state_the_point(inst):
    _i, bound, _band, raw, _n, _z, _v = next(r for r in cr.CL694_ROLL_BOUNDS if r[0] == inst)
    assert raw is not None and bound > raw
    gaps = " ".join(_row(inst).stated_gaps)
    assert "IDENTIFIED" in gaps and f"raw Roll {raw}" in gaps


def test_plant_fast_states_its_contradicted_window():
    gaps = " ".join(_row("FAST.US").stated_gaps)
    assert "CONTRADICTED" in gaps and "4.98" in gaps and "19.72" in gaps


def test_plant_toronto_is_per_share_and_prices_the_cad_minimum():
    """TO: CAD 0.008 a share, minimum CAD 1.00 (USD 0.71), maximum 0.5%. The
    rate is entered as the CAD figure because the dial passes the CAD close:
    shares = size_usd / price_cad is short by CADUSD, and 0.008 = (0.008 x
    CADUSD) / CADUSD, so the USD commission is exact on a CAD price."""
    for inst in ("DOL.TO", "IMO.TO", "STN.TO", "TIH.TO"):
        s = _row(inst)
        assert resolve_form(s) == PER_SHARE_FORM
        assert s.commission_per_share_usd == cr.NON_US_EQUITY_TIERED["TO"].per_share_local
        assert s.commission_min_usd == cr.CL694_MIN_USD["TO"] == 0.71
        assert s.commission_max_frac == cr.NON_US_EQUITY_TIERED["TO"].max_frac
        assert s.venue_per_share_usd == 0.0 and s.sell_regulatory_bps == 0.0
        buy = _leg(inst, "BUY")
        assert buy.commission.bps == pytest.approx(0.71 / 5000 * 1e4)   # the minimum binds
    # Above the minimum: USD 20,000 of DOL at CAD 220.32 is 90.78 price-unit
    # shares x 0.008 = USD 0.726 > 0.71, so the per-share rate binds.
    big = _leg("DOL.TO", "BUY", size=20000.0)
    assert big.commission.bps == pytest.approx(0.008 * 20000 / _px("DOL.TO") / 20000 * 1e4)


def test_plant_hong_kong_carries_its_levies_and_stamp_on_both_sides():
    s = _row("1308.HK")
    f = cr.NON_US_EQUITY_TIERED["HK"]
    assert resolve_form(s) == NOTIONAL_MIN_FORM
    assert s.commission_bps == f.rate_bps and s.commission_min_usd == cr.CL694_MIN_USD["HK"]
    each = 10.0 + f.levies_bps_side
    assert s.transaction_tax_bps == pytest.approx(each)
    assert s.sell_transaction_tax_bps == pytest.approx(each)
    assert "LEVIES" in " ".join(s.stated_gaps)


@pytest.mark.parametrize("inst,buy,sell", [
    ("005930.KO", 0.0, 20.0), ("AI.PA", 40.0, 0.0), ("ASML.AS", 0.0, 0.0),
    ("BHP.AU", 0.0, 0.0), ("PME.AU", 0.0, 0.0)])
def test_plant_non_us_taxes_are_the_tables(inst, buy, sell):
    s = _row(inst)
    assert (s.transaction_tax_bps, s.sell_transaction_tax_bps) == (buy, sell)
    ex = inst.split(".")[1]
    assert s.commission_bps == cr.NON_US_EQUITY_TIERED[ex].rate_bps
    assert s.commission_min_usd == cr.CL694_MIN_USD[ex]


def test_plant_each_usd_minimum_is_at_least_its_listing_minimum_at_the_cited_rate():
    rates = {"AU": 0.67787, "PA": 1.10216, "AS": 1.10216, "TO": 0.7006,
             "KO": 1 / 1400.0, "HK": 1 / 7.75}
    for ex, usd in cr.CL694_MIN_USD.items():
        assert usd >= cr.NON_US_EQUITY_TIERED[ex].min_local * rates[ex] - 1e-9, ex
        # KO is CL-504's ruled 2.90 (2.857 rounded up to the dime); the rest are
        # rounded up to the cent.
        assert usd - cr.NON_US_EQUITY_TIERED[ex].min_local * rates[ex] < (
            0.05 if ex == "KO" else 0.01), ex


@pytest.mark.parametrize("inst", [f"{s}.US" for s in US])
def test_plant_us_names_are_the_us_builder_with_a_live_tick_floor(inst):
    s = _row(inst)
    assert resolve_form(s) == PER_SHARE_FORM
    assert s.commission_per_share_usd == cr.IBKR_US_TIERED_PER_SHARE_USD
    assert s.spread_floor_tick_usd == cr.US_TICK_USD
    assert "spread_cost" in s.unmeasured_uncertainty


@pytest.mark.parametrize("inst", NAMES)
def test_plant_each_declares_its_listing_currency(inst):
    want = {"US": "USD", "TO": "CAD", "AU": "AUD", "KO": "KRW", "HK": "HKD",
            "PA": "EUR", "AS": "EUR"}[inst.split(".")[1]]
    assert cr.listing_currency_of(_row(inst)) == want


@pytest.mark.parametrize("inst", NAMES)
def test_plant_every_row_says_bound_and_interim(inst):
    j = " ".join(_row(inst).stated_gaps)
    assert "ONE-SIDED 99% UPPER BOUND, NOT A MEASUREMENT" in j
    assert "Interim, unmeasured" in j and "R-CL694-1" in j


# --------------------------------------------------------------- the twins

@pytest.mark.parametrize("inst", ["AAPL.US", "1308.HK", "DOL.TO"])
def test_twin_none_resolves_before_the_registration_day(inst):
    with pytest.raises(CostScheduleAbsent):
        _leg(inst, "BUY", as_of=date(2026, 11, 15))


def test_twin_an_unregistered_name_still_raises():
    with pytest.raises(CostScheduleAbsent):
        build_default_registry().resolve(
            instrument_id="NVDA.US", venue_id="ibkr", account_class=ACCT, side="BUY",
            size_usd=5000.0, as_of_timestamp=DAY, share_price_usd=100.0)


def test_twin_the_cl504_rows_and_builder_are_untouched():
    assert [r[0] for r in cr.CL504_ROLL_BOUNDS] == [
        "MCK.US", "PSO.US", "ABBN.SW", "DPLM.LSE", "009150.KO"]
    with pytest.raises(cr.CostRegistryMisuse):
        cr.cl504_non_us_ibkr_interim("MCK.US", "TO")


def test_twin_the_32_are_first_versions_with_no_version_step():
    steps = {(v.instrument_id, v.venue) for v in cr.VERSION_STEPS}
    for inst in NAMES:
        assert (inst, "ibkr") not in steps
        assert _row(inst).corrects == ()


# ------------------------------------------------ what T2 reads, and the hand price

#: The research note's hand round trips at USD 5,000 (section 3), spread point +
#: 2 x commission + taxes. FAST.US's research figure was priced at its research
#: close; here it is priced at the fixture's, the same close.
HAND = {"005930.KO": 81.52, "1308.HK": 68.57, "AI.PA": 63.0, "ASML.AS": 30.75,
        "BHP.AU": 27.34, "PME.AU": 60.8, "AAPL.US": 14.65, "LIN.US": 12.16,
        "LRCX.US": 52.83, "DOL.TO": 20.86, "STN.TO": 28.66}


@pytest.mark.parametrize("inst", NAMES)
def test_plant_the_t2_dial_resolves_for_each_and_agrees_with_the_hand_price(inst):
    """The dial resolves to this row and carries F93's conversion; the hand
    price is the row's own `price()` round trip (what the research note summed),
    within 0.05 bps. The dial splits a minimum-bound per-share commission
    between its rate and its `at_notional` flat term by its own rule, so the
    hand figure is pinned on `price()`, not on the dial."""
    from adaptive_apex.testing.cost_dial import resolve_cost_dial
    d = resolve_cost_dial(instrument=inst, on=DAY, notional_usd=5000.0,
                          share_price_usd=_px(inst))
    assert d.schedule_id == _row(inst).schedule_id and d.dial_bps > 0
    assert d.at_notional["conversion_round_trip_bps"] == (
        0.0 if cr.listing_currency_of(_row(inst)) == "GBP" else 3.0)
    if inst in HAND:
        s = _row(inst)
        got = sum(a.bps for side in ("BUY", "SELL_TO_CLOSE")
                  for a in s.price(side, 5000.0, _px(inst)).values())
        want = HAND[inst]
        if inst.endswith(".US"):
            # The research script priced the sale as side "SELL", which is not
            # SELL_TO_CLOSE, so SEC Section 31 and FINRA TAF were never charged
            # (research note, dated correction 2026-11-16). Added here from the
            # constants, not from the row.
            shares = 5000.0 / _px(inst)
            want += cr.SEC_SECTION_31_BPS + cr.FINRA_TAF_PER_SHARE_USD * shares / 5000.0 * 1e4
        assert got == pytest.approx(want, abs=0.05), inst
