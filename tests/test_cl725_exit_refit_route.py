"""CL-725 (F11) — the decay monitor's REFIT ROUTE.

Before it, `scripts/cross_asset_loop.py` fitted the monitor once on a pinned
share and never again: a state refused there for lack of observations was
answered at its base rate forever, however many the record came to hold
(RISK_ON_TREND: 149 in the pinned share, 694 on the log on 2026-11-16).

The route (`refit_route` in the loop, `regime_exit.refit_states` and
`needs_refit` in the module) adds a dated, superseding parameter set where
such a state reaches the floor, from `REFIT_ROUTE_FROM` on, carrying every
other state unchanged. The record is `research/R-CL725-exit-refit-route.md`.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import math
import pathlib
import random
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.runtime import regime_exit as RX  # noqa: E402

ON, OFF, DIS = "RISK_ON_TREND", "RISK_OFF_TREND", "HIGH_VOLATILITY_DISLOCATION"


def _loop():
    import cross_asset_loop as L  # noqa: PLC0415
    return L


def _days(n, start="2019-01-01"):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _start_for(bar, day):
    """The weekday start that puts `days[bar]` on `day`."""
    d, k = dt.date.fromisoformat(day), 0
    while k < bar:
        d -= dt.timedelta(days=1)
        if d.weekday() < 5:
            k += 1
    return d.isoformat()


#: Bar 1300 of the world falls on the loop's shipped `REFIT_ROUTE_FROM`, so
#: the plant runs the SHIPPED default rather than an argument passed in.
ROUTE_BAR = 1300


def _world(n=1500, seed=11):
    """RISK_ON is RARE for the first 800 bars (so the pinned share refuses
    it) and common after; its exit hazard rises with `vix`. DISLOCATION is
    a rare blip throughout, so it never reaches the floor."""
    rng = random.Random(seed)
    days = _days(n, _start_for(ROUTE_BAR, "2026-11-16"))
    calls, panel, st = [], {}, OFF
    for i, d in enumerate(days):
        vix = 10 + 20 * rng.random()
        panel[d] = {"vix": vix, "term_ratio": 0.9, "participation": 0.4,
                    "rho_proxy": 0.2}
        calls.append({"as_of_bar": d, "declared_regime": st,
                      "margin": round(rng.random(), 3)})
        early = i < 800
        if st == OFF:
            if rng.random() < (0.06 if early else 0.15):
                st = ON if rng.random() < 0.8 else DIS
        elif st == ON:
            hazard = 0.4 if early else 0.6 / (1 + math.exp(-(vix - 25) / 2))
            if rng.random() < hazard:
                st = OFF if rng.random() < 0.97 else DIS
        else:
            if rng.random() < 0.7:
                st = OFF
    return days, calls, panel


@pytest.fixture(scope="module")
def world():
    return _world()


def _models(world, *, upto=None):
    """The models as the loop builds them: `route_from` is NOT passed, so
    the shipped `REFIT_ROUTE_FROM` decides."""
    L = _loop()
    days, calls, panel = world
    assert days[ROUTE_BAR] == L.REFIT_ROUTE_FROM
    models, why = L.fragility_models(calls[:upto] if upto else calls, panel,
                                     fit_through=days[700])
    assert models, why
    return models


def _feats(world, i):
    days, _, panel = world
    return RX.features_from(panel[days[i]], age=3, margin=0.2,
                            prior=panel[days[i - 5]])


# --------------------------------------------------------------- the plant

def test_a_refused_state_gains_a_model_once_it_crosses_the_floor(world):
    """THE PLANT. On HEAD before CL-725 the pinned set answered RISK_ON at its
    base rate for ever; with the route it is MODEL from the route's day and
    BASE_RATE on every bar before it — nothing is back-dated."""
    # Only what HEAD already had is touched before the assertion, so the
    # plant fails on HEAD for its behaviour, not for a missing name.
    days, calls, panel = world
    m, why = _loop().fragility_models(calls, panel, fit_through=days[700])
    assert m, why
    before = m["monitor"].assess(state=ON, features=_feats(world, 1299),
                                 computed_at=days[1299])
    assert before.basis == "BASE_RATE", "the world must refuse RISK_ON"
    after = m["monitor"].assess(state=ON, features=_feats(world, 1300),
                                computed_at=days[1300])
    assert after.basis == "MODEL", (
        "RISK_ON holds far more than the floor by 2026-11-16 and is still "
        "answered at the pinned set's base rate: no refit route")
    assert m["refits"] and m["refits"][0]["states"] == [ON]


def test_the_twin_a_state_under_the_floor_stays_at_its_base_rate(world):
    """GREEN TWIN on the same path: DISLOCATION never reaches 200, so the
    route leaves it at a base rate and says why."""
    days = world[0]
    m = _models(world)
    late = m["monitor"].assess(state=DIS, features=_feats(world, 1450),
                               computed_at=days[1450])
    assert late.basis == "BASE_RATE"
    assert DIS in m["monitor_sets"][-1].parameters["refused"]


# ------------------------------------------------------------ bitemporality

def test_the_chain_is_bitemporal_and_supersedes_never_edits(world):
    days = world[0]
    m = _models(world)
    s0, s1 = m["monitor_sets"]
    assert s0.effective_to == s1.effective_from == days[1300]
    assert s1.supersedes == s0.full_id
    assert s1.fit_input_span_end == days[1299] < s1.effective_from
    assert s1.recorded_at <= s1.effective_from
    store = RX.ParameterStore(m["monitor_sets"])
    assert store.resolve(effective_at=days[1299], family=RX.FAMILY) is s0
    assert store.resolve(effective_at=days[1300], family=RX.FAMILY) is s1
    a0, a1 = m["aligned_sets"]
    assert a1.supersedes == a0.full_id and a0.effective_to == days[1300]


def test_a_state_that_had_a_model_is_carried_unchanged(world):
    m = _models(world)
    s0, s1 = m["monitor_sets"]
    assert "weights" in s0.parameters["per_state"][OFF]
    assert s1.parameters["per_state"][OFF] == s0.parameters["per_state"][OFF]
    assert s1.parameters["refitted"] == {ON: s1.fit_input_span_end}


def test_the_refit_reads_only_outcomes_arrived_before_it(world):
    """No look-ahead: the refit's RISK_ON n is exactly the RISK_ON bars whose
    five-bar outcome had arrived by the bar before the route's day."""
    days, calls, _ = world
    m = _models(world)
    j, H = 1300, RX.HORIZON_BARS
    expect = sum(1 for i, c in enumerate(calls)
                 if c["declared_regime"] == ON and i + H <= j - 1)
    assert m["monitor_sets"][1].parameters["per_state"][ON]["n"] == expect


def test_the_route_never_backdates_to_the_crossing_day(world):
    """The count crosses the floor well before the route's day; the set is
    still effective only from the route's day."""
    days, calls, _ = world
    H, n = RX.HORIZON_BARS, 0
    crossed = None
    for j in range(H, len(calls)):
        n += calls[j - H]["declared_regime"] == ON
        if n >= RX.MIN_OBSERVATIONS:
            crossed = j
            break
    assert crossed is not None and crossed < 1290
    assert _models(world)["refits"][0]["effective_from"] == days[1300]


# ------------------------------------------------- one path, sweep and poll

def test_the_poll_path_reproduces_the_sweep_chain(world):
    """Appending calls one at a time (the poll) gives the chain the startup
    sweep gives over the same calls, so a restart cannot change which set
    answered a bar."""
    L = _loop()
    days, calls, panel = world
    batch = _models(world, upto=1400)
    inc = _models(world, upto=1250)
    for k in range(1250, 1400):
        inc, _ = L.refit_route(inc, calls[:k + 1], panel)
    key = lambda m: [(s.instance_id, s.effective_from, s.effective_to,  # noqa: E731
                      s.parameters["per_state"].get(ON))
                     for s in m["monitor_sets"]]
    assert key(inc) == key(batch)
    assert inc["refit_checked_through"] == batch["refit_checked_through"]


def test_the_route_is_bounded_and_idempotent(world):
    L = _loop()
    days, calls, panel = world
    m = _models(world)
    again, events = L.refit_route(m, calls, panel)
    assert events == [] and len(again["monitor_sets"]) == 2
    # a state refused for its MINORITY at the floor does not reopen
    s1 = m["monitor_sets"][-1]
    per = dict(s1.parameters["per_state"])
    per["X"] = {"base_rate": 0.99, "n": 250}
    s1x = dataclasses.replace(s1, parameters={**s1.parameters,
                                              "per_state": per})
    assert RX.needs_refit(s1x, {"X": 900}) == []


def test_before_the_route_day_the_loop_behaves_as_it_did(world):
    """With the route's day past the world, the models are the pinned set
    alone — F33's pin is untouched."""
    L = _loop()
    days, calls, panel = world
    m, _ = L.fragility_models(calls, panel, fit_through=days[700],
                              route_from="2099-01-01")
    m2, _ = L.fragility_models(calls[:1000], panel, fit_through=days[700],
                               route_from="2099-01-01")
    assert len(m["monitor_sets"]) == 1 and m["refits"] == []
    assert m["refit_checked_through"] is None
    assert m2["monitor_sets"][0].instance_id == m["monitor_sets"][0].instance_id
    assert m["effective_from"] == m2["effective_from"]


# ------------------------------------------------------ the module refuses

def test_refit_states_refuses_lookahead_and_backwards_sets(world):
    days, calls, panel = world
    m, _ = _loop().fragility_models(calls, panel, fit_through=days[700],
                                    route_from="2099-01-01")
    s0 = m["monitor_sets"][0]
    obs = [{"ts": days[0], "state": ON, "ends": True,
            **{c: 0.0 for c in RX.COVARIATES}}]
    with pytest.raises(RX.ExitMonitorError):
        RX.refit_states(s0, obs, [ON], fit_input_span_end=days[900],
                        recorded_at=days[900], effective_from=days[900])
    with pytest.raises(RX.ExitMonitorError):
        RX.refit_states(s0, obs, [ON], fit_input_span_end=days[1],
                        recorded_at=days[1], effective_from=s0.effective_from)
    with pytest.raises(RX.ExitMonitorError):
        RX.refit_states(s0, obs, [], fit_input_span_end=days[900],
                        recorded_at=days[900], effective_from=days[901])


def test_the_forward_score_reads_each_state_apart():
    L = _loop()
    rows = []
    for i, d in enumerate(_days(40, "2026-01-01")):
        st = ON if (i // 4) % 2 else OFF
        rows.append({"as_of_bar": d, "declared_regime": st,
                     "fragility": {"p_exit_within_5": (i % 4) / 4,
                                   "basis": "MODEL", "model_version": "v"},
                     "forecast_5": {"candidate": {ON: .5, OFF: .5},
                                    "climatology": {ON: .5, OFF: .5}}})
    out = L.score_recorded_calls(rows)
    assert set(out["monitor_by_state"]) == {ON, OFF}
    assert sum(v["n"] for v in out["monitor_by_state"].values()) \
        == out["monitor_n"]
