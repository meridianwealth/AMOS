"""F90 / CL-301 (RULED by Hussain, ledger addendum 831,
"yes"): paper charges a spot metal its OWN registered cost schedule; a metal
without one stays blocked, with a block message that is true.

Plants are RED on HEAD before F90 (every metal blocked for want of a class
entry, gold included, the message promising an unblock that could not work);
the twins pin what must not move: the equity, crypto and fx class costs, and
a metal with no schedule still blocked.
"""
from __future__ import annotations

import pytest

from adaptive_apex.testing import asset_access as aa
from adaptive_apex.testing.cost_dial import resolve_cost_dial

ON = "2026-10-20"


def _no_bars(monkeypatch):
    """The cost decision precedes the bars; a planted vendor returns a series
    so no network is reached."""
    monkeypatch.setattr(aa, "get_bars", lambda spec, interval, fetched_on: [("2026-10-19", 1.0)])


def test_plant_spot_gold_pays_its_own_registered_schedule(monkeypatch):
    """RED on HEAD: gold BLOCKED for want of a commodity class entry although
    the registry holds XAUUSD.FOREX ibkr v1."""
    _no_bars(monkeypatch)
    got = aa.resolve_access("XAUUSD.FOREX", "1d", fetched_on=ON)
    assert not isinstance(got, aa.Blocked), got
    cls, cost, _series = got
    dial = resolve_cost_dial(instrument="XAUUSD.FOREX", on=ON, notional_usd=1000.0)
    assert cls == "commodity"
    assert cost == pytest.approx(max(dial.buy_rate_bps, dial.sell_rate_bps) / 1e4)
    assert cost > 0


def test_plant_a_metal_without_a_schedule_stays_blocked_and_says_why(monkeypatch):
    _no_bars(monkeypatch)
    for metal in ("XAGUSD.FOREX", "XPTUSD.FOREX", "XPDUSD.FOREX"):
        got = aa.resolve_access(metal, "1d", fetched_on=ON)
        assert isinstance(got, aa.Blocked), metal
        assert "own schedule" in got.reason and "CL-301" in got.reason, got.reason


def test_twin_the_class_costs_of_every_other_class_are_unchanged():
    assert aa.SIDE_COST_BY_CLASS["equity"] == pytest.approx(5.51 / 1e4)
    assert aa.SIDE_COST_BY_CLASS["crypto"] == pytest.approx(80.0 / 1e4)
    assert "fx" in aa.SIDE_COST_BY_CLASS
    assert "commodity" not in aa.SIDE_COST_BY_CLASS, (
        "no class figure stands in for a metal: CL-301's ruling rejected option B")


def test_twin_an_equity_is_still_priced_by_its_class(monkeypatch):
    _no_bars(monkeypatch)
    cls, cost, _ = aa.resolve_access("AMD.US", "1d", fetched_on=ON)
    assert cls == "equity" and cost == pytest.approx(5.51 / 1e4)


def test_the_side_cost_reads_the_registry_and_never_raises_for_absence():
    cost, why = aa.commodity_side_cost("XAGUSD.FOREX", on=ON)
    assert cost is None and "register a dated schedule" in why
    cost, why = aa.commodity_side_cost("XAUUSD.FOREX", on=ON)
    assert cost and why is None
