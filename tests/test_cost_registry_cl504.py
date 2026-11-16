"""`F128` / `CL-504`, R-CL504-1 (ledger addendum 1044, Hussain: "yes", option
B), 2026-11-04: MCK.US, PSO.US, ABBN.SW, DPLM.LSE and 009150.KO registered so
T2 can price the five creation strategies it refused for want of a schedule
(research/R-CL504-unpriced-t2-registrations.md).

Pinned here:

  * each spread point against a COMMITTED fixture of its window (never the
    live cache): the one-sided 99% Roll-15m upper bound, UNIDENTIFIED on all
    five, and the row says it is a bound;
  * the fee FORM: the two US names per share with a live tick floor, the three
    non-US names a rate floored at a minimum (`notional_bps_min_v1`), their rate
    and taxes READ from `NON_US_EQUITY_TIERED` rather than re-typed;
  * the new sell-side tax field: charged on the sale only, zero everywhere it
    is not set, and Korea's 20 bps lands on the 009150 sell and nowhere else;
  * that the US sell-only levy form could NOT have carried it (the check
    R-CL504-1 (ii) asked for first);
  * bitemporality: none resolves before 2026-11-04;
  * the hand-priced round trips the ruling was presented with.

NOT pinned: that any figure is accurate. All five are interim, UNMEASURED and
PROVISIONAL; what closes each is a venue quote sample behind the gateway login.
"""
from __future__ import annotations

import csv
import math
import pathlib
from dataclasses import replace
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import spread_estimate as se
from adaptive_apex.execution.cost_registry import CostScheduleAbsent, build_default_registry
from adaptive_apex.execution.venue_fee_adapter_base import VenueFeeFormAmbiguous
from adaptive_apex.execution.venue_fee_factory import (
    NOTIONAL_MIN_FORM, PER_SHARE_FORM, resolve_form,
)
from adaptive_apex.testing.cost_dial import resolve_cost_dial

REPO = pathlib.Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "fixtures"
DAY = cr.CL504_REGISTERED
ACCT = "retail_spot"
STEM = {"MCK.US": "MCK_US", "PSO.US": "PSO_US", "ABBN.SW": "ABBN_SW",
        "DPLM.LSE": "DPLM_LSE", "009150.KO": "009150_KO"}
PX = {"MCK.US": 1002.36, "PSO.US": 17.31}


def _closes(inst: str) -> list:
    p = FIX / f"{STEM[inst]}_15m_roll_window.csv"
    assert p.exists(), f"{p.name}: the committed fixture is missing; never fall back to data/cache"
    with p.open(encoding="utf-8") as fh:
        return [float(r["value"]) for r in csv.DictReader(fh) if float(r["value"]) > 0]


def _row(inst: str):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == inst and s.schedule_id.endswith("INTERIM_UNMEASURED")
                and s.effective_from == DAY)


def _leg(inst: str, side: str, size: float = 5000.0, as_of=DAY):
    return build_default_registry().resolve(
        instrument_id=inst, venue_id="ibkr", account_class=ACCT, side=side,
        size_usd=size, as_of_timestamp=as_of, share_price_usd=PX.get(inst))


# ------------------------------------------------------------ the spread points

@pytest.mark.parametrize("inst", list(STEM))
def test_each_point_is_the_99pc_bound_of_an_unidentified_roll_on_its_committed_window(inst):
    _i, bound, band, raw, n, z = next(r for r in cr.CL504_ROLL_BOUNDS if r[0] == inst)
    closes = _closes(inst)
    assert len(closes) == n
    b = se.roll_upper_bound_bps(closes)
    assert b.verdict == se.ROLL_UNIDENTIFIED
    assert bound == pytest.approx(b.bound_bps, abs=0.005)
    assert z == pytest.approx(b.identification.z, abs=0.005)
    assert raw == pytest.approx(se.roll_spread_bps(closes)[0], abs=0.005)
    row = _row(inst)
    assert row.spread_bps == bound and row.spread_spread_bps == band
    assert 0.0 < band < bound
    assert "spread_cost" in row.unmeasured_uncertainty
    assert any("UPPER BOUND, NOT A MEASUREMENT" in g for g in row.stated_gaps)
    assert any("BOUND COVERAGE, MEASURED" in g for g in row.stated_gaps)


def test_the_fixtures_are_the_registered_window_and_not_the_live_cache():
    for inst in STEM:
        p = FIX / f"{STEM[inst]}_15m_roll_window.csv"
        with p.open(encoding="utf-8") as fh:
            dates = [r["date"][:10] for r in csv.DictReader(fh)]
        assert dates[0] >= cr.CL504_ROLL_WINDOW[0]
        assert dates[-1] < cr.CL504_ROLL_WINDOW[1]


def _within_session_returns(inst: str) -> list:
    p = FIX / f"{STEM[inst]}_15m_roll_window.csv"
    with p.open(encoding="utf-8") as fh:
        rows = [(r["date"], float(r["value"])) for r in csv.DictReader(fh)]
    return [math.log(b[1] / a[1]) for a, b in zip(rows, rows[1:]) if a[0][:10] == b[0][:10]]


@pytest.mark.parametrize("inst,moved", [("MCK.US", 1.49), ("PSO.US", 0.79), ("ABBN.SW", 1.74),
                                        ("DPLM.LSE", 1.02), ("009150.KO", 5.05)])
def test_the_size_of_the_miss_the_rows_state_is_derived_from_the_window(inst, moved):
    """The ceiling with +0.02 momentum allowed, 2 sqrt(z se - g + phi var). This
    is what the row states and what is deliberately NOT charged."""
    b = se.roll_upper_bound_bps(_closes(inst))
    i = b.identification
    r = _within_session_returns(inst)
    m = sum(r) / len(r)
    var = sum((x - m) ** 2 for x in r) / (len(r) - 1)
    hi = 2e4 * math.sqrt(max(0.0, b.z * i.se - i.gamma1 + 0.02 * var))
    assert hi - b.bound_bps == pytest.approx(moved, abs=0.01)
    assert _row(inst).spread_bps == pytest.approx(b.bound_bps, abs=0.005)
    assert "0.8 to 1.7 bps, 5.05" in cr.CL504_COVERAGE_GAP


def test_the_rows_do_not_claim_momentum_is_excluded():
    """Four of the five names read near zero at 15 minutes, so a row must not
    read as though the literature's negative sign settled it here."""
    assert "+0.02 IS NOT EXCLUDED" in cr.CL504_COVERAGE_GAP


# ------------------------------------------------------------------ the forms

def test_the_us_names_are_per_share_with_a_live_tick_floor_and_refuse_without_a_price():
    for inst in ("MCK.US", "PSO.US"):
        row = _row(inst)
        assert resolve_form(row) == PER_SHARE_FORM
        assert row.spread_floor_tick_usd == cr.US_TICK_USD
        assert row.sell_regulatory_bps == cr.SEC_SECTION_31_BPS
        with pytest.raises(cr.CostRegistryMisuse):
            build_default_registry().resolve(
                instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                side="BUY", size_usd=5000.0, as_of_timestamp=DAY)


@pytest.mark.parametrize("inst,exchange", [("ABBN.SW", "SW"), ("DPLM.LSE", "LSE"),
                                           ("009150.KO", "KO")])
def test_the_non_us_names_read_their_rate_and_taxes_from_the_one_table(inst, exchange):
    row = _row(inst)
    fees = cr.NON_US_EQUITY_TIERED[exchange]
    assert resolve_form(row) == NOTIONAL_MIN_FORM
    assert row.commission_bps == fees.rate_bps
    assert row.commission_flat_usd == 0.0
    assert row.commission_min_usd == cr.CL504_MIN_USD[exchange]
    buy = sum(b for _n, b, s, _c in fees.conditional if s in ("BUY", "BOTH"))
    sell = sum(b for _n, b, s, _c in fees.conditional if s in ("SELL", "BOTH"))
    assert row.transaction_tax_bps == buy
    assert row.sell_transaction_tax_bps == sell
    assert row.listing_currency == "" and cr.listing_currency_of(row) == fees.currency


def test_each_usd_minimum_is_at_least_its_listing_minimum_at_the_cited_rate():
    """Rounded UP from the cited conversion, so the USD floor never understates
    the listing-currency one on the derivation day."""
    assert cr.CL504_MIN_USD["SW"] >= 1.50 * 1.2184
    assert cr.CL504_MIN_USD["LSE"] >= 1.00 * 1.34145
    assert cr.CL504_MIN_USD["KO"] >= 4000.0 / 1400.0


# ------------------------------------------------------- the sell-side tax field

def test_the_us_sell_only_levy_form_cannot_carry_a_tax_on_a_notional_row():
    """R-CL504-1 (ii) asked this FIRST: does `sell_regulatory_bps` already fit
    Korea's 20 bps? On a notional-with-minimum row it is refused as ambiguous,
    so a field of its own was needed."""
    ko = _row("009150.KO")
    trial = replace(ko, sell_transaction_tax_bps=0.0, sell_regulatory_bps=20.0)
    with pytest.raises(VenueFeeFormAmbiguous):
        resolve_form(trial)


def test_korea_tax_lands_on_the_sale_only():
    buy, sell = _leg("009150.KO", "BUY"), _leg("009150.KO", "SELL_TO_CLOSE")
    assert buy.transaction_tax.bps == 0.0
    assert sell.transaction_tax.bps == pytest.approx(20.0)


def test_uk_sdrt_lands_on_the_buy_only():
    buy, sell = _leg("DPLM.LSE", "BUY"), _leg("DPLM.LSE", "SELL_TO_CLOSE")
    assert buy.transaction_tax.bps == pytest.approx(50.0)
    assert sell.transaction_tax.bps == 0.0


def test_no_other_registered_row_sets_the_new_field():
    """Default 0.0, so every earlier schedule prices exactly as before."""
    # Dated 2026-11-16 (F128 / CL-694, R-CL694-1): two hold-route rows set it
    # from the table's own conditionals: 005930.KO (Korea STT, 20) and 1308.HK
    # (stamp 10 plus levies 0.85, each side). Pinned in test_cost_registry_cl694.py.
    for s in build_default_registry().schedules:
        if s.instrument_id not in ("009150.KO", "005930.KO", "1308.HK"):
            assert s.sell_transaction_tax_bps == 0.0, s.schedule_id


# ------------------------------------------------------------------ bitemporal

@pytest.mark.parametrize("inst", list(STEM))
def test_none_resolves_before_the_registration_day(inst):
    with pytest.raises(CostScheduleAbsent):
        _leg(inst, "BUY", as_of=date(2026, 11, 3))
    assert _leg(inst, "BUY").total_bps > 0


def test_the_five_are_first_versions_with_no_version_step():
    steps = {(v.instrument_id, v.venue) for v in cr.VERSION_STEPS}
    for inst, _b in cr.CL504_SCHEDULES:
        assert (inst, "ibkr") not in steps
        assert _row(inst).corrects == ()


# ---------------------------------------------- what T2 reads, and the hand price

def test_the_t2_dial_resolves_for_all_five_and_matches_the_hand_price():
    """The rate round trip at USD 5,000 the T2 dial reads. Hand-derived from the
    rows (spread point + 2 x rate commission + taxes; per-share legs at the
    prices below), within 0.05 bps; prod-49 hand-priced 20.6 / 26.9 / 22.2 / 84
    / 85 at the ruling, the difference is the bound's 0.03 move and rounding."""
    want = {"MCK.US": 19.27, "PSO.US": 26.92, "ABBN.SW": 22.22,
            "DPLM.LSE": 83.85, "009150.KO": 84.99}
    for inst, w in want.items():
        d = resolve_cost_dial(instrument=inst, on=DAY, notional_usd=5000.0,
                              share_price_usd=PX.get(inst))
        assert d.dial_bps == pytest.approx(w, abs=0.05), inst
        assert d.schedule_id == _row(inst).schedule_id


def test_the_sentences_a_reader_must_not_miss_are_on_the_rows():
    j = lambda inst: " ".join(_row(inst).stated_gaps)                   # noqa: E731
    for inst in STEM:
        assert "Interim, unmeasured" in j(inst)
        assert "behind the gateway login" in j(inst)
    assert "AMERICAN DEPOSITARY SHARES" in j("PSO.US") and "29 bps a year" in j("PSO.US")
    assert "SWISS TRANSFER STAMP DUTY is not charged" in j("ABBN.SW")
    assert "UK SDRT 50 bps is charged on the BUY" in j("DPLM.LSE")
    assert "charged on the SELL" in j("009150.KO")


# ---------------------------------------- F93's sweeps, on the five names' own date

def test_each_is_charged_conversion_as_f93_requires_and_creation_agrees():
    """`tests/test_f93_fx_conversion.py` sweeps at 2026-10-26, before these rows
    existed, so it cannot see them. Its I2 and I4 are asked here on their own date:
    a name listed outside the account's GBP pays a conversion on the buy, the LSE
    name pays none, and creation charges exactly the registry's figure."""
    from adaptive_apex.research import cell_cost as cl
    reg = build_default_registry()
    n = cl.CREATION_NOTIONAL_USD
    for inst, ccy in {"MCK.US": "USD", "PSO.US": "USD", "ABBN.SW": "CHF",
                      "DPLM.LSE": "GBP", "009150.KO": "KRW"}.items():
        legs = {side: reg.resolve(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                                  side=side, size_usd=n, as_of_timestamp=DAY, known_by=DAY,
                                  share_price_usd=PX.get(inst))
                for side in ("BUY", "SELL_TO_CLOSE")}
        assert cr.listing_currency_of(reg.row_for(legs["BUY"])) == ccy, inst
        if ccy == "GBP":
            assert legs["BUY"].fx_conversion.bps == 0.0, inst
        else:
            assert legs["BUY"].fx_conversion.bps > 0.0, inst
        want = sum(e.fx_conversion.bps for e in legs.values())
        got = cl.conversion_for_cell(inst, kind=reg.row_for(legs["BUY"]).asset_class,
                                     as_of=DAY, registry=reg)[0] * 1e4
        assert got == pytest.approx(want, abs=1e-12), inst
