"""F12-ENSEMBLE-STATION: CL-361 (a+), CL-362 (a) and CL-783, as ratified
2026-11-17 (ledger 3070381a, 8e7c4dc9; research/R-F12-station-four-step.md
sections 9-10).

Each plant is the fault as it stood; each twin is the same path, healthy.
"""
from __future__ import annotations

import json
import math

import pytest

from adaptive_apex.research import cell_cost as cc
from adaptive_apex.research import spec_ensemble as se
from adaptive_apex.research import station_doors as sd
from adaptive_apex.research import trial_registry as tr

DAY = "2026-11-17"
R = [0.0, 0.03, -0.02, 0.05, -0.04, 0.01, 0.02, -0.03]
DATES = [f"2026-01-{i + 1:02d}" for i in range(len(R))]


def _two(a, b):
    return {"a": a, "b": b}


# ------------------------------------------------------------ CL-362

def test_plant_fractional_station_earns_the_constant_mix():
    """PLANT (CL-362): half the members long earns ln(1 + 0.5 (e^r - 1)),
    not 0.5 r. Fails on the old `prev * logret` form."""
    st = se.ensemble(_two([1] * 8, [0] * 8), dates=DATES, logret=R, cost=0.0)
    for i in range(1, 8):
        assert st.gross[i] == pytest.approx(math.log1p(0.5 * math.expm1(R[i])),
                                            abs=1e-15)
        assert abs(st.gross[i] - 0.5 * R[i]) > 1e-6
    assert st.record()["return_form"] == "constant_mix"


def test_twin_zero_one_station_earns_its_log_return_exactly():
    """TWIN: at p-bar in {0, 1} the constant mix IS the log return, bit for
    bit, and a proportional charge is c/2 x |change| exactly (the old
    arithmetic)."""
    pos = [0, 1, 1, 0, 1, 1, 1, 0]
    st = se.ensemble(_two(pos, pos), dates=DATES, logret=R, cost=0.004)
    prev = 0
    for i in range(8):
        assert st.gross[i] == (R[i] if prev else 0.0)
        assert st.net[i] == st.gross[i] - 0.002 * abs(pos[i] - prev)
        prev = pos[i]


# ------------------------------------------------------------ CL-361 (a+)

def _fx_charge():
    ch = cc.order_charge("EURUSD.FOREX", as_of=DAY, round_trip=0.0)
    assert ch.kind == "registry", "the registry prices EURUSD on IBKR"
    return ch


def test_plant_partial_change_pays_the_whole_minimum():
    """PLANT (CL-361): a change of 0.5 on a per-order-minimum venue is ONE
    order, charged the registry at its own value (USD 2,500), which carries
    the whole USD 2.00 minimum — more than half of the whole order's charge.
    The old linear charge paid exactly half."""
    ch = _fx_charge()
    whole = ch.usd(5_000.0, True) / 5_000.0
    st = se.ensemble(_two([1] * 8, [0] * 8), dates=DATES, logret=R,
                     cost=0.0, charge=ch)
    assert st.net[0] == pytest.approx(-ch.usd(2_500.0, True) / 5_000.0, abs=1e-15)
    assert -st.net[0] > 0.5 * whole + 1e-9


def test_twin_whole_order_at_the_notional_is_the_registry_round_trip():
    """TWIN (I1): a whole entry and exit at the starting equity cost the
    registry's own round trip at the creation notional — the scalar the
    judge already charges a 0/1 path."""
    ch = _fx_charge()
    rt = cc.registry_cost("EURUSD.FOREX", as_of=DAY).round_trip
    assert ch.fraction(1.0, 1.0) + ch.fraction(-1.0, 1.0) == pytest.approx(rt, rel=1e-12)


def test_charge_reads_the_station_own_equity_at_the_bar_start_I7():
    """I7: each charge equals registry(|d| x E_{k-1}) / E_{k-1}, E recomputed
    from the station's own emitted net stream (never the bar's own close)."""
    ch = _fx_charge()
    a = [0, 1, 1, 0, 1, 1, 0, 1]
    b = [0, 0, 1, 1, 1, 0, 0, 1]
    st = se.ensemble(_two(a, b), dates=DATES, logret=R, cost=0.0, charge=ch)
    E, prev = 5_000.0, 0.0
    for i, p in enumerate(st.positions):
        d = p - prev
        c = ch.usd(abs(d) * E, d > 0) / E if d else 0.0
        assert st.net[i] == pytest.approx(st.gross[i] - c, abs=1e-15)
        E *= math.exp(st.net[i])
        prev = p


def test_frozen_equity_reduces_to_a_I6():
    """I6: with the equity multiple held at 1 the charge is (a), the registry
    at |d| x the notional."""
    ch = _fx_charge()
    for d in (0.25, -0.5, 1.0):
        assert ch.fraction(d, 1.0) == pytest.approx(
            ch.usd(abs(d) * 5_000.0, d > 0) / 5_000.0, abs=1e-18)


def test_unpriced_cell_is_charged_its_scalar_as_a_rate():
    """No registry, no minimum invented: the scalar is charged as a rate."""
    ch = cc.order_charge("ZZZNOTREAL.US", as_of=DAY, round_trip=0.01,
                         share_price_usd=10.0)
    assert ch.kind == "proportional"
    assert ch.fraction(0.3, 0.001) == 0.005 * 0.3


def test_ruin_floor_books_the_loss_once_and_stops():
    """The station is ruined at RUIN_FLOOR of its start: the floor is booked
    on the ruin bar and nothing is earned after it."""
    ch = _fx_charge()
    crash = [0.0, -9.0, 0.5, 0.5]
    st = se.ensemble(_two([1, 1, 1, 1], [1, 1, 1, 1]), dates=DATES[:4],
                     logret=crash, cost=0.0, charge=ch)
    assert st.ruined_at == 1
    assert sum(st.net[:2]) == pytest.approx(math.log(se.RUIN_FLOOR), abs=1e-12)
    assert st.net[2:] == (0.0, 0.0)


def test_fill_split_prices_with_the_same_charge_and_form():
    """`priced` (CL-476's fill split) earns the constant mix per leg and
    charges the change at the station's running equity, as `ensemble`."""
    ch = _fx_charge()
    st = se.ensemble(_two([1] * 8, [0, 0, 1, 1, 0, 0, 1, 1]), dates=DATES,
                     logret=R, cost=0.0, charge=ch)
    sa = tuple(r / 3 for r in R)
    sb = tuple(2 * r / 3 for r in R)
    p = sd.priced(st, (sa, sb))
    assert p.charge is ch
    E, prev2, prev = 5_000.0, 0.0, 0.0
    for i, x in enumerate(st.positions):
        g = se.constant_mix(prev2, sa[i]) + se.constant_mix(prev, sb[i])
        d = prev - prev2
        c = ch.usd(abs(d) * E, d > 0) / E if d else 0.0
        assert p.net[i] == pytest.approx(g - c, abs=1e-15)
        E *= math.exp(p.net[i])
        prev2, prev = prev, x


def test_leave_one_bet_out_neighbours_carry_the_station_charge(monkeypatch):
    """A plateau neighbour is charged as the station is, never at a default."""
    seen = []
    real = se.ensemble

    def spy(*a, **k):
        seen.append(k.get("charge"))
        return real(*a, **k)
    ch = _fx_charge()
    series = [(f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}", 100 + (i % 7) - (i % 3))
              for i in range(120)]
    labels = {d: "UP" for d, _ in series}
    grid = [{"n": 2}, {"n": 3}, {"n": 5}]

    def fn(s, i, params, pos):
        return 1 if s[i][1] > s[i - params["n"]][1] else 0
    b = sd.build(series, fn, grid, cost=0.0, labels=labels, warmup=10,
                 line=2.0, charge=ch)
    monkeypatch.setattr(se, "ensemble", spy)
    sd.leave_one_bet_out(b, labels=labels, min_bars=1)
    assert seen and all(c is ch for c in seen)


# ------------------------------------------------------------ CL-783

def _trial(**kw):
    return tr.Trial(trial_id="T-1", date=DAY, trial_type=tr.TrialType.EPISODE,
                    basis="a spawned episode, F12 CL-783 test", **kw)


def test_plant_trial_row_carries_the_frozen_w_form(tmp_path):
    """PLANT (CL-783): the trial row carries `w_form`. On the old record the
    key was absent and K02's constant-field rule could not see it."""
    pool = tmp_path / "pool.jsonl"
    tr.register(pool, _trial(strategy_id="S-1", w_form="flat"))
    row = json.loads(pool.read_text(encoding="utf-8").splitlines()[0])
    assert row["w_form"] == "flat"
    assert tr.read(pool)[0].w_form == "flat"


def test_twin_version_two_row_reads_none(tmp_path):
    """TWIN: a row written before version 3 has no key and reads None."""
    pool = tmp_path / "pool.jsonl"
    row = {k: None for k in tr.RECORD_FIELDS_V2} | {
        "event": "REGISTERED", "trial_id": "T-0", "date": DAY,
        "trial_type": tr.TrialType.EPISODE.value, "basis": "a version-2 row, written before",
        "retrospective": False}
    pool.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert tr.read(pool)[0].w_form is None
