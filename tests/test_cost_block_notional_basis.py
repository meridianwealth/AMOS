"""`CL-216` — a cost block says WHERE its figure is true, and reads the size
the measurement already answers (fold of 2026-10-13, cluster
F10-LOOP-COST-INPUT; research note `research/R-CL216-CL217-cost-notional-and-
grids.md`; gate `scripts/mc_cl216_cost_notional_basis.py`).

The fault: `cost_block` wrote `notional_usd` from its own argument on every
block, while the venue-MEASURED branch published a figure whose own row stated
no notional (105 of 133 newest rows) or carried a by-notional map nobody read
(EURUSD: 41.79 bps at USD 1,000, 5.79 at 10,000 — a factor 7.2 at 10,000).
And `cell_cost.block_round_trip` re-priced fx commission off that declared
notional, defaulted to USD 1,000 when absent.

Every row here is SYNTHETIC: the live store is out of git (F58), so a test that
read it would pass in one tree and not another. The gate reads the live store.
"""
from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.prospecting import cost_coverage as cc
from adaptive_apex.prospecting.cost_coverage import (
    BLOCK_NOTIONAL_USD, MEASURED, MEASURED_AT_NOTIONAL, MEASURED_ELSEWHERE,
    NO_FIGURE, RESOLVED_AT_NOTIONAL, TOUCH_NO_NOTIONAL, RowCoverage,
    cost_block, coverage_for,
)
from adaptive_apex.research import cell_cost

ON = date(2026, 10, 12)


def _kraken_row(*, rt=193.66, fits_1000=False, walk_1000=11.31, walk_5000=83.5):
    """A Kraken row as `measure_per_instrument_cost.py` writes it: NO
    `notional_usd`, a TOUCH figure, and one book read's buy-side profile."""
    return {"run_on": "2026-10-01", "instrument": "FOO-USD", "venue": "kraken",
            "all_in_round_trip_bps": rt, "quoted_spread_width_bps": None,
            "fee_tier": {"taker_bps": 80.0},
            "profile": [
                {"filled": True, "notional_usd": 33.0, "fits_at_touch": True,
                 "impact_beyond_touch_bps": 0.0},
                {"filled": True, "notional_usd": 1000.0,
                 "fits_at_touch": fits_1000,
                 "impact_beyond_touch_bps": 0.0 if fits_1000 else walk_1000},
                {"filled": True, "notional_usd": 5000.0, "fits_at_touch": False,
                 "impact_beyond_touch_bps": walk_5000},
                {"filled": False, "notional_usd": 100000.0,
                 "absorbed_usd": 41000.0},
            ]}


def _fx_row(*, with_map=True):
    """An fx row as `measure_fx_spread_cost.py` writes it: notional STATED at
    USD 1,000 and, where the spread identifies, a by-notional map."""
    r = {"run_on": "2026-10-03", "instrument": "EURUSD.FOREX", "venue": "ibkr",
         "asset_class": "forex", "all_in_round_trip_bps": 41.7856,
         "quoted_spread_width_bps": 0.4, "fee_tier": {},
         "notional_usd": 1000.0}
    if with_map:
        r["round_trip_bps_by_notional"] = {"1000": 41.7856, "10000": 5.7856,
                                           "100000": 2.1856,
                                           "1000000": 1.8256}
    return r


def _block(row, n=BLOCK_NOTIONAL_USD):
    target = [{"instrument": row["instrument"], "venue": row["venue"],
               "asset_class": row.get("asset_class", "crypto")}]
    blocks = cc.publish_cost_blocks(target, as_of=ON, notional_usd=n,
                                    measured_rows=[row], registry=_empty())
    return blocks[(row["instrument"], row["venue"])]


def _empty():
    from adaptive_apex.execution.cost_registry import CostRegistry
    return CostRegistry()


# ---------------------------------------------- the row's own size, recorded

def test_a_row_that_states_no_notional_is_recorded_as_stating_none():
    """Never defaulted: a defaulted notional IS the fault."""
    c = coverage_for([{"instrument": "FOO-USD", "venue": "kraken",
                       "asset_class": "crypto"}], as_of=ON,
                     measured_rows=[_kraken_row()], registry=_empty())[0]
    assert c.status == MEASURED
    assert c.measured_notional_usd is None
    assert c.measured_touch_profile[1000.0]["fits_at_touch"] is False
    assert c.measured_touch_profile[100000.0]["filled"] is False
    assert c.measured_touch_profile[100000.0]["walk_bps"] is None


def test_an_fx_rows_map_is_read_with_float_keys():
    c = coverage_for([{"instrument": "EURUSD.FOREX", "venue": "ibkr",
                       "asset_class": "forex"}], as_of=ON,
                     measured_rows=[_fx_row()], registry=_empty())[0]
    assert c.measured_notional_usd == 1000.0
    assert c.measured_round_trip_by_notional[10000.0] == pytest.approx(5.7856)


def test_a_malformed_map_or_profile_entry_is_dropped_not_raised():
    """One bad row must not lose the others — `coverage_for`'s own rule."""
    r = _fx_row()
    r["round_trip_bps_by_notional"] = {"1000": 41.7, "x": 3.0, "5000": "nan",
                                       "10000": None}
    r["notional_usd"] = "not a number"
    c = coverage_for([{"instrument": "EURUSD.FOREX", "venue": "ibkr",
                       "asset_class": "forex"}], as_of=ON,
                     measured_rows=[r], registry=_empty())[0]
    assert c.measured_round_trip_by_notional == {1000.0: 41.7}
    assert c.measured_notional_usd is None


# ------------------------------------------------- the block, at each size

def test_the_fault_reproduced_an_fx_block_at_10000_reads_the_map_not_the_1000_figure():
    """The row's own figure: 41.79 at USD 1,000 published under 10,000 on
    HEAD, against the map's 5.79 — a factor 7.2."""
    b = _block(_fx_row(), 10_000.0)
    assert b["round_trip_bps"] == pytest.approx(5.7856)
    assert b["figure_notional_usd"] == 10_000.0
    assert b["notional_basis"] == MEASURED_AT_NOTIONAL
    assert b["notional_usd"] == 10_000.0
    assert b["round_trip_is_lower_bound"] is False


def test_an_fx_block_at_its_own_stated_notional_publishes_the_figure_there():
    b = _block(_fx_row(with_map=False), 1_000.0)
    assert b["round_trip_bps"] == pytest.approx(41.7856)
    assert b["figure_notional_usd"] == 1_000.0
    assert b["notional_basis"] == MEASURED_AT_NOTIONAL


def test_a_figure_true_only_at_ANOTHER_size_is_not_published_under_this_one():
    """A row stating USD 1,000 with no map entry at 5,000: no figure AT
    5,000, and the measured figure with its own notional beside it."""
    b = _block(_fx_row(with_map=False), 5_000.0)
    assert b["round_trip"] is None and b["round_trip_bps"] is None
    assert b["notional_basis"] == MEASURED_ELSEWHERE
    assert b["figure_notional_usd"] == 1_000.0
    assert b["measured_round_trip_bps"] == pytest.approx(41.7856)
    assert "5,000" in b["reason"] and b["basis"]


def test_a_TOUCH_figure_states_no_notional_and_is_a_lower_bound_at_every_size():
    for n in (33.0, 1_000.0, 5_000.0, 100_000.0):
        b = _block(_kraken_row(), n)
        assert b["round_trip_bps"] == pytest.approx(193.66), n
        assert b["figure_notional_usd"] is None, n
        assert b["notional_basis"] == TOUCH_NO_NOTIONAL, n
        assert b["round_trip_is_lower_bound"] is True, n
        assert "LOWER BOUND" in b["basis"], n


def test_the_one_read_walk_is_PUBLISHED_and_never_CHARGED():
    """`R-CL216-3`: the walk is evidence. Charging it was simulated and failed
    the break-test (true cost <= half the visible walk)."""
    b = _block(_kraken_row(walk_1000=11.31), 1_000.0)
    assert b["round_trip_bps"] == pytest.approx(193.66)
    assert "11.31 bps beyond the touch" in b["basis"]
    assert "NOT charged" in b["basis"]
    assert b["touch_profile"][1000.0]["walk_bps"] == pytest.approx(11.31)


def test_even_a_read_that_FIT_at_the_touch_does_not_lift_the_lower_bound():
    """G32: 0.0 beyond the touch is provable only below the worst of several
    reads. One read that fit proves nothing about the next."""
    b = _block(_kraken_row(fits_1000=True), 1_000.0)
    assert b["round_trip_is_lower_bound"] is True
    assert "cannot prove" in b["basis"]


def test_a_size_the_book_could_not_absorb_says_so():
    b = _block(_kraken_row(), 100_000.0)
    assert "could NOT absorb" in b["basis"]


def test_a_registry_block_is_resolved_AT_its_notional():
    c = RowCoverage(instrument="BTC-USD", venue="kraken", asset_class="crypto",
                    status=cc.PRICED, points_bps={1000.0: 80.0},
                    floors_bps={1000.0: 80.0}, band_resolved=False,
                    schedule="BTC-USD/kraken v2",
                    sell_points_bps={1000.0: 80.0},
                    round_trip_bps_by_size={1000.0: 160.0},
                    round_trip_floors_bps={1000.0: 160.0})
    b = cost_block(c)
    assert b["figure_notional_usd"] == 1000.0
    assert b["notional_basis"] == RESOLVED_AT_NOTIONAL
    assert b["round_trip_is_lower_bound"] is False


def test_every_block_carries_the_five_fields_whatever_its_status():
    keys = {"figure_notional_usd", "notional_basis", "round_trip_is_lower_bound",
            "round_trip_bps_by_notional", "touch_profile",
            "measured_round_trip_bps"}
    absent = cost_block(RowCoverage(instrument="X", venue="v",
                                    asset_class="equity", status=cc.ABSENT,
                                    reason="r"))
    assert keys <= set(absent)
    assert absent["notional_basis"] == NO_FIGURE
    assert keys <= set(_block(_kraken_row()))
    assert keys <= set(_block(_fx_row()))


# -------------------------------------------- the carry to the creation size

def test_the_fx_carry_READS_the_map_where_it_holds_the_creation_size():
    b = _block(_fx_row(), 1_000.0)
    rt, note = cell_cost.block_round_trip(b, "fx", as_of=ON,
                                          notional_usd=10_000.0)
    assert rt * 1e4 == pytest.approx(5.7856)
    assert "map" in note


def test_the_fx_carry_starts_from_where_the_figure_WAS_measured():
    """The fault's third clause. A block answering for USD 10,000 whose figure
    was measured at 1,000 must be re-priced FROM 1,000. Reading the answered
    notional instead would strip 10,000's commission off a 1,000 figure and
    keep ~36 bps of commission as 'spread'."""
    measured = _block(_fx_row(with_map=False), 1_000.0)
    planted = dict(measured, notional_usd=10_000.0)   # answers for 10,000
    rt, note = cell_cost.block_round_trip(planted, "fx", as_of=ON,
                                          notional_usd=5_000.0)
    rt_ok, _ = cell_cost.block_round_trip(measured, "fx", as_of=ON,
                                          notional_usd=5_000.0)
    assert rt == pytest.approx(rt_ok)
    assert "rebased from USD 1,000" in note


def test_an_fx_figure_stating_no_notional_is_carried_UNREBASED_and_says_so():
    blk = {"instrument": "EURUSD.FOREX", "round_trip": 0.0041,
           "figure_notional_usd": None, "notional_usd": 1000.0}
    rt, note = cell_cost.block_round_trip(blk, "fx", as_of=ON)
    assert rt == 0.0041 and "UNREBASED" in note


def test_a_touch_figure_is_carried_UNCHANGED_and_declared_a_lower_bound_at_creation():
    b = _block(_kraken_row(walk_5000=83.5), 1_000.0)
    rt, note = cell_cost.block_round_trip(b, "crypto", as_of=ON)
    assert rt == pytest.approx(193.66 / 1e4)           # P1: never charged
    assert "LOWER BOUND at USD 5,000" in note
    assert "83.50 bps beyond the touch" in note


def test_an_old_shaped_block_without_the_new_fields_still_carries():
    """Blocks built before this fold (a test fixture, a stored copy) carry
    `notional_usd` only; the carry reads it as before."""
    blk = {"instrument": "USDMXN.FOREX", "round_trip": 0.0043623,
           "notional_usd": 1000.0}
    rt, note = cell_cost.block_round_trip(blk, "fx", as_of=ON)
    assert rt * 1e4 == pytest.approx(8.4 + 3.2230, abs=1e-3)
    assert "rebased" in note


def test_the_cl216_gate_reads_the_kappa_store_as_of_its_pinned_date(monkeypatch):
    """CL-455, option (B), RULED 2026-10-29: the gate's kappa rows are those on
    or before `KAPPA_AS_OF`; a later row, and a row with no `run_on`, are left
    out, so a drift after the pin cannot move the gate. The twin: the plant's
    flag reads every row."""
    import scripts.mc_cl216_cost_notional_basis as g
    rows = [{"run_on": "2026-10-28", "k": 1}, {"run_on": g.KAPPA_AS_OF, "k": 2},
            {"run_on": "2099-01-01", "k": 3}, {"k": 4}]
    monkeypatch.setattr(g.ke, "read_store", lambda path: list(rows))
    assert [r["k"] for r in g.kappa_rows()] == [1, 2]
    assert [r["k"] for r in g.kappa_rows(as_of="2026-10-28")] == [1]
    monkeypatch.setattr(g, "PIN_DROPPED", True)
    monkeypatch.setattr(g.ke, "clean_subset", lambda rs: [])
    assert [r["k"] for r in g.kappa_rows()] == [1, 2, 3, 4]
