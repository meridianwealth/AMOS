"""R-CL777-1 (F216 / CL-777): a closed cell's reopen condition is a number the programme reads, not prose a person
must remember. Gate `scripts/mc_cl777_closure_reopen.py`; research `research/R-CL777-1-cell-closure-ask.md`.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import rule_programme as rp  # noqa: E402

TODAY = {"fx": 12.4, "crypto": 180.0}


def _doc(**closed):
    return {"version": "t", "ruling": "t", "target_designed_per_cell": 2, "target_basis": "a test",
            "candidates": [],
            "closed_cells": [{"market": "fx", "intervals": ["1h", "4h"], "dated": "2026-11-20", "reason": "r",
                              "reopen_when": "w", **closed}]}


def test_plant_a_cheaper_registry_reopens_exactly_the_cells_whose_figure_it_is_under():
    """THE PLANT: before the reader, nothing in the tree compared a `reopen_when` with the registry."""
    prog = rp.load(REPO)
    due = {(o.market, o.interval) for o in rp.reopen_due(prog, {"fx": 7.39, "crypto": 180.0})}
    assert due == {("fx", "15m"), ("fx", "1h"), ("fx", "4h")}
    due = {(o.market, o.interval) for o in rp.reopen_due(prog, {"fx": 9.0, "crypto": 70.0})}
    assert due == {("fx", "4h"), ("crypto", "8h")}
    assert all(o.act == "REOPEN" and "research is owed here again" in o.detail
               for o in rp.reopen_due(prog, {"fx": 1.0, "crypto": 1.0}))


def test_twin_at_the_registered_round_trips_nothing_is_due():
    assert rp.reopen_due(rp.load(REPO), TODAY) == ()


def test_a_figure_is_a_strict_bound_at_the_figure_itself_the_cell_stays_closed():
    prog = rp.programme_from(_doc(reopen_under_bps={"1h": 7.4}))
    assert rp.reopen_due(prog, {"fx": 7.4}) == ()
    assert [(o.market, o.interval) for o in rp.reopen_due(prog, {"fx": 7.3999})] == [("fx", "1h")]


def test_an_unpriced_market_reopens_nothing_and_is_the_caller_s_to_name():
    prog = rp.load(REPO)
    assert rp.reopen_due(prog, {"fx": None, "crypto": None}) == ()
    assert rp.reopen_due(prog, {}) == ()


def test_a_closure_with_no_figure_is_named_not_silent():
    prog = rp.load(REPO)
    unread = set(rp.unread_closures(prog))
    assert unread == {("equity", iv) for iv in ("15m", "1h", "4h", "8h")}
    part = rp.programme_from(_doc(reopen_under_bps={"1h": 7.4}))
    assert rp.unread_closures(part) == (("fx", "4h"),)


@pytest.mark.parametrize("bad", [{"8h": 5.0}, {"1h": 0}, {"1h": -3.0}, {"1h": "cheap"}, {"1h": True}])
def test_the_register_refuses_a_figure_it_cannot_read(bad):
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from(_doc(reopen_under_bps=bad))


def test_the_register_refuses_a_figure_that_is_not_a_mapping():
    with pytest.raises(rp.ProgrammeMisuse):
        rp.programme_from(_doc(reopen_under_bps=[7.4]))


def test_every_wave4_closure_carries_its_figure_and_says_only_what_the_census_holds():
    prog = rp.load(REPO)
    wave4 = [c for c in prog.closed if c.dated == "2026-11-20"]
    assert sorted((c.market, iv) for c in wave4 for iv in c.intervals) == [
        ("crypto", "4h"), ("crypto", "8h"), ("fx", "15m"), ("fx", "1h"), ("fx", "4h")]
    for c in wave4:
        assert set(c.reopen_under_bps) == set(c.intervals)
        assert "holding under one day" in c.reason and "stay hunted" in c.reason
        assert "R-CL577-2" in c.reason


def test_the_older_crypto_closure_carries_its_ruled_prose_as_a_number():
    old = next(c for c in rp.load(REPO).closed if c.market == "crypto" and "15m" in c.intervals)
    assert dict(old.reopen_under_bps) == {"15m": 40.0, "1h": 40.0}
