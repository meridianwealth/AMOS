"""F147 / CL-584 — a family whose pre-registered grid has ONE point.

`spec_ensemble.ensemble` refuses one member with nothing omitted and names the
route: state a one-point sweep via `omitted` upstream. The station build now
does, only when the caller vouches that the grid IS the family's whole
registered set; a pre-picked point of a larger grid is still refused. The
forward stage reads the one statement and no other. The gate is
`scripts/mc_cl584_one_point_station.py`.
"""

from __future__ import annotations

import datetime
import math
import random

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import station_doors as sd
from adaptive_apex.testing import averaged_position as ap

FAMILY = "ts_momentum"


def _series(seed=3, n=900):
    rng = random.Random(seed)
    px, out = 100.0, []
    day0 = datetime.date(2015, 1, 1)
    for i in range(n):
        px *= math.exp(0.0003 + rng.gauss(0.0, 0.012))
        out.append(((day0 + datetime.timedelta(days=i)).isoformat(), px))
    return out


def _labels(s):
    return {d: "x" for d, _ in s}


def _point():
    return dict(rs.GRIDS[FAMILY][1])


def test_nr7_close_is_the_only_one_point_grid_and_it_now_builds():
    ones = sorted(f for f, (g, _c) in rs.GRIDS.items() if len(g) == 1)
    assert ones == ["nr7_close"], ones  # if this grows, every new one is covered too
    s = _series()
    grid = list(rs.GRIDS["nr7_close"][0])
    with pytest.raises(se.EnsembleMisuse):  # the guard, unchanged, without the vouch
        sd.build(s, rs.SINGLE["nr7_close"], grid, cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP)
    b = sd.build(s, rs.SINGLE["nr7_close"], grid, cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP, registered=rs.GRIDS["nr7_close"][0])
    assert b.station.omitted == tuple(sd.ONE_POINT_OMISSION.items())


@pytest.mark.parametrize("cost", [0.0, 0.0011, 0.016])
def test_a_one_point_station_is_its_point_s0(cost):
    s = _series()
    p = _point()
    b = sd.build(s, rs.SINGLE[FAMILY], [p], cost=cost, labels=_labels(s),
                 warmup=rs.WARMUP, registered=[p])
    ref = rs.single_returns({"X": s}, FAMILY, p, cost)
    assert len(ref) == len(b.station.net)
    assert max(abs(x - y) for x, y in zip(ref, b.station.net)) <= 1e-12


def test_one_point_of_a_larger_registered_grid_is_still_a_pick():
    s = _series()
    whole = list(rs.GRIDS[FAMILY][0])
    assert len(whole) > 1
    assert sd.grid_omission([whole[0]], whole) == {}
    with pytest.raises(se.EnsembleMisuse, match="pre-picked"):
        sd.build(s, rs.SINGLE[FAMILY], [whole[0]], cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP, registered=whole)


def test_a_multi_point_grid_is_built_exactly_as_before():
    s = _series()
    grid = list(rs.GRIDS[FAMILY][0])
    a = sd.build(s, rs.SINGLE[FAMILY], grid, cost=0.002, labels=_labels(s),
                 warmup=rs.WARMUP)
    b = sd.build(s, rs.SINGLE[FAMILY], grid, cost=0.002, labels=_labels(s),
                 warmup=rs.WARMUP, registered=grid)
    assert a.station == b.station and b.station.omitted == ()


def test_the_plateau_door_names_the_one_point_cause_and_stays_unevaluable():
    s = _series()
    p = _point()
    b = sd.build(s, rs.SINGLE[FAMILY], [p], cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP, registered=[p])
    r = sd.leave_one_bet_out(b, labels=_labels(s))
    assert r.passed is None and "one point" in r.reason


def test_the_forward_stage_takes_a_one_point_station_and_reproduces_it(monkeypatch):
    p = _point()
    monkeypatch.setitem(rs.GRIDS, FAMILY, ([p], p))
    s = _series()
    b = sd.build(s, rs.SINGLE[FAMILY], [p], cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP, registered=rs.GRIDS[FAMILY][0])
    rec = b.station.record()
    spec = ap.station_spec(FAMILY, rec)
    path = ap.station_positions(FAMILY, spec, s)
    assert [path[d] for d in b.station.dates] == list(b.station.positions)


def test_the_forward_stage_still_refuses_every_other_omission(monkeypatch):
    p = _point()
    s = _series()
    b = sd.build(s, rs.SINGLE[FAMILY], [p], cost=0.001, labels=_labels(s),
                 warmup=rs.WARMUP, registered=[p])
    rec = b.station.record()
    # the one-point statement on a grid that has MORE than one point: refused,
    # with every member present so only the omission can refuse it
    keys = [sd.member_key(x) for x in rs.GRIDS[FAMILY][0]]
    full = dict(rec, members=keys, bets=[[k] for k in keys])
    with pytest.raises(ap.StationUnreproducible, match="omitted"):
        ap.station_spec(FAMILY, full)
    assert ap.station_spec(FAMILY, dict(full, omitted=[]))  # the twin passes
    monkeypatch.setitem(rs.GRIDS, FAMILY, ([p], p))
    # any other wording, or any other key: refused
    for bad in ([["_", "a one-member grid"]], [["n=7", sd.ONE_POINT_REASON]],
                [["_", sd.ONE_POINT_REASON], ["x", "dropped"]]):
        with pytest.raises(ap.StationUnreproducible):
            ap.station_spec(FAMILY, dict(rec, omitted=bad))
