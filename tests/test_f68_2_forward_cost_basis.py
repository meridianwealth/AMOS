"""F68-FORWARD-COST-BASIS #2 (session A2, 2026-12-21): plants and twins for CL-1192, CL-1185, CL-1272,
CL-1197 and CL-1102. Research: research/R-F68-2-forward-cost-basis.md (the drill note) and
research/R-CL1192-1-adv-window-and-currency.md (the four steps of the ruling-held row).

Each plant is written to fail on the code before the build; each twin is the same path, healthy."""
from __future__ import annotations

import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))


def _ohlcv(dirpath, symbol, rows):
    safe = symbol.replace("/", "-").replace(".", "_")
    p = os.path.join(str(dirpath), f"{safe}_ohlcv.csv")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("date,open,high,low,close,adjusted_close,volume\n")
        for d, c, v in rows:
            fh.write(f"{d},{c},{c},{c},{c},{c},{v}\n")


def _fx(dirpath, name, rows):
    with open(os.path.join(str(dirpath), name), "w", encoding="utf-8") as fh:
        fh.write("date,value\n")
        for d, v in rows:
            fh.write(f"{d},{v}\n")


def _days(n, start=1):
    import datetime as dt
    d0 = dt.date(2026, 1, 1)
    return [(d0 + dt.timedelta(days=start + i)).isoformat() for i in range(n)]


@pytest.fixture
def t2(tmp_path, monkeypatch):
    import t2_live_run as T2
    monkeypatch.setattr(T2, "REPO", tmp_path)
    monkeypatch.setattr(T2, "READING_DAY", "2026-12-21")
    cache = tmp_path / "data" / "cache"
    cache.mkdir(parents=True)
    # split records are read from the fixture's own cache, never the live store
    from adaptive_apex.data_vendors import split_records as _sr
    monkeypatch.setattr(_sr, "SPLITS_DIR", cache / "splits")
    (cache / "splits").mkdir()
    old, new = _days(200), _days(20, start=201)
    # 200 old bars at notional 100 x 10 = 1,000; 20 recent bars at 100 x 1,000 = 100,000
    _ohlcv(cache, "AMD.US", [(d, 100.0, 10.0) for d in old] + [(d, 100.0, 1000.0) for d in new])
    _ohlcv(cache, "PME.AU", [(d, 50.0, 2000.0) for d in new])
    _ohlcv(cache, "BTC-USD.CC", [(d, 45000.0, 1.0e9) for d in new])
    _fx(cache, "GBPUSD_FOREX_daily.csv", [("2026-06-01", 1.25)])
    T2._test_last_day = new[-1]
    return T2


# ------------------------------------------------------------------ CL-1192

def test_plant_cl1192_ceiling_adv_reads_the_last_20_bars_in_gbp(t2):
    adv, basis = t2._adv_gbp("AMD.US", t2._test_last_day)
    # the last 20 bars only (not the whole-history median of 1,000), USD to GBP at 1.25
    assert adv == pytest.approx(100000.0 / 1.25)
    assert "last 20 bars" in basis and "USD/GBP" in basis


def test_plant_cl1192_no_cross_cached_is_unmeasured_never_a_wrong_currency(t2):
    adv, basis = t2._adv_gbp("PME.AU", t2._test_last_day)
    assert adv is None and "UNMEASURED" in basis and "AUD" in basis


def test_plant_cl1192_crypto_quote_volume_is_not_multiplied_by_price(t2):
    # BTC's volume column is USD turnover already (impact_estimate.daily_notional)
    assert t2._median_dollar_volume("BTC-USD.CC") == pytest.approx(1.0e9)


def test_plant_cl1192_a_bar_after_the_as_of_day_is_not_read(t2):
    # as of the last OLD bar, none of the 20 big recent bars may be read
    assert t2._median_dollar_volume("AMD.US", as_of=_days(200)[-1], window=20) == pytest.approx(1000.0)


def test_twin_cl1192_whole_history_reader_of_a_share_count_is_unchanged(t2):
    # 200 bars at 1,000 and 20 at 100,000: the whole-history median is 1,000, as before the build
    assert t2._median_dollar_volume("AMD.US") == pytest.approx(1000.0)


def _split_window(t2, with_record):
    """20 bars: 10 before a 4-for-1 at raw close 400, 10 after at 100. Volume is
    split-adjusted (EODHD), 400 post-split shares a day throughout, so the true
    notional is 40,000 every day; raw close x volume reads 160,000 before the split."""
    cache = t2.REPO / "data" / "cache"
    days = _days(20, start=301)
    _ohlcv(cache, "SPL.US", [(d, 400.0, 400.0) for d in days[:10]]
           + [(d, 100.0, 400.0) for d in days[10:]])
    if with_record:
        with open(cache / "splits" / "SPL_US_splits.csv", "w", encoding="utf-8") as fh:
            fh.write("date,split\n" + days[10] + ",4.000000/1.000000\n")
    return days[-1]


def test_plant_cl1192_volume_is_split_adjusted_so_the_close_must_be_too(t2):
    last = _split_window(t2, with_record=True)
    out = []
    assert t2._median_dollar_volume("SPL.US", as_of=last, window=20,
                                    basis_out=out) == pytest.approx(40000.0)
    assert "1 split record(s)" in out[0]


def test_twin_cl1192_no_split_record_reads_raw_and_says_so(t2):
    last = _split_window(t2, with_record=False)
    out = []
    # no record cached: the raw close is used (160,000 is the upper median), and the basis says so
    assert t2._median_dollar_volume("SPL.US", as_of=last, window=20,
                                    basis_out=out) == pytest.approx(160000.0)
    assert "split records NOT READ" in out[0]


# ------------------------------------------------------------------ CL-1185

def test_plant_cl1185_the_cycle_rate_is_the_cached_gbpusd_dated(t2):
    rate, rec = t2._gbp_usd("2026-12-21")
    assert rate == pytest.approx(1.25) and rec["as_of"] == "2026-06-01"


def test_twin_cl1185_no_cross_cached_names_the_a_priori_stand_in(t2, tmp_path):
    os.remove(tmp_path / "data" / "cache" / "GBPUSD_FOREX_daily.csv")
    rate, rec = t2._gbp_usd("2026-12-21")
    assert rate == 1.0 and rec["as_of"] is None and "UNMEASURED" in rec["basis"]


# ------------------------------------------------------------------ CL-1272

def test_plant_cl1272_a_missing_break_even_never_blames_the_registry_unasked():
    from adaptive_apex.research import forward_edge_check as fe
    r = fe.edge_state([-0.01] * 40, block=1, breakeven=None)
    assert r.state == fe.UNDECIDED
    assert "the registry cannot price this instrument" not in r.basis


def test_plant_cl1272_the_callers_cause_is_the_basis():
    from adaptive_apex.research import forward_edge_check as fe
    r = fe.edge_state([-0.01] * 40, block=1, breakeven=None,
                      breakeven_why="no T2 deployment carries a deployed-size cost")
    assert "no T2 deployment" in r.basis and "registry cannot price" not in r.basis


def test_twin_cl1272_a_priced_break_even_reads_as_before():
    from adaptive_apex.research import forward_edge_check as fe
    lo = [-0.002 + 0.0001 * (i % 3) for i in range(40)]
    assert fe.edge_state(lo, block=1, breakeven=0.0005).state == fe.ABSENT


# ------------------------------------------------------------------ CL-1197

def test_plant_cl1197_perold_parts_sum_to_the_shortfall_on_a_partial_fill():
    from adaptive_apex.testing.t2_live_gate import shortfall_vs_twin
    s = shortfall_vs_twin(decision_price=100.0, twin_fill=101.0, live_fill=102.0, fees_bps=10.0,
                          filled_qty=50.0, ordered_qty=100.0, close_after=105.0, side="buy")
    parts = s["delay"] + s["explicit"] + s["implicit"] + s["opportunity"]
    # (50 x 2 + 50 x 102 x 0.001 at the estate's fee convention + 50 x 5) / (100 x 100), in bps
    assert parts == pytest.approx(355.0)
    assert s["total"] == pytest.approx(parts)
    assert s["per_filled_unit"]["delay"] == pytest.approx(100.0)


def test_twin_cl1197_a_full_fill_is_unchanged():
    from adaptive_apex.testing.t2_live_gate import shortfall_vs_twin
    s = shortfall_vs_twin(decision_price=100.0, twin_fill=101.0, live_fill=102.0, fees_bps=10.0,
                          filled_qty=100.0, ordered_qty=100.0, close_after=105.0, side="buy")
    assert (s["delay"], s["implicit"], s["explicit"], s["opportunity"]) == pytest.approx(
        (100.0, 100.0, 10.0, 0.0))


# ------------------------------------------------------------------ CL-1102

def test_plant_cl1102_condition_d_limit_is_25pct_of_the_per_fill_dial():
    """RED on 79915398c: R-CL1102-1 RULED D1 (ledger addendum 1845, Hussain "yes"): (d)'s
    limit is 25% of the PER-FILL dial, 0.125 x the round-trip cost_dial_bps. A sample whose
    stopping width sits between 0.125 and 0.25 of the dial was MET under the round-trip reading
    and is NOT met under the ruled one."""
    from adaptive_apex.testing.containment import uniform_half_width
    from adaptive_apex.testing.promotion_judge import shortfall_ci_gate
    xs = [2.0, 18.0] * 100
    m = sum(xs) / len(xs)
    var = sum((x - m) ** 2 for x in xs) / (len(xs) - 1)
    stop = uniform_half_width(var, len(xs))
    assert 0.125 * 10.0 < stop <= 0.25 * 10.0
    r = shortfall_ci_gate(xs, cost_dial_bps=10.0)
    assert r.limit == pytest.approx(1.25) and r.met is False
    assert "PER-FILL" in r.units and "1845" in r.units and "CL-1102" in r.reason

def test_twin_cl1102_a_sample_inside_the_per_fill_limit_is_still_met():
    """GREEN twin, same path: a tight sample is met under D1, and the 30 floor still refuses."""
    from adaptive_apex.testing.promotion_judge import shortfall_ci_gate
    r = shortfall_ci_gate([9.9, 10.1] * 100, cost_dial_bps=10.0)
    assert r.met is True
    few = shortfall_ci_gate([1.0] * 10, cost_dial_bps=10.0)
    assert few.met is False and few.units is not None

