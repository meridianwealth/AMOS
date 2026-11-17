"""CL-829 (F176): the basket member's GROSS hold returns are a named quantity,
never a cost rate of 0.0 written outside the registry.

CL-765's build read them as `hr.hold_returns(series, round_trip_cost=0.0)`, a
literal rate in a second owner (R-002's mechanism), which the conformance scan
`test_t1b_cost_rates_outside_the_registry_match_the_frozen_inventory` counts
as a new place a cost rate is written down.

PLANT (RED on HEAD c74731dd + the CL-829 door lines): the conformance scan
finds no cost rate in `premium_stage.py`. GREEN TWIN: the gross form is the
same series `hold_returns` charges, with no fee; the net is the gross less
half the round trip at each end, and every middle bar is identical.
"""
from __future__ import annotations

import math
import pathlib

from adaptive_apex.research import hold_route as hr

REPO = pathlib.Path(__file__).resolve().parents[1]


def _scan(rel):
    """The conformance test's own scanner, loaded by path (one copy)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_cl829_conf", REPO / "tests" / "test_cost_registry_conformance.py")
    conf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(conf)
    return conf._scan_cost_rates([rel])


def test_hold_route_writes_no_cost_rate():
    """The fix must not move the literal into hold_route instead."""
    assert _scan("adaptive_apex/research/hold_route.py") == {}


def test_premium_stage_writes_no_cost_rate():
    """The plant: no cost-rate literal, zero included, in premium_stage."""
    assert _scan("adaptive_apex/research/premium_stage.py") == {}


def test_gross_hold_returns_is_hold_returns_without_its_end_charges():
    series = [("2026-01-0%d" % i, 100.0 * math.exp(0.01 * i)) for i in range(1, 7)]
    gross = hr.gross_hold_returns(series)
    cost = 0.0018
    net = hr.hold_returns(series, round_trip_cost=cost)
    assert [d for d, _ in gross] == [d for d, _ in net]
    assert math.isclose(net[0][1], gross[0][1] - cost / 2, abs_tol=1e-15)
    assert math.isclose(net[-1][1], gross[-1][1] - cost / 2, abs_tol=1e-15)
    for (_, g), (_, n) in zip(gross[1:-1], net[1:-1]):
        assert g == n
    for i, (d, r) in enumerate(gross, start=1):
        assert r == math.log(series[i][1] / series[i - 1][1])


def test_gross_hold_returns_refuses_what_hold_returns_refuses():
    import pytest
    with pytest.raises(hr.HoldRouteMisuse):
        hr.gross_hold_returns([("a", 1.0), ("b", 2.0)])
