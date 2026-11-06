"""F04 / CL-570, CL-571: a rule's read of a finished bar's open, high and low.

Each invariant of the gate runs here against the real reader on planted cache files, with its plant beside
it: the twin must read GREEN and the plant RED. The rest pin what no invariant holds: no family is admitted
by the act, the family scope's own branch, no volume, and that a read never reaches a vendor.
"""
from __future__ import annotations

import inspect
import random

import pytest

import scripts.mc_cl570_range_input as gate
from adaptive_apex.data_vendors import market_data as MD
from adaptive_apex.research import family_scope as FS
from adaptive_apex.series import range_input as RI
from scripts import fetch_us_listing_venues as listing


@pytest.mark.parametrize("name", sorted(gate.INVARIANTS))
def test_twin_each_invariant_holds_on_a_healthy_world(name):
    assert gate.INVARIANTS[name](random.Random(f"twin/{name}")) is None


@pytest.mark.parametrize("plant", sorted(gate.PLANTS))
def test_plant_turns_its_own_invariant_red(plant):
    target, make = gate.PLANTS[plant]
    with make():
        got = [gate.INVARIANTS[target](random.Random(f"{plant}/{w}")) for w in range(4)]
    assert any(got), f"{plant} did not turn {target} RED"


def test_the_requested_plants_are_present():
    assert {"raw-scale", "no-range", "forming"} <= set(gate.PLANTS)
    assert gate.PLANTS["raw-scale"][0] == "I1"
    assert gate.PLANTS["no-range"][0] == "I2"
    assert gate.PLANTS["forming"][0] == "I3"


def test_a_scale_only_future_could_not_see_the_leak():
    """I4's future must move a bar's SHAPE. Its first form scaled whole bars and read GREEN on next-bar."""
    source = inspect.getsource(gate.i4_causal)
    assert "wide" in source


def test_the_act_admitted_no_family_and_each_range_family_came_by_its_own_admission():
    """Moved from "== ()" on 2026-11-06 (CL-577): nr7_close is the first, by its own dated admission."""
    assert FS.RANGE_FAMILIES == ("nr7_close",)


def test_a_rule_reading_the_range_must_be_a_range_family_with_a_dated_admission():
    import scripts.run_specifications as rs
    from adaptive_apex.research.breadth_admission import load_admissions
    readers = {fam for fam, fn in rs.SINGLE.items()
               if "range_input" in inspect.getsource(fn) or "bar_range" in inspect.getsource(fn)}
    assert readers <= set(FS.RANGE_FAMILIES)
    admitted = load_admissions()
    for fam in FS.RANGE_FAMILIES:
        assert fam in admitted and str(admitted[fam].dated) >= "2026-11-06"


def test_scope_branch_injects_the_rule_inputs_and_refuses_by_market(monkeypatch):
    fam = "_range_plant"
    monkeypatch.setattr(FS, "RANGE_FAMILIES", (fam,))
    monkeypatch.setattr(FS, "F04_FAMILIES", FS.F04_FAMILIES + (fam,))
    ctx = FS.ScopeContext.__new__(FS.ScopeContext)
    open_cell = ctx.decide(fam, "BTC-USD.CC", "4h", "2026-11-06")
    assert open_cell.applies is True and open_cell.params == {"symbol": "BTC-USD.CC", "interval": "4h"}
    assert ctx.decide(fam, "EURUSD.FOREX", "1d", "2026-11-06").applies is False
    assert ctx.decide(fam, "SPY.US", "1h", "2026-11-06").applies is False


def test_there_is_no_volume_on_the_read():
    assert RI.BarRange._fields == ("open", "high", "low")


def test_without_its_inputs_a_rule_reads_nothing_and_does_not_raise():
    s = [("2026-01-01", 1.0)]
    assert RI.explain(s, 0, {}) == (None, RI.NO_ARGS)
    assert RI.explain(s, 0, None) == (None, RI.NO_ARGS)


def test_a_missing_file_never_reaches_a_vendor(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise AssertionError("a rule's read went to the vendor")
    monkeypatch.setattr(MD, "get_daily_ohlcv", boom)
    monkeypatch.setattr(MD, "get_bars", boom)
    monkeypatch.setattr(MD, "CACHE", tmp_path)
    monkeypatch.setattr(MD, "COMPANION_DIR", tmp_path / "binance_ohlcv")
    RI.reset()
    try:
        s = [("2026-01-01 00:00", 1.0)]
        assert RI.explain(s, 0, {"symbol": "BBB.CC", "interval": "1h"}) == (None, RI.NO_FILE)
    finally:
        RI.reset()


def test_no_listing_record_is_not_read_as_listed(monkeypatch, tmp_path):
    monkeypatch.setattr(MD, "CACHE", tmp_path)
    RI.reset()
    try:
        assert RI.scope("SPY.US", "1d").open is False
        assert RI.scope("ISUS.LSE", "1d").open is True
    finally:
        RI.reset()


def test_a_trusted_count_for_other_bytes_drops_the_newest_row_instead():
    assert RI._trusted_count(10, {"bars": 10, "last": "x", "trusted_bars": 10}, None) == 10
    assert RI._trusted_count(10, {"bars": 11, "trusted_bars": 11}, None) == 9
    assert RI._trusted_count(10, None, None) == 9
    same = {"bars": 10, "last": "x"}
    assert RI._trusted_count(10, same, {"bars": 10, "last": "x", "trusted_bars": 9}) == 9
    assert RI._trusted_count(10, same, {"bars": 10, "last": "y", "trusted_bars": 10}) == 9


def test_the_listing_payload_keeps_venue_and_type_and_drops_a_blank():
    got = listing.payload_from([{"Code": "AAA", "Exchange": "NYSE", "Type": "ETF"},
                                {"Code": "", "Exchange": "NYSE"}, {"Code": "BBB"}], "2026-11-06")
    assert got["venues"] == {"AAA": {"exchange": "NYSE", "type": "ETF"}}
    assert got["fetched_on"] == "2026-11-06"


def test_the_companion_label_lifts_for_the_range_and_stays_for_volume():
    source = inspect.getsource(MD._write_companion)
    assert "data only for volume" in source and "R-CL570-1" in source
