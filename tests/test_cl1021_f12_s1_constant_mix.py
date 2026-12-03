"""F118 / CL-1021: the f12 station gate's S1 reads the station's RULED return form.

The gap. CL-362 (RATIFIED, ledger 8e7c4dc9; built 2a3f3a9c, addendum 1291)
made the station earn the constant mix ``ln(1 + p(e^r - 1))``. That build
restated S1 in `tests/test_f12_station.py` ("S1 becomes an inequality plus the
form") but not in `scripts/mc_f12_station.py`, whose S1 still asserted the
superseded identity (gross station == the weighted sum of the members' gross
log streams, to 1e-12). From 2026-11-17 every finished run of the gate on a
commit carrying 2a3f3a9c read RED on S1, and every GREEN was on a commit
without it (research/R-CL990-1-breach-cures-four-steps.md section 9).

The mechanism (`mc_f12_station.s1_bad_bars`) reads the form from its own
formula, never through `spec_ensemble.constant_mix`, so a station that
reverts to the linear mix is caught (the new `--plant-linear-mix`), as is a
station earning less than the members' average (the concavity bound).
"""

from __future__ import annotations

import math

import pytest

import scripts.mc_f12_station as G
from adaptive_apex.research import spec_ensemble as se

DATES = ["d0", "d1", "d2", "d3", "d4", "d5"]
LR = [0.0, 0.02, -0.03, 0.015, 0.04, -0.01]
POS = {"a": [1, 1, 0, 1, 1, 0], "b": [0, 1, 1, 1, 0, 0], "c": [1, 0, 0, 1, 1, 1]}


def _member_gross(pos):
    out = {}
    for k, p in pos.items():
        prev, g = 0, []
        for i in range(len(LR)):
            g.append(float(prev) * LR[i])
            prev = p[i]
        out[k] = g
    return out


def _station(pos=POS):
    return se.ensemble({k: list(v) for k, v in pos.items()}, dates=DATES,
                       logret=LR, cost=0.002, omitted={"_": "CL-1021 twin"})


def test_s1_reads_the_ruled_constant_mix_station_as_whole():
    """GREEN twin: the shipped station, on members that disagree (0 < p < 1)."""
    st = _station()
    assert any(0 < p < 1 for p in st.positions)
    assert G.s1_bad_bars(st, LR, _member_gross(POS)) == 0


def test_the_superseded_identity_does_not_hold_on_the_shipped_station():
    """Why the old S1 read RED: between 0 and 1 the constant mix is not the
    weighted sum of the members' log streams."""
    st = _station()
    mg = _member_gross(POS)
    avg = [sum(st.weights[k] * mg[k][i] for k in st.members) for i in range(len(LR))]
    assert max(abs(x - y) for x, y in zip(st.gross, avg)) > 1e-12


def test_s1_reads_a_linear_mix_station_as_broken(monkeypatch):
    """RED plant: the station reverts to p * r (the pre-CL-362 arithmetic)."""
    monkeypatch.setattr(se, "constant_mix", lambda p, r: p * r)
    st = _station()
    assert G.s1_bad_bars(st, LR, _member_gross(POS)) > 0


def test_s1_reads_a_station_below_the_members_average_as_broken():
    import dataclasses
    st = _station()
    low = dataclasses.replace(st, gross=tuple(g - 1e-6 for g in st.gross))
    assert G.s1_bad_bars(low, LR, _member_gross(POS)) > 0


def test_a_zero_one_station_still_equals_its_member_exactly():
    one = {"a": POS["a"]}
    st = se.ensemble({"a": list(POS["a"])}, dates=DATES, logret=LR, cost=0.002,
                     omitted={"_": "CL-1021 one member"})
    mg = _member_gross(one)
    assert st.gross == tuple(mg["a"])
    assert G.s1_bad_bars(st, LR, mg) == 0


def test_the_reference_form_is_the_gates_own_not_the_shipped_function():
    assert G._mix_reference(0.5, 0.02) == math.log1p(0.5 * math.expm1(0.02))
    assert G._mix_reference(0.0, 0.02) == 0.0
    assert G._mix_reference(1.0, 0.02) == 0.02


def test_the_linear_mix_plant_is_registered_and_restored():
    assert "--plant-linear-mix" in G.PLANTS
    mod, name, _fn = G.PLANTS["--plant-linear-mix"]
    assert mod is se and name == "constant_mix"
    assert G._ORIG["mix"] is se.constant_mix
    assert any("--plant-linear-mix" in r and "S1 RED" in r for r in G.R24["red"])


@pytest.mark.parametrize("p,r", [(0.25, 0.05), (0.5, -0.04), (0.75, 0.001)])
def test_the_constant_mix_is_never_below_the_linear_mix(p, r):
    assert G._mix_reference(p, r) >= p * r
