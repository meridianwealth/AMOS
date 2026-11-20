"""F254 / CL-937 — the data gate's a-priori turnover in COMPLETED round trips.

R-CL895-1 option C, built PROVISIONALLY (Hussain's direction, ledger 0766b79b;
research/R-CL895-1-gate-turnover-prior.md, READY, results 5cff2df2): the
gate's prior is the flips table halved, one figure for the loop, the drill and
every caller, by ONE named conversion (`data_gate.completed_trips_prior`).

Plants (RED on the head before this build, ea659c3f):
  * the drill hands the gate the loop's own prior (it mirrored 0.0176, the
    wrong family AND the wrong unit, against the loop's 0.0024 flips);
  * the loop's gate prior is `min(TURNOVER) / 2` and `prepare_instrument`
    hands that name, not the flips minimum;
  * the kk-queue and first-pass gate calls convert through the same function;
  * a cell's reason says "completed round trips", and the loop's record
    says the figure is measured on DAILY bars and is not conservative at an
    intraday bar size (R-CL895-1 E1, measured).
Twin (GREEN on both): the gate's arithmetic is unchanged for a given prior.
Guard (part 2 of the recommendation): every family in `TURNOVER` is
long-or-flat, the one condition under which the factor 2 is exact; a planted
reversing family is flagged.
"""
from __future__ import annotations

import ast
import datetime as _dt
import pathlib
import random

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _lb():
    import scripts.loop_background as lb
    return lb


def _dated_labels(n: int, label: int = 0):
    d, out = _dt.date(2015, 1, 5), {}
    closes = {}
    while len(out) < n:
        if d.weekday() < 5:
            out[d.isoformat()] = (float(label), "FILTERED")
            closes[d.isoformat()] = 100.0 + len(out) * 0.01
        d += _dt.timedelta(days=1)
    return closes, out


def _evaluate(prior: float, bars: int = 1000):
    from adaptive_apex.research import data_gate as dg
    closes, labels = _dated_labels(bars)
    return dg.evaluate(
        instrument="T", dated_closes=closes, fields_present=["close"],
        bar_size="1d", provenance="vendor cache via get_bars(interval=1d, "
        "fetched_on=2026-11-20); adjusted closes", tradeable=True,
        regime_labels=labels, family_trips_per_bar=prior,
        minimum_trades_per_cell=30,
        minimum_trades_provenance="chosen a priori: test")


def _function_call_arg(path: str, func: str, kwarg: str) -> str:
    """Source of `kwarg=` on every call inside `func` (top level) of `path`."""
    src = (REPO / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    segs = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == func:
            for c in ast.walk(node):
                if isinstance(c, ast.Call):
                    for k in c.keywords:
                        if k.arg == kwarg:
                            segs.append(ast.get_source_segment(src, k.value))
    return segs


# ---- plants ---------------------------------------------------------------

def test_red_plant_the_drill_hands_the_gate_the_loops_own_prior():
    """drill_real mirrored 0.0176 (`ts_momentum`'s flips) while the loop used
    `log_corridor`'s 0.0024 flips: two owners, one figure (R-CL895-1 F1)."""
    from adaptive_apex.health import drill_real as dr
    lb = _lb()
    import numpy as np
    args = dr.frame_to_gate_args({"close": np.linspace(100, 110, 600)},
                                 "2026-11-20")
    assert args["family_trips_per_bar"] == pytest.approx(
        min(lb.TURNOVER.values()) / 2)


def test_red_plant_the_loops_gate_prior_is_in_completed_round_trips():
    lb = _lb()
    assert getattr(lb, "GATE_TRIPS_PER_BAR", None) == pytest.approx(
        min(lb.TURNOVER.values()) / 2)
    segs = _function_call_arg("scripts/loop_background.py",
                              "prepare_instrument", "family_trips_per_bar")
    assert segs == ["GATE_TRIPS_PER_BAR"], segs


@pytest.mark.parametrize("path,func", [
    ("scripts/loop_kk_queue.py", "_screen_single"),
    ("scripts/loop_first_pass.py", "main"),
])
def test_red_plant_the_other_gate_calls_convert_by_the_one_function(path, func):
    src = (REPO / path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    segs = []
    for name in funcs:
        segs += _function_call_arg(path, name, "family_trips_per_bar")
    assert segs, f"{path}: no gate call found"
    for s in segs:
        if "completed_trips_prior(" in s:
            continue
        # a module constant is admitted only if IT is the conversion
        assign = [n for n in tree.body if isinstance(n, ast.Assign)
                  and any(getattr(t, "id", None) == s for t in n.targets)]
        assert assign and "completed_trips_prior(" in ast.get_source_segment(
            src, assign[0].value), f"{path}: {s} is not converted"


def test_red_plant_a_cell_says_completed_round_trips():
    v = _evaluate(0.001)
    cell = v.cells[0]
    assert not cell.can_test
    assert "completed round trips" in cell.reason
    assert "estimated trades (bars x a-priori turnover)" not in cell.reason


def test_red_plant_the_record_states_daily_measurement_and_its_intraday_limit():
    """E1 FAILED (3 of 10 instruments at 1h): the record may not say
    'conservative across families' of an intraday record."""
    src = (REPO / "scripts/loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "prepare_instrument")
    body = ast.get_source_segment(src, fn)
    assert "the conservative reading across families\")" not in body
    from adaptive_apex.research import data_gate as dg
    daily = dg.turnover_basis("1d")
    intraday = dg.turnover_basis("1h")
    assert "completed round trips" in daily and "daily" in daily
    assert "NOT conservative" in intraday
    assert "NOT conservative" not in daily
    assert "turnover_basis(" in body


# ---- twin -----------------------------------------------------------------

def test_green_twin_the_gate_arithmetic_is_unchanged_for_a_given_prior():
    """bars x prior >= minimum, as R-CL-22 rules it: 1000 x 0.03 = 30 tests,
    1000 x 0.029 = 29 does not."""
    assert _evaluate(0.03).cells[0].can_test
    assert not _evaluate(0.029).cells[0].can_test
    assert _evaluate(0.03).cells[0].estimated_trades == pytest.approx(30.0)


# ---- the conversion and its guard ----------------------------------------

def test_the_conversion_is_one_named_factor_with_its_basis():
    from adaptive_apex.research import data_gate as dg
    assert dg.FLIPS_PER_COMPLETED_TRIP == 2.0
    assert dg.completed_trips_prior(0.0024) == pytest.approx(0.0012)
    assert "F198" in dg.FLIPS_PER_COMPLETED_TRIP_BASIS
    assert "long-or-flat" in dg.FLIPS_PER_COMPLETED_TRIP_BASIS
    with pytest.raises(dg.DataGateMisuse):
        dg.completed_trips_prior(-0.01)


def _synthetic_series(n=3000, seed=937):
    rng = random.Random(seed)
    d, px, out = _dt.date(2010, 1, 4), 100.0, []
    while len(out) < n:
        if d.weekday() < 5:
            px *= 1 + rng.gauss(0.0003, 0.02)
            out.append((d.isoformat(), px))
        d += _dt.timedelta(days=1)
    return out


def _long_or_flat_breaks(positions):
    """Why the factor 2 would NOT hold of these positions, or '' if it does.
    A long-or-flat rule holds 0 or 1 (sign; a size change is a flip with no
    trip); the measured ratio is the pre-registered [1.9, 2.1] (P1)."""
    from adaptive_apex.research.pilot_test import trade_unit
    bad = sorted({p for p in positions if p not in (0, 1)})
    if bad:
        return f"positions outside {{0, 1}}: {bad[:4]}"
    u = trade_unit(positions)
    if u.completed >= 10 and not 1.9 <= u.flips / u.completed <= 2.1:
        return f"flips per completed trip {u.flips / u.completed:.2f}"
    return ""


#: Families that take no position on a synthetic DAILY close series: each is
#: defined by an event or an intraday shape a random walk does not carry
#: (R-CL895-1 F6 and E2: they complete no trip on daily closes at 0 of 10
#: instruments, and none at 1h). Not exercised here, so not proven
#: long-or-flat by this test; they never set the minimum, which is the
#: figure the conversion is applied to.
NOT_EXERCISED_ON_DAILY_CLOSES = {"abnormal_day_momentum", "intraday_momentum",
                                 "nr7_close"}


def test_every_turnover_family_is_long_or_flat():
    """Part 2 of R-CL895-1 section 3.2: the factor 2 is exact only for a
    long-or-flat rule. A family added to `TURNOVER` that reverses or scales
    fails here, before the halved figure under-states its trips."""
    lb = _lb()
    import scripts.run_specifications as rs
    from adaptive_apex.research.pilot_test import rule_positions
    series = _synthetic_series()
    failures, idle = [], []
    for f in sorted(lb.TURNOVER):
        assert f in rs.SINGLE and f in rs.GRIDS, f"{f}: no rule to exercise"
        pm = rule_positions(series, rs.SINGLE[f], rs.GRIDS[f][1],
                            warmup=rs.WARMUP)
        pos = [pm[i] for i in sorted(pm)]
        if not any(pos):
            idle.append(f)
            continue
        why = _long_or_flat_breaks(pos)
        if why:
            failures.append(f"{f}: {why}")
    assert not failures, failures
    assert set(idle) <= NOT_EXERCISED_ON_DAILY_CLOSES, (
        "a family takes no position on the synthetic series and is not "
        f"declared: {sorted(set(idle) - NOT_EXERCISED_ON_DAILY_CLOSES)}")


def test_the_guard_flags_a_planted_reversing_family():
    """P1's plant: a rule that reverses long to short makes ONE flip per
    completed trip, so halving would under-state its trips by two."""
    rng = random.Random(1937)
    pos, p = [], 1
    for _ in range(2000):
        if rng.random() < 0.05:
            p = -p
        pos.append(p)
    assert _long_or_flat_breaks(pos)
    scaled = [0, 1, 2, 1, 0] * 50
    assert _long_or_flat_breaks(scaled)
    assert _long_or_flat_breaks([0, 1, 1, 0] * 50) == ""
