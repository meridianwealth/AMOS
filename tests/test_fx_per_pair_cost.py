"""`G20 CP-FX-JUDGE`, the wiring half (2026-10-03): the creation judge reads a
per-pair fx cost instead of `CLASS_COST["forex"]`, and the pairs whose spread
is not identifiable fall back to the class interim WITH their reason stated
rather than to a figure read off noise.

The measurement is `scripts/measure_fx_spread_cost.py`; its provenance and the
reconciliation of the register row's two contradictory halves are in that
module's docstring.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(REPO, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "scripts"))

ON = dt.date(2026, 10, 3)


@pytest.fixture(scope="module")
def lb():
    import loop_background
    return importlib.reload(loop_background)


@pytest.fixture(scope="module")
def mfx():
    import measure_fx_spread_cost
    return importlib.reload(measure_fx_spread_cost)


# ------------------------------------------------------- the targeting rows

def test_the_fx_universe_reaches_the_cost_block_path(lb):
    """The defect: the targeting table is the FABRIC's and the fabric
    prospects crypto, so no fx instrument was ever handed to
    `publish_cost_blocks` and every fx cell fell back to the constant
    regardless of what had been measured."""
    rows = lb._fx_targeting_rows()
    assert len(rows) >= 28
    syms = {r["instrument"] for r in rows}
    assert "EURUSD.FOREX" in syms and "USDMXN.FOREX" in syms
    for r in rows:
        assert r["venue"] == "ibkr"
        assert r["asset_class"] == "forex"
        assert r["instrument"].endswith(".FOREX")


def test_the_fx_row_helper_raises_rather_than_hiding_a_broken_file(lb, tmp_path,
                                                                  monkeypatch):
    """It must NOT swallow its own failure into an empty list. The caller
    wraps it in the one `except` that records the reason on `__error__`, and
    that except exists because an earlier silent one turned a NameError into
    an empty map and made the feature look wired while doing nothing."""
    import pathlib
    bad = tmp_path / "config"
    bad.mkdir()
    (bad / "instrument_universe.yaml").write_text("{[not: valid",
                                                  encoding="utf-8")
    monkeypatch.setattr(lb, "REPO", pathlib.Path(str(tmp_path)))
    with pytest.raises(Exception):
        lb._fx_targeting_rows()


# --------------------------------------------------------------- the blocks

def test_the_judge_reads_a_per_pair_fx_cost_and_not_the_class_constant(lb):
    """The wiring, end to end, against the live measured store. SKIPPED where
    the store carries no fx measurement — but it cannot pass vacuously: it
    requires blocks for the fx universe or it skips."""
    blocks = lb.cost_blocks_for(ON)
    assert lb.cost_blocks_error(ON) is None, lb.cost_blocks_error(ON)
    fx = {k: v for k, v in blocks.items() if k.endswith(".FOREX")}
    if not fx:
        pytest.skip("no fx cost blocks on this machine")
    assert len(fx) >= 28
    costed = {k: v for k, v in fx.items() if v.get("round_trip") is not None}
    if not costed:
        pytest.skip("the measured store carries no priced fx row yet")

    # the constant the judge would otherwise have charged
    assert lb.CLASS_COST["forex"] * 1e4 == pytest.approx(4.0)
    for k, v in costed.items():
        rt_bps = v["round_trip"] * 1e4
        assert v["source"] == "venue_measurement", k
        # every measured pair is DEARER than the constant at the block's own
        # notional, which is the finding — and by about an order of magnitude
        assert rt_bps > lb.CLASS_COST["forex"] * 1e4, (k, rt_bps)
        assert 20.0 < rt_bps < 200.0, (k, rt_bps)
        assert v["basis"]


def test_an_unidentified_pair_carries_no_cost_and_says_why(lb):
    """The seven pairs whose spread Roll cannot identify must publish NO
    figure. A zero would be charged; an absence is declared and the cell
    falls back to the class interim with its reason."""
    blocks = lb.cost_blocks_for(ON)
    fx = {k: v for k, v in blocks.items() if k.endswith(".FOREX")}
    if not fx:
        pytest.skip("no fx cost blocks on this machine")
    uncosted = {k: v for k, v in fx.items() if v.get("round_trip") is None}
    if not uncosted:
        pytest.skip("every fx pair is priced in this store")
    for k, v in uncosted.items():
        assert v["round_trip"] is None, k
        assert v["round_trip_bps"] is None, k
        assert v["round_trip"] != 0.0
        assert v.get("reason"), k
        assert v["can_answer_r6"] is False, k
        # and no band may be derived from it — the question is unanswerable,
        # which is not the same as a cell that fails it
        from adaptive_apex.prospecting.cost_coverage import band_from_block
        assert band_from_block(v) is None, k


def test_a_priced_fx_block_yields_a_band_so_R6_can_abstain(lb):
    blocks = lb.cost_blocks_for(ON)
    from adaptive_apex.prospecting.cost_coverage import band_from_block
    fx = {k: v for k, v in blocks.items()
          if k.endswith(".FOREX") and v.get("round_trip") is not None}
    if not fx:
        pytest.skip("no priced fx block on this machine")
    for k, v in fx.items():
        band = band_from_block(v)
        assert band is not None, k
        assert band.point_bps > 0
        # the width must be OBSERVED, never a zero standing in for one
        assert v["width_bps"] is not None, k
        assert v["width_bps"] > 0, k


def test_an_fx_failure_does_not_cost_the_crypto_blocks(lb):
    """The blast radius this build would otherwise have introduced.

    `_fx_targeting_rows` raises rather than returning [] so it cannot hide a
    broken file — but its call site sits inside `cost_blocks_for`'s single
    `except`, which replaces the WHOLE map on any exception. Before the fx
    call was given its own try, a malformed `instrument_universe.yaml` would
    have cost the 120 CRYPTO blocks too and sent every crypto cell back to its
    class constant in silence. No yaml was read on that path before `G20`.

    Both properties are pinned: crypto survives, AND the fx failure is still
    reported rather than reading as success.

    CL-156 (F22, 2026-10-09): ~~`assert len(crypto) >= 100`~~ is struck. It
    pinned a COUNT of a live store, which fell to 82 as the targeting table
    changed while the isolation still held, and its filter (`not .FOREX`)
    also admits equities (ASML.AS, GMAB.CO). The property is a RELATION: the
    non-fx blocks with the fx loader failing EQUAL the non-fx blocks with it
    healthy, key for key and value for value. On planted worlds the count
    caught 1 of 3 regressions and failed the healthy one; the relation
    caught 3 of 3 and passed it (`scripts/mc_f22_harness_hygiene.py`, arm
    FX). It must not pass vacuously, so the healthy map must hold a non-fx
    block.
    """
    lb._COST_BLOCKS.clear()
    real = lb._fx_targeting_rows
    try:
        healthy = lb.cost_blocks_for(ON)
        non_fx_healthy = {k: v for k, v in healthy.items()
                          if not k.startswith("__") and not k.endswith(".FOREX")}
        assert non_fx_healthy, "no non-fx block to protect: the relation is vacuous"
        lb._COST_BLOCKS.clear()

        def boom():
            raise ValueError("planted: malformed universe")
        lb._fx_targeting_rows = boom
        blocks = lb.cost_blocks_for(ON)
        non_fx = {k: v for k, v in blocks.items()
                  if not k.startswith("__") and not k.endswith(".FOREX")}
        fx = [k for k in blocks if k.endswith(".FOREX")]
        assert sorted(non_fx) == sorted(non_fx_healthy), (
            "an fx failure changed the non-fx blocks: lost "
            f"{sorted(set(non_fx_healthy) - set(non_fx))[:5]}, gained "
            f"{sorted(set(non_fx) - set(non_fx_healthy))[:5]}")
        changed = [k for k in non_fx_healthy if non_fx[k] != non_fx_healthy[k]]
        assert changed == [], f"an fx failure altered non-fx blocks: {changed[:5]}"
        assert fx == []
        err = lb.cost_blocks_error(ON)
        assert err is not None, "a partial failure read as success"
        assert "planted: malformed universe" in err
        assert "crypto blocks loaded" in err
    finally:
        lb._fx_targeting_rows = real
        lb._COST_BLOCKS.clear()


# ----------------------------------------------------------- the measurement

def test_the_measurement_publishes_a_figure_only_where_roll_identifies(mfx):
    """The measurement's own invariant: a row carries `all_in_round_trip_bps`
    exactly where Roll's assumption was IDENTIFIED, and otherwise carries None
    with the verdict named."""
    syms = mfx.targeted_fx()
    assert len(syms) >= 28
    checked = 0
    for s in ("EURUSD.FOREX", "AUDJPY.FOREX", "USDMXN.FOREX", "USDJPY.FOREX"):
        if s not in syms or not os.path.exists(mfx._cache_path(s)):
            continue
        checked += 1
        row = mfx.measure_one(s, measured_on=ON)
        v = (row.get("roll") or {}).get("verdict")
        if v == "IDENTIFIED":
            assert row["all_in_round_trip_bps"] is not None
            assert row["spread_bps"] > 0
            assert row["quoted_spread_width_bps"] is not None
            assert row["round_trip_bps_by_notional"]
        else:
            assert row["all_in_round_trip_bps"] is None
            assert row["quoted_spread_width_bps"] is None
            assert v in (None, "UNIDENTIFIED", "CONTRADICTED")
            assert row["reason"]
    if not checked:
        pytest.skip("the fx 15m cache is not present on this machine")


def test_the_measurement_refuses_to_read_the_future(mfx):
    """A measurement dated before the series' newest bar must refuse, not
    silently use bars it could not have known."""
    s = "EURUSD.FOREX"
    if not os.path.exists(mfx._cache_path(s)):
        pytest.skip("no cached EURUSD series")
    row = mfx.measure_one(s, measured_on=dt.date(2020, 1, 1))
    assert row["all_in_round_trip_bps"] is None
    assert "REFUSED" in row["reason"] or "ABSENT" in row["reason"]


def test_a_missing_series_is_an_absence_and_never_a_zero(mfx):
    row = mfx.measure_one("XXXYYY.FOREX", measured_on=ON)
    assert row["all_in_round_trip_bps"] is None
    assert "Not a zero cost" in row["reason"]


def test_the_notional_grid_shows_the_flat_fee_dominates_the_placeholder(mfx):
    """The most load-bearing field on the row. `config/system.yaml` declares
    `placeholder_notional_usd` a PLACEHOLDER and states it becomes
    load-bearing the moment a flat-fee schedule is registered; IBKR fx is one,
    so the SAME pair costs about ten times more at USD 1,000 than at USD
    1,000,000 and the grid is on the record so no reader takes the point for a
    property of the pair."""
    s = "EURUSD.FOREX"
    if not os.path.exists(mfx._cache_path(s)):
        pytest.skip("no cached EURUSD series")
    row = mfx.measure_one(s, measured_on=ON)
    if row["all_in_round_trip_bps"] is None:
        pytest.skip("EURUSD did not identify in this cache")
    g = row["round_trip_bps_by_notional"]
    assert set(g) == {"1000", "10000", "100000", "1000000"}
    # strictly decreasing in notional: that IS the flat fee
    vals = [g["1000"], g["10000"], g["100000"], g["1000000"]]
    assert vals == sorted(vals, reverse=True), vals
    assert g["1000"] > 5 * g["1000000"], g
    decl = row["notional_is_a_placeholder"]
    assert decl["notional_usd"] == mfx.BLOCK_NOTIONAL_USD
    assert "PLACEHOLDER" in decl["declared"]
    assert decl["flat_fee_share_of_point"] > 0.8


def test_the_measurement_threads_its_date_and_reads_no_clock(mfx):
    """Determinism: the same date gives the same row, and no path on the
    measurement reads the wall clock."""
    s = "EURUSD.FOREX"
    if not os.path.exists(mfx._cache_path(s)):
        pytest.skip("no cached EURUSD series")
    a = mfx.measure_one(s, measured_on=ON)
    b = mfx.measure_one(s, measured_on=ON)
    assert a["all_in_round_trip_bps"] == b["all_in_round_trip_bps"]
    assert a.get("spread_bps") == b.get("spread_bps")
    assert a["run_on"] == ON.isoformat()
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(mfx.measure_one))
    calls = {ast.unparse(n.func) for n in ast.walk(tree)
             if isinstance(n, ast.Call)}
    for c in calls:
        assert "today" not in c and "now" not in c, c


def test_the_store_rows_are_shaped_for_the_reader_that_consumes_them(mfx):
    """`cost_coverage.measured_index` keys on (instrument, venue) and skips a
    row without a readable `run_on` — *"an undated cost is the defect this
    programme exists to close."* So the row this writes must carry both."""
    from adaptive_apex.prospecting.cost_coverage import measured_index
    row = mfx.measure_one("XXXYYY.FOREX", measured_on=ON)
    idx = measured_index([row], as_of=ON)
    assert ("XXXYYY.FOREX", "ibkr") in idx
    # and a row dated after the asked-about date is not consulted
    assert measured_index([row], as_of=dt.date(2026, 10, 2)) == {}
    # round-trips through json unchanged, since that is how it is stored
    assert json.loads(json.dumps(row, sort_keys=True)) == row
