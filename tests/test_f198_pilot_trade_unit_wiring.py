"""F198-PILOT-TRADE-UNIT-WIRING (CL-37, CL-38, CL-786): the cell pipeline carries
ONE trade unit, completed round trips on the development span, from sizing to
the pilot's count to the toll gate, and records it in both units.

Plants (RED on 58937951, before the build) and their healthy twins, per R-24.
Research: `research/R-F198-pilot-trade-unit-wiring.md`.
"""
from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest

from adaptive_apex.research import delay_sweep as ds
from adaptive_apex.research import fold_refit as fr
from adaptive_apex.research import pilot_test as pt
from adaptive_apex.research.pilot_test import round_trips, run_pilot, window_bars_for
from adaptive_apex.research.spawn import spawn

REPO = Path(__file__).resolve().parents[1]

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _periodic(n, on=5, off=5):
    """Long `on` bars, flat `off` bars: one completed trip per (on + off) bars."""
    return [1 if (i % (on + off)) >= off else 0 for i in range(n)]


def _series(n, step=0.001):
    return [(f"d{i:05d}", 100.0 * math.exp(step * i * (1 if i % 3 else -0.5))) for i in range(n)]


def _pipeline_source() -> str:
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    return "\n".join(ln for ln in pipe.splitlines() if not ln.strip().startswith("#"))


# --------------------------------------------------------------------------- CL-786: the unit, in both units

def test_plant_trade_unit_records_flips_and_round_trips():
    u = pt.trade_unit([0, 1, 1, 0, 1, 0, 0])
    assert (u.bars, u.flips, u.opened, u.completed) == (7, 4, 2, 2)
    assert u.trips_per_bar == pytest.approx(2 / 7)
    rec = u.record()
    assert rec["flips"] == 4 and rec["round_trips_completed"] == 2 and rec["round_trips_opened"] == 2
    assert rec["bars"] == 7


def test_trade_unit_of_a_flat_sequence_is_zero():
    u = pt.trade_unit([0] * 20)
    assert (u.flips, u.opened, u.completed, u.trips_per_bar) == (0, 0, 0, 0.0)


def test_a_size_change_is_a_flip_and_not_a_trade_so_the_k08_relation_can_see_it():
    u = pt.trade_unit([0, 0.5, 1.0, 0.5, 0])
    assert (u.flips, u.opened, u.completed) == (4, 1, 1)
    assert u.flips != u.opened + u.completed          # what K08's count relation reads


def test_prior_counts_the_transition_into_the_first_bar():
    assert pt.trade_unit([0, 1, 0], prior=1).completed == 2
    assert pt.trade_unit([0, 1, 0], prior=0).completed == 1


# --------------------------------------------------------------------------- CL-37: sizing in round trips

def test_plant_a_window_sized_from_the_unit_holds_the_minimum():
    pos = _periodic(4000)
    u = pt.trade_unit(pos[:3000])
    need = window_bars_for(minimum_trades=30, trips_per_bar=u.trips_per_bar)
    assert 300 <= need <= 303          # 299 completed in 3,000 bars (the last trip is open)
    assert round_trips(pos[3000 - need:3000], prior=pos[3000 - need - 1])[1] >= 30


def test_twin_the_old_flips_rate_sizes_half_a_window():
    """The arithmetic the loop used before F198, kept as the reference it was wrong against."""
    pos = _periodic(4000)
    flips_rate = sum(1 for i in range(1, 3000) if pos[i] != pos[i - 1]) / 3000
    need = window_bars_for(minimum_trades=30, trips_per_bar=flips_rate)
    assert round_trips(pos[3000 - need:3000], prior=pos[3000 - need - 1])[1] == 15


# --------------------------------------------------------------------------- the toll gate and the delay sweep

def test_plant_capture_per_trip_is_gross_per_completed_round_trip():
    n = 1000
    pos = _periodic(n)
    series = _series(n)
    posmap = dict(enumerate(pos))
    iidx = {d: i for i, (d, _) in enumerate(series)}
    dates = [d for d, _ in series]
    u = pt.trade_unit(pos)
    gross = sum(math.log(series[i][1] / series[i - 1][1]) for i in range(1, n) if pos[i - 1])
    cap = fr.capture_per_trip(series, posmap, iidx, dates, warmup=0, trips_per_bar=u.trips_per_bar)
    assert cap == pytest.approx(gross / u.completed, rel=1e-12)


def test_plant_the_delay_curve_reads_the_same_round_trips():
    n = 600
    pos = _periodic(n)
    series = _series(n)
    posmap = dict(enumerate(pos))
    dates = [d for d, _ in series]
    u = pt.trade_unit(pos)
    row = ds.curve(series, posmap, dates, warmup=0, trips_per_bar=u.trips_per_bar, max_delay=1)[0]
    use = [d for d in dates if int(d[1:]) > 1]
    gross = sum(math.log(series[i][1] / series[i - 1][1]) for i in range(2, n) if pos[i - 1])
    assert row["capture"] == pytest.approx(gross / (u.trips_per_bar * len(use)), rel=1e-12)


# --------------------------------------------------------------------------- CL-38 and CL-786: the pilot row

@pytest.fixture
def strategy(tmp_path):
    return spawn(tmp_path / "spawn_pool.jsonl", strategy_id="F198", spawned_on="2026-11-19",
                 shape="breakout", convention_cutoff="2026-08-25", instrument="SPY",
                 bar_size="1d", origin="mechanism-cited",
                 origin_reference="Dennis & Eckhardt (1983)", mechanism_stated=True,
                 e_fields=E_FIELDS, route="harness")


def test_plant_the_pilot_row_carries_both_units(tmp_path, strategy):
    pos = _periodic(2000)
    net = [0.001 if p else 0.0 for p in pos]
    dev_n = 1500
    u = pt.trade_unit(pos[:dev_n])
    v = run_pilot(tmp_path / "pool.jsonl", strategy=strategy, in_sample_returns=net[:dev_n],
                  holdout_start_index=dev_n, minimum_trades=30,
                  minimum_trades_provenance="test: a priori", trips_per_bar=u.trips_per_bar,
                  regime_labels={f"{i:06d}": ("A" if (i // 50) % 2 else "B", "FILTERED")
                                 for i in range(dev_n)},
                  run_on="2026-11-19", in_sample_positions=pos[:dev_n])
    assert v.count_basis == "positions" and v.completed_trades == 30
    assert v.window_flips == 60 and v.window_opened == 30
    assert "60 flips" in v.reason and "30 completed" in v.reason


# --------------------------------------------------------------------------- the live wiring

def _run_pilot_keywords(live: str) -> set:
    tree = ast.parse("def _f():\n" + "\n".join("    " + ln for ln in live.splitlines()))
    kws = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "run_pilot":
            kws |= {k.arg for k in node.keywords}
    return kws


def test_plant_the_pipeline_hands_the_pilot_its_positions():
    live = _pipeline_source()
    assert "in_sample_positions" in _run_pilot_keywords(live)


def test_plant_the_pipeline_sizes_in_round_trips_on_the_development_span():
    live = _pipeline_source()
    assert "flips / len(posmap)" not in live
    assert "trips_bar / 2" not in live
    assert "TURNOVER.get(" not in live
    assert "trade_unit(" in live


def test_plant_the_judged_row_records_the_trade_unit():
    assert 'row["trade_unit"]' in _pipeline_source()


def test_twin_the_pipeline_still_parses_and_calls_the_pilot_once():
    live = _pipeline_source()
    assert live.count("run_pilot(") == 1
