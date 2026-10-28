"""CL-416 (F14; RULED by Hussain, "yes", ledger addendum 967): the sizer's pairwise
correlations and the seam repair's FX triangulation read the clock reader's checked
dates, hold an unchecked quarter, and join each pair on its own dates.

The worlds are the gate's own (`scripts/mc_cl416_clock_joins.py`), built in a
temporary folder; nothing here reads the live cache."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl416_clock_joins as G                               # noqa: E402
from adaptive_apex.series import seam_repair as SR             # noqa: E402
from adaptive_apex.series import series_clock as SC            # noqa: E402
from adaptive_apex.testing import capital_framework as CF      # noqa: E402

INSTS = list(G.E_MEMBERS) + [G.UNMEASURED, G.X1, G.X2]


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    w = G.World(1, 0, tmp_path_factory.mktemp("cl416") / "w0")
    w.build()
    return w


@pytest.fixture
def cache(world, monkeypatch):
    monkeypatch.setattr(CF, "CACHE", world.folder)
    monkeypatch.setattr(CF, "RISK_JOIN_POLICY", "reader")
    monkeypatch.setattr(SR, "FX_JOIN_POLICY", "reader")
    SC._MEMO.clear()
    return world


def _oracle(w):
    rd = CF.instrument_risk(INSTS, w.as_of)
    lo = rd["window"][0]
    ser = {s: {k: v for k, v in CF._series(s, w.as_of).items() if k >= lo} for s in INSTS}
    om = {s: G.oracle_member(w, s, ser[s]) for s in INSTS}
    return rd, om, G.oracle_stress(om)


def test_reader_correlations_equal_the_truth_on_the_checked_dates(cache):
    rd, om, stress = _oracle(cache)
    names = sorted(INSTS)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            want = G.oracle_corr(G.oracle_pair(om[a], om[b]), stress)
            assert rd["corr"].get((a, b)) == want, (a, b)
            assert rd["corr"].get((b, a)) == want


def test_a_day_late_cross_is_read_against_its_trading_day_not_its_stamp(cache, monkeypatch):
    rd, om, stress = _oracle(cache)
    monkeypatch.setattr(CF, "RISK_JOIN_POLICY", "stamped")
    st = CF.instrument_risk(INSTS, cache.as_of)
    e = G.E_MEMBERS[0]
    truth = G.oracle_corr(G.oracle_pair(om[G.X1], om[e]), stress)
    assert rd["corr"][(G.X1, e)] == truth
    assert "join" not in st                    # the revert is the old record shape


def test_the_pair_join_is_per_pair_not_all_member(cache):
    rd = CF.instrument_risk(INSTS, cache.as_of)
    e1, e2 = G.E_MEMBERS
    # U1 has no checked date at all: an all-member intersection would leave
    # E1-E2 nothing, the pair join leaves it its own checked overlap
    assert rd["join"]["pairs"][f"{e1}|{e2}"]["n"] >= CF.MIN_CORR_RETURNS
    assert (e1, e2) in rd["corr"]


def test_a_member_the_reader_cannot_check_carries_no_correlation_but_keeps_its_risk(cache, monkeypatch):
    rd = CF.instrument_risk(INSTS, cache.as_of)
    assert all((G.UNMEASURED, o) not in rd["corr"] for o in INSTS)
    assert any(G.UNMEASURED in p for p in rd["join"]["unmeasured_pairs"])
    monkeypatch.setattr(CF, "RISK_JOIN_POLICY", "stamped")
    st = CF.instrument_risk(INSTS, cache.as_of)
    assert rd["vol_annual"][G.UNMEASURED] == st["vol_annual"][G.UNMEASURED]
    assert rd["worst_day"][G.UNMEASURED] == st["worst_day"][G.UNMEASURED]


def test_an_unknown_policy_is_refused(cache, monkeypatch):
    monkeypatch.setattr(CF, "RISK_JOIN_POLICY", "candle")
    with pytest.raises(CF.CapitalFrameworkMisuse):
        CF.instrument_risk(INSTS, cache.as_of)


def test_a_held_stamp_breaks_the_pair_chain():
    a = {"returns": {"2026-01-05": 0.01, "2026-01-06": 0.02, "2026-01-08": 0.03},
         "held": ["2026-01-07"]}
    b = {"returns": {"2026-01-05": 0.0, "2026-01-06": 0.01, "2026-01-08": -0.01},
         "held": []}
    rows, held = CF.pair_returns(a, b)
    assert [k for k, _, _ in rows] == ["2026-01-06"]
    assert held == 1


def test_a_holiday_is_compounded_not_dropped():
    a = {"returns": {"2026-01-05": 0.0, "2026-01-06": 0.01, "2026-01-07": 0.02}, "held": []}
    b = {"returns": {"2026-01-05": 0.0, "2026-01-07": 0.05}, "held": []}
    rows, held = CF.pair_returns(a, b)
    assert len(rows) == 1 and held == 0
    k, ra, rb = rows[0]
    assert k == "2026-01-07" and ra == pytest.approx(1.01 * 1.02 - 1) and rb == pytest.approx(0.05)


def test_too_few_returns_read_no_correlation():
    rows = [(f"2026-01-{i:02d}", 0.01 * i, 0.02 * i) for i in range(1, 30)]
    assert CF.pair_correlation(rows, set()) is None


def test_the_book_stress_set_needs_two_members_present():
    one = {"x": {"returns": {"2026-01-05": -0.5, "2026-01-06": 0.1}, "held": []}}
    assert CF.book_stress_days(one) == set()


def test_clock_symbol_is_the_cache_stem():
    assert CF.clock_symbol("AMD.US") == "AMD.US"
    assert CF.clock_symbol("BTC-USD") == "BTC-USD.CC"
    assert CF.clock_symbol("CHFZAR.FOREX") == "CHFZAR.FOREX"


def test_step3_repairs_a_seam_in_a_checked_late_quarter_exactly(cache):
    assert G.seam_case(cache, cache.folder, checked=True)


def test_step3_never_repairs_on_the_stamps_where_no_clock_is_checked(cache):
    res = G.seam_case(cache, cache.folder, checked=False, result=True)
    assert res.verdict != SR.REPAIRED
    assert "fx_triangulation" not in res.used
    assert any("CL-416" in n for n in res.notes)


def test_the_stamped_step3_is_off_by_the_late_day(cache, monkeypatch):
    monkeypatch.setattr(SR, "FX_JOIN_POLICY", "stamped")
    assert not G.seam_case(cache, cache.folder, checked=True)


def test_step3_without_a_clock_does_not_read_the_stamps(cache):
    rows = [("2026-01-05", 1.0), ("2026-01-06", 1000.0), ("2026-01-07", 1000.0)]
    res = SR.repair("AAABBB.FOREX", rows, usd_leg=lambda c: ({}, set()), interval="1d")
    assert "fx_triangulation" not in res.used
    assert any("no clock reading" in n for n in res.notes)


def test_cache_usd_leg_carries_its_clock(cache):
    leg = SR.cache_usd_leg(str(cache.folder))
    assert leg.leg_symbol("AAA") == "AAAUSD.FOREX"
    assert leg.leg_symbol("ZZZ") is None
    assert leg.clock_of("AAAUSD.FOREX").symbol == "AAAUSD.FOREX"


def test_read_clock_exclude_leaves_a_return_out_of_the_reading_only(cache):
    full = SC.reading_for(G.X1, cache_dir=cache.folder)
    some = next(p for p in full.periods if p.verdict == SC.OFFSET)
    day = sorted(SC.daily_returns(SC._read_rows(cache.folder / "AAABBB_FOREX_daily.csv")))
    k = next(d for d in day if SC.quarter_of(d) == some.period and d > some.start)
    cut = SC.reading_for(G.X1, cache_dir=cache.folder, exclude=[k])
    assert cut is not full
    assert [p.period for p in cut.periods] == [p.period for p in full.periods]
    after = next(p for p in cut.periods if p.period == some.period)
    assert after.verdict == SC.OFFSET and after.n == some.n - 1
