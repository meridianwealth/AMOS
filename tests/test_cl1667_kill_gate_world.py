"""F204 / CL-1667: the kill-scope gate (scripts/mc_cl796_kill_scope.py) measures the
kill reading, not the order path's other ruled gates.

Read RED at HEAD fcff959c by A5: "H2: SHIP held 1586 order(s) no stop names". Every one
of those holds named another gate: the live stop switch (CL-1085, addendum 1911), an
exit's filled quantity (CL-1180) or the pilot envelope (CL-1168). Research:
research/R-CL1667-kill-gate-world.md.
"""
from __future__ import annotations

import pytest

import scripts.mc_cl796_kill_scope as g
from adaptive_apex.runtime import bar_orders as bo
from adaptive_apex.runtime import live_stops

WORLDS = 40


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(g, "WORLDS", WORLDS)
    return g


def test_the_gate_measures_the_kill_reading_under_the_ruled_gates(small):
    """PLANT (the fault, RED on HEAD): with the order path as shipped, the gate's world
    must leave the kill reading as the only reason anything is held."""
    v = small.run(796)
    assert v["PASS"], v["fails"][:4]
    assert v["tally"]["SHIP"]["false_hold"] == 0
    assert v["rates"]["P1"]["false_pass"] > 0.02 and v["rates"]["P3"]["false_pass"] > 0.02


def test_a_foreign_gate_makes_the_world_invalid_and_is_named(small, monkeypatch):
    """PLANT: a new gate on the order path that holds every ENTRY. The gate must say the
    world is INVALID and name that gate first, never read it as kill over-blocking."""
    real = bo.preflight

    def with_new_gate(intent, **kw):
        pf = real(intent, **kw)
        if intent.kind == bo.ENTRY:
            return bo.Preflight(False, tuple(pf.reasons) + ("PLANTED-GATE: a later ruled gate",))
        return pf
    monkeypatch.setattr(bo, "preflight", with_new_gate)
    v = small.run(796)
    assert not v["PASS"]
    assert v["fails"][0].startswith("W0:") and "PLANTED-GATE" in v["fails"][0], v["fails"][:2]


def test_green_twin_no_foreign_gate_no_w0(small):
    """GREEN twin: the same path and seed with no foreign gate reads no W0 line."""
    v = small.run(20261119)
    assert v.get("foreign_holds") == 0
    assert not any(f.startswith("W0:") for f in v["fails"])


def test_the_live_stop_switch_reader_is_restored(small):
    """The gate reads the switch ON for its own worlds only; the real reader is restored."""
    before = live_stops.read_switch
    small.run(796)
    assert live_stops.read_switch is before
