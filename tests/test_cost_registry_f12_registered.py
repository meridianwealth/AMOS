"""`F12` / addendum 767 option (D), 2026-10-16: SPY.US, EURUSD.FOREX and
XAUUSD.FOREX registered so the five fitting arms can be re-run at REGISTERED
costs on all five of CL-18's instruments (research/R-F12-registered-costs.md).

What is pinned here, and what is deliberately NOT:

  * the ARITHMETIC of each figure against a COMMITTED fixture of the window it
    came from (the 2026-09-23 repair's rule, R4: never the live cache);
  * that two of the three spread points are one-sided 99% UPPER BOUNDS on an
    UNIDENTIFIED Roll estimate, that the row says so, and that the bound is the
    gamma-scale form of the bound `cell_cost` charges on identified names;
  * the fee leg's FORM: EURUSD and XAUUSD carry IBKR's USD 2.00 as a MINIMUM
    (`notional_bps_min_v1`), never an add; SPY's per-share leg refuses a
    lookup without a price;
  * that spot gold is COMMODITY and cannot become the fx class's widest open
    cross, and that the fx class figure did not move;
  * bitemporality: none of the three resolves before 2026-10-16;
  * the stated-gap sentences a reader must not be able to miss: SPY is
    research-only (FAIL-as-fund), XAUUSD prices the research object and not
    its ETF trade route, and both bounds say they overstate.

NOT pinned: that any figure is accurate. All three are interim, UNMEASURED and
PROVISIONAL; what closes each is a venue quote sample behind the gateway login.
"""
from __future__ import annotations

import csv
import math
import pathlib
import statistics
from datetime import date

import pytest

from adaptive_apex.execution import cost_registry as cr
from adaptive_apex.execution import spread_estimate as se
from adaptive_apex.execution.cost_registry import (
    CostScheduleAbsent, build_default_registry,
)
from adaptive_apex.execution.venue_fee_factory import (
    NOTIONAL_FORM, NOTIONAL_MIN_FORM, PER_SHARE_FORM, resolve_form,
)
from adaptive_apex.testing import asset_access as aa

REPO = pathlib.Path(__file__).resolve().parents[1]
FIX = REPO / "tests" / "fixtures"
DAY = cr.F12_REGISTERED
ACCT = "retail_spot"


def _closes(stem: str) -> list:
    p = FIX / f"{stem}_15m_roll_window.csv"
    assert p.exists(), f"{p.name}: the committed fixture is missing; never fall back to data/cache"
    out = []
    with p.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            v = float(r["value"])
            if v > 0:
                out.append(v)
    return out


def _row(inst: str, version: str = "1"):
    return next(s for s in build_default_registry().schedules
                if s.instrument_id == inst and s.version == version)


def _round_trip(inst: str, size: float, *, as_of=DAY, px=None, known_by=None) -> float:
    reg = build_default_registry()
    tot = 0.0
    for side in ("BUY", "SELL_TO_CLOSE"):
        kw = dict(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                  side=side, size_usd=size, as_of_timestamp=as_of,
                  share_price_usd=px)
        if known_by is not None:
            kw["known_by"] = known_by
        tot += reg.resolve(**kw).total_bps
    return tot


# ---------------------------------------------------------------- the bound

def test_the_upper_bound_is_defined_on_every_verdict_and_agrees_with_the_delta_method_when_identified():
    """On an IDENTIFIED estimate the gamma-scale bound and `cell_cost`'s
    point + z x se (addendum 757) differ only by the delta method's
    linearisation; on an UNIDENTIFIED one only the gamma-scale bound exists,
    and it is never below the raw estimate."""
    eur = _closes("EURUSD_FOREX")
    b = se.roll_upper_bound_bps(eur)
    assert b.verdict == se.ROLL_IDENTIFIED
    delta = b.identification.spread_bps + se.ROLL_UPPER_BOUND_Z * b.identification.spread_se_bps
    assert b.bound_bps == pytest.approx(delta, rel=0.05)
    assert b.bound_bps < delta                      # the gamma scale is the tighter of the two
    for stem in ("SPY_US", "XAUUSD_FOREX"):
        c = _closes(stem)
        u = se.roll_upper_bound_bps(c)
        assert u.verdict == se.ROLL_UNIDENTIFIED, stem
        assert u.identification.spread_bps is None
        assert u.bound_bps >= se.roll_spread_bps(c)[0]
    with pytest.raises(se.SpreadEstimateMisuse):
        se.roll_upper_bound_bps(eur, z=0.0)


def test_the_bound_tightens_with_evidence_and_a_planted_bounce_is_found():
    """A plant: a world with a 2 bps bounce at intraday volatility is
    IDENTIFIED and its bound sits above the truth; a bounce-free world is
    UNIDENTIFIED and its bound is well above zero — the bound is a ceiling, not
    an estimate, and it shrinks with the sample."""
    import random
    def world(s, n, seed=11):
        rng = random.Random(seed)
        m, out = 100.0, []
        for _ in range(n):
            m *= 1 + rng.gauss(0, 0.0005)
            out.append(m * (1 + (s / 2 if rng.random() < 0.5 else -s / 2)))
        return out
    planted = se.roll_upper_bound_bps(world(0.0002, 20000))
    assert planted.verdict == se.ROLL_IDENTIFIED
    assert 2.0 <= planted.bound_bps <= 2.8
    # Bounce-free worlds: the verdict is a 5% test and reads IDENTIFIED on
    # about one seed in twenty by construction (seed 11 at 40,000 bars did,
    # on this test's first run), so the verdict is NOT asserted here. What is
    # asserted is the bound's own property: it is a ceiling that shrinks with
    # the sample, on every seed, and is well above zero on the short one.
    for seed in (1, 2, 3, 4, 5):
        short = se.roll_upper_bound_bps(world(0.0, 2000, seed))
        long = se.roll_upper_bound_bps(world(0.0, 40000, seed))
        assert long.bound_bps < short.bound_bps < 15.0, seed
        assert short.bound_bps > 1.0, seed


# ------------------------------------------------- the figures, from fixtures

def test_spy_point_is_the_99pc_upper_bound_of_an_unidentified_roll_on_the_committed_window():
    spy = _closes("SPY_US")
    assert len(spy) == 6564
    b = se.roll_upper_bound_bps(spy)
    assert b.verdict == se.ROLL_UNIDENTIFIED
    assert cr.SPY_US_ROLL_UPPER_BPS == pytest.approx(b.bound_bps, abs=0.01)
    assert cr.SPY_US_ROLL_RAW_BPS == pytest.approx(se.roll_spread_bps(spy)[0], abs=0.01)
    row = _row("SPY.US")
    assert row.spread_bps == cr.SPY_US_ROLL_UPPER_BPS
    assert row.spread_spread_bps == cr.SPY_US_ROLL_UPPER_BAND_BPS
    assert "spread_cost" in row.unmeasured_uncertainty
    assert any("UPPER BOUND, NOT A MEASUREMENT" in g for g in row.stated_gaps)


def test_eurusd_point_is_roll_15m_identified_on_the_committed_window():
    eur = _closes("EURUSD_FOREX")
    assert len(eur) == 23739
    ident = se.roll_identification(eur)
    assert ident.verdict == se.ROLL_IDENTIFIED and ident.se_covers is True
    assert cr.EURUSD_ROLL15M_BPS == pytest.approx(ident.spread_bps, abs=0.01)
    row = _row("EURUSD.FOREX")
    assert row.spread_bps == cr.EURUSD_ROLL15M_BPS
    assert row.spread_spread_bps == cr.EURUSD_ROLL15M_BAND_BPS
    # the point, not the bound: the fx method of G16/G17/G18, said on the row
    assert row.spread_bps < se.roll_upper_bound_bps(eur).bound_bps
    assert "spread_cost" not in row.unmeasured_uncertainty
    assert row.unmeasured_uncertainty == ("slippage", "market_impact")


def test_xauusd_point_is_the_bound_on_the_only_week_the_vendor_serves():
    xau = _closes("XAUUSD_FOREX")
    assert len(xau) == 427
    b = se.roll_upper_bound_bps(xau)
    assert b.verdict == se.ROLL_UNIDENTIFIED and b.identification.z > 0
    assert cr.XAUUSD_ROLL_UPPER_BPS == pytest.approx(b.bound_bps, abs=0.01)
    row = _row("XAUUSD.FOREX")
    assert row.spread_bps == cr.XAUUSD_ROLL_UPPER_BPS
    assert row.spread_spread_bps == 0.0
    assert "spread_cost" in row.unmeasured_uncertainty
    assert any("ONE STALE WEEK" in g for g in row.stated_gaps)


def test_the_bands_are_the_wider_dispersion_test_as_registered():
    """The band constants are the sd across five year-stepped windows of the
    live cache, measured 2026-10-16 (research note §3). The cache is not
    read here; what this pins is that each band is wider than its own
    within-window error, which is the whole reason G16 chose the wider test."""
    eur = se.roll_identification(_closes("EURUSD_FOREX"))
    assert cr.EURUSD_ROLL15M_BAND_BPS > eur.spread_se_bps
    assert cr.SPY_US_ROLL_UPPER_BAND_BPS > 0.0
    assert cr.SPY_US_ROLL_UPPER_BAND_BPS < cr.SPY_US_ROLL_UPPER_BPS


def test_the_fixtures_are_not_the_live_cache():
    """The pair counts are the link between each figure and its data. A
    fixture regenerated from a later window changes them and this fails."""
    assert se.roll_identification(_closes("SPY_US")).n_products == 6562
    assert se.roll_identification(_closes("EURUSD_FOREX")).n_products == 23737
    assert se.roll_identification(_closes("XAUUSD_FOREX")).n_products == 425


# ------------------------------------------------------------- the fee legs

def test_eurusd_and_xauusd_carry_the_usd_2_minimum_as_a_floor_never_an_add():
    for inst, rate in (("EURUSD.FOREX", 0.20), ("XAUUSD.FOREX", 1.50)):
        row = _row(inst)
        assert resolve_form(row) == NOTIONAL_MIN_FORM
        assert row.commission_flat_usd == 0.0 and row.commission_min_usd == 2.00
        # below the crossover the minimum binds exactly; above it the rate does
        small = _round_trip(inst, 5_000.0)
        big = _round_trip(inst, 1_000_000.0)
        reg = build_default_registry()
        c_small = reg.resolve(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                              side="BUY", size_usd=5_000.0, as_of_timestamp=DAY).commission.bps
        c_big = reg.resolve(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                            side="BUY", size_usd=1_000_000.0, as_of_timestamp=DAY).commission.bps
        assert c_small == pytest.approx(2.00 / 5_000.0 * 1e4)       # 4.0 bps: the floor
        assert c_big == pytest.approx(rate)                          # the published rate
        assert small > big


def test_a_minimum_and_an_add_on_one_fx_row_are_refused():
    with pytest.raises(cr.CostRegistryMisuse):
        cr.fx_cross_ibkr_interim("EURUSD.FOREX", 1.0, commission_flat_usd=2.0,
                                 commission_min_usd=2.0)


def test_spy_is_per_share_and_refuses_a_lookup_without_a_price():
    row = _row("SPY.US")
    assert resolve_form(row) == PER_SHARE_FORM
    assert row.spread_floor_tick_usd == cr.US_TICK_USD
    reg = build_default_registry()
    with pytest.raises(Exception):
        reg.resolve(instrument_id="SPY.US", venue_id="ibkr", account_class=ACCT,
                    side="BUY", size_usd=10_000.0, as_of_timestamp=DAY)
    # at the 2026-10-15 close the tick floor (0.13 bps) sits under the bound
    e = reg.resolve(instrument_id="SPY.US", venue_id="ibkr", account_class=ACCT,
                    side="BUY", size_usd=10_000.0, as_of_timestamp=DAY,
                    share_price_usd=771.79)
    assert e.spread_cost.bps == pytest.approx(cr.SPY_US_ROLL_UPPER_BPS / 2.0)
    # and a sell carries SEC Section 31 and FINRA TAF, a buy does not
    s = reg.resolve(instrument_id="SPY.US", venue_id="ibkr", account_class=ACCT,
                    side="SELL_TO_CLOSE", size_usd=10_000.0, as_of_timestamp=DAY,
                    share_price_usd=771.79)
    assert s.total_bps > e.total_bps


def test_the_existing_fee_forms_did_not_move():
    reg = build_default_registry()
    forms = {}
    for s in reg.schedules:
        forms.setdefault(resolve_form(s), []).append((s.instrument_id, s.version))
    assert len(forms[NOTIONAL_FORM]) == 11          # unchanged: the 11 rows HEAD held on it
    assert len(forms[PER_SHARE_FORM]) == 9          # 6 + SPY v1 + MCK and PSO v1 (CL-504, 2026-11-04)
    # F82 / CL-300 (2026-10-19, ledger addendum of this date): three NEW rows join the minimum form, the three crosses'
    # v3; every row this test was written over keeps its form (the 11 above).
    # F128 / CL-504 (2026-11-04): three NEW rows join it, the non-US registrations.
    assert sorted(forms[NOTIONAL_MIN_FORM]) == [("009150.KO", "1"),
                                                ("ABBN.SW", "1"),
                                                ("CHFSGD.FOREX", "3"),
                                                ("CHFZAR.FOREX", "3"),
                                                ("DPLM.LSE", "1"),
                                                ("EURUSD.FOREX", "1"),
                                                ("ISUS", "3"),
                                                ("MXNZAR.FOREX", "3"),
                                                ("XAUUSD.FOREX", "1")]


# --------------------------------------------------------------- the class

def test_spot_gold_is_commodity_and_the_fx_class_cost_did_not_move():
    reg = build_default_registry()
    assert _row("XAUUSD.FOREX").asset_class == "commodity"
    assert aa.asset_class_of("XAUUSD.FOREX", registry=reg) == "commodity"
    assert aa.asset_class_of("EURUSD.FOREX", registry=reg) == "fx"
    assert aa.asset_class_of("SPY.US", registry=reg) == "equity"
    # the widest open fx cross is still MXNZAR v2: 6.00 + 0.20
    assert aa.widest_open_fx_side_cost_bps(registry=reg) == pytest.approx(6.20)
    # and the plant: on the old id-substring selector, gold WOULD have become it
    on_suffix = max(s.spread_bps + s.commission_bps for s in reg.schedules
                    if "FOREX" in s.instrument_id and s.effective_to is None)
    assert on_suffix == pytest.approx(cr.XAUUSD_ROLL_UPPER_BPS + cr.XAUUSD_IBKR_COMMISSION_BPS)
    assert on_suffix > 6.20


def test_the_suffix_parse_reads_the_four_spot_metals_commodity_and_every_currency_pair_fx():
    """CL-301's parse half, fixed in this build's own diff (the leftover rule's
    five conditions hold: own diff, no HALT class, no check changed, plant and
    twin here, logged through the door the same day). The first draft of this
    test pinned the OPPOSITE — `class_from_suffix("XAGUSD.FOREX") == "fx"` —
    and `tests/test_asset_class_authority.py`'s agreement invariant (the two
    classifiers must not disagree where both answer) went RED on XAUUSD the
    moment its schedule declared commodity. The disagreement was the finding;
    the parse was the wrong half."""
    for sym in ("XAUUSD.FOREX", "XAGUSD.FOREX", "XPTUSD.FOREX", "XPDUSD.FOREX",
                "xauusd.forex"):
        assert aa.class_from_suffix(sym) == "commodity", sym
    # the twin: every currency pair the universe lists stays fx, and a code
    # that merely STARTS with X is not a metal
    for sym in ("EURUSD.FOREX", "GBPUSD.FOREX", "USDJPY.FOREX", "CHFZAR.FOREX",
                "MXNZAR.FOREX", "XCDUSD.FOREX"):
        assert aa.class_from_suffix(sym) == "fx", sym
    assert aa.asset_class_of("XAGUSD.FOREX") == "commodity"
    # and the two classifiers agree on the registered metal
    assert aa.class_from_suffix("XAUUSD.FOREX") == _row("XAUUSD.FOREX").asset_class


# -------------------------------------------------------------- bitemporal

@pytest.mark.parametrize("inst,px", [("SPY.US", 771.79), ("EURUSD.FOREX", None),
                                     ("XAUUSD.FOREX", None)])
def test_none_of_the_three_resolves_before_the_registration_day(inst, px):
    reg = build_default_registry()
    with pytest.raises(CostScheduleAbsent):
        reg.resolve(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                    side="BUY", size_usd=10_000.0, as_of_timestamp=date(2026, 10, 15),
                    share_price_usd=px)
    e = reg.resolve(instrument_id=inst, venue_id="ibkr", account_class=ACCT,
                    side="BUY", size_usd=10_000.0, as_of_timestamp=DAY,
                    share_price_usd=px)
    assert e.total_bps > 0


def test_the_three_are_first_versions_with_no_version_step():
    steps = {(v.instrument_id, v.venue) for v in cr.VERSION_STEPS}
    for inst, _b in cr.F12_SCHEDULES:
        assert (inst, "ibkr") not in steps
        assert _row(inst).corrects == ()


# ------------------------------------------------------------ what is said

def test_the_sentences_a_reader_must_not_miss_are_on_the_rows():
    spy, eur, xau = (_row(i) for i, _b in cr.F12_SCHEDULES)
    joined = lambda r: " ".join(r.stated_gaps)                          # noqa: E731
    assert "RESEARCH-ONLY" in joined(spy) and "FAIL-as-fund" in joined(spy)
    assert "fifty times" in joined(spy)
    assert "EODHD, NOT FROM IBKR" in joined(eur) and "2.39x" in joined(eur)
    assert "RESEARCH OBJECT, NOT THE TRADE ROUTE" in joined(xau)
    assert "GLD.US / SGLN.L / PHYS.US" in joined(xau)
    assert "unallocated" in joined(xau)
    for r in (spy, eur, xau):
        assert "Interim, unmeasured" in joined(r)
        assert "behind the gateway login" in joined(r)


def test_the_round_trips_the_fit_arms_gate_will_read():
    """The exact lookups `scripts/mc_fit_arms.py registered_round_trip` makes
    (USD 10,000, share price USD 100), so the artifact's figures are
    re-derivable here. Hand-derived: SPY = 2 x (3.555 spread + per-share
    commission and fees at 100 shares); EURUSD = 2 x (2.0 floor + 0.70);
    XAUUSD = 2 x (2.0 floor + 3.24)."""
    assert _round_trip("EURUSD.FOREX", 10_000.0) == pytest.approx(5.40, abs=0.005)
    assert _round_trip("XAUUSD.FOREX", 10_000.0) == pytest.approx(10.48, abs=0.005)
    spy = _round_trip("SPY.US", 10_000.0, px=100.0)
    assert spy > 2 * cr.SPY_US_ROLL_UPPER_BPS / 2.0
    assert spy < 2 * cr.SPY_US_ROLL_UPPER_BPS / 2.0 + 2.0
