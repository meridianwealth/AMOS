"""F147 / CL-614 — an admitted family that can never pass gate 1 spends no look.

nr7_close's grid has one point, so gate 1's plateau door reads CANNOT_EVALUATE on every cell. Its one sourced
second point, NR4, was refused by the breadth door (`scripts/mc_cl614_nr4_point.py`,
`research/R-CL614-nr4-second-point.md`). R-CL614-1, self-resolved: the family is paused from a dated data day,
its admission standing. The plant is the cell the loop would have hunted; the twins are what must not move.
"""

from __future__ import annotations

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import rule_library as rl


def _ctx():
    return fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={})


@pytest.fixture(autouse=True)
def _range_open(monkeypatch):
    """The range input's own scope reads the cache's listing record, which a sealed lane does not carry; it is
    not this fold's subject, so it reads open here and every test reads only the pause."""
    from adaptive_apex.series import range_input as ri
    monkeypatch.setattr(ri, "scope", lambda sym, iv: ri.Scope(True, "equity", f"{sym}: planted open"))


def test_plant_a_paused_family_is_refused_on_data_from_its_day():
    got = _ctx().decide("nr7_close", "SPY.US", "1d", "2026-11-10")
    assert not got.applies, got
    assert "R-CL614-1" in got.reason and "reopens when" in got.reason


def test_twin_data_before_the_pause_is_decided_as_before():
    """The CL-577 gate reads this cell on 2026-11-06 data and must still read it admitted."""
    got = _ctx().decide("nr7_close", "SPY.US", "1d", "2026-11-06")
    assert got.applies, got
    assert got.params == {"symbol": "SPY.US", "interval": "1d"}


def test_twin_an_unpaused_programme_family_is_untouched():
    got = _ctx().decide("opex_week", "SPY.US", "1d", "2026-11-10")
    assert got.applies, got


def test_the_pause_stops_the_hunt_only_and_the_admission_stands():
    assert "nr7_close" in rl.ADMITTED
    assert rl.CANDIDATES["nr7_close"].grid == ({"n": 7},), "the refused NR4 point was not added"
    assert len(rs.GRIDS["nr7_close"][0]) == 1


def test_every_pause_names_its_day_and_what_reopens_it():
    for fam, entry in rl.PAUSED.items():
        assert fam in rl.ADMITTED, fam
        assert entry["from"] and entry["why"] and entry["reopen_when"], fam
        assert rl.pause_reason(fam, "") is None, "no data day is never a pause"
