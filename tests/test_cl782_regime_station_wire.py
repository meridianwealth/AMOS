"""F11 / CL-782 (register row L21, CL-52's call site): the nested regime-weight
station, wired beside the creation judge.

The plants were written BEFORE the build and run on bee20dfa (each fails there):
the station raised on a strategy judged twice, on an empty pool, on a pool or
benchmark that does not cover the stream, and on no measured hold; the loop had
no seam; the judged row carried no record; Q29 read NOT_WIRED. The twins hold
the station's happy path and the direct judge caller's untouched pool.
Research: `research/R-CL782-regime-station-wire.md`.
"""

from __future__ import annotations

import inspect
import json
import math
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.research import regime_weight_test as rw  # noqa: E402
from adaptive_apex.research.regime_lag import measure_lag  # noqa: E402
from adaptive_apex.research.spawn import spawn  # noqa: E402
from adaptive_apex.research.trial_registry import count, read  # noqa: E402

E_FIELDS = {
    "E9_entry": "close >= highest close of prior 20 bars [CONVENTION]",
    "E10_exit": "close <= lowest close of prior 10 bars [CONVENTION]",
    "E11_holding": "none (conditional exit)",
    "E12_lookback": "20 bars + 252 warm-up",
    "E13_sizing": "full",
    "E14_benchmark": "buy-and-hold of the same instrument",
}


def _strategy(tmp_path, w_form="flat", sid="N782"):
    return spawn(tmp_path / f"spawn-{sid}.jsonl", strategy_id=sid,
                 spawned_on="2026-08-28", shape="breakout",
                 convention_cutoff="2026-08-25", instrument="SPY",
                 bar_size="1d", origin="mechanism-cited",
                 origin_reference="Dennis & Eckhardt (1983)",
                 mechanism_stated=True, e_fields=E_FIELDS, w_form=w_form,
                 route="harness")


def _lag():
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    return measure_lag(calls, truth)


def _returns(n=300, seed=4):
    rng = random.Random(seed)
    return {f"d{i:04d}": rng.gauss(0.0005, 0.01) for i in range(n)}


def _station(pool, strategy, **over):
    r = _returns()
    kw = dict(strategy=strategy, dated_returns=r,
              benchmark_returns={d: 0.0003 for d in r}, lag=_lag(),
              median_hold_bars=10.0, pool_returns={"other": [0.0001] * len(r)},
              run_on="2026-08-28", seed=7, cost_basis="net of registry cost")
    kw.update(over)
    # F06 / CL-1469: the station registers no look without its window's
    # FILTERED composition, so the helper hands labels over the stream's dates.
    kw.setdefault("regime_labels", {d: ("LOW_VOLATILITY_RANGE", "FILTERED") for d in kw["dated_returns"]})
    return rw.run_station(pool, **kw)


# ---- the station is total over the loop's real inputs (plants) ---------------

def test_a_strategy_judged_twice_is_refused_not_raised(tmp_path):
    """PLANT: `register` refuses a second `-NESTED` id; the station raised it."""
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path)
    assert _station(pool, s).status == "RAN"
    before = count(pool)
    again = _station(pool, s)
    assert again.status == "REFUSED" and "already registered" in again.reason
    assert count(pool) == before, "a refusal consumes no trial"


def test_an_empty_pool_is_refused_and_registers_no_trial(tmp_path):
    """PLANT: SPA raised on an empty pool AFTER the trial was registered."""
    pool = tmp_path / "pool.jsonl"
    rec = _station(pool, _strategy(tmp_path), pool_returns={})
    assert rec.status == "REFUSED" and "empty pool" in rec.reason
    assert count(pool) == 0


def test_a_pool_member_of_another_length_is_refused(tmp_path):
    pool = tmp_path / "pool.jsonl"
    rec = _station(pool, _strategy(tmp_path), pool_returns={"short": [0.0] * 10})
    assert rec.status == "REFUSED" and "short" in rec.reason
    assert count(pool) == 0


def test_a_benchmark_missing_a_date_is_refused_never_read_as_zero(tmp_path):
    """PLANT: `run_nested_test` reads a missing benchmark date as 0.0."""
    pool = tmp_path / "pool.jsonl"
    r = _returns()
    bench = {d: 0.0003 for d in list(r)[:-1]}
    rec = _station(pool, _strategy(tmp_path), benchmark_returns=bench)
    assert rec.status == "REFUSED" and "benchmark" in rec.reason
    assert count(pool) == 0


@pytest.mark.parametrize("hold", [0.0, None, -3.0, float("nan")])
def test_no_measured_hold_is_refused_not_raised(tmp_path, hold):
    """PLANT: `door_passes` raises RegimeLagMisuse on a hold <= 0."""
    pool = tmp_path / "pool.jsonl"
    rec = _station(pool, _strategy(tmp_path), median_hold_bars=hold)
    assert rec.status == "REFUSED" and "no measured holding period" in rec.reason
    assert count(pool) == 0


def test_a_known_id_set_is_read_instead_of_the_pool(tmp_path):
    pool = tmp_path / "pool.jsonl"
    s = _strategy(tmp_path)
    rec = _station(pool, s, registered_ids={f"{s.strategy_id}-NESTED"})
    assert rec.status == "REFUSED" and "already registered" in rec.reason
    assert count(pool) == 0


def test_a_misuse_that_escapes_the_envelope_is_recorded_with_its_type(tmp_path, monkeypatch):
    from adaptive_apex.research.hansen_spa import SPAMisuse

    def _boom(*a, **k):
        raise SPAMisuse("planted")
    monkeypatch.setattr(rw, "run_nested_test", _boom)
    rec = _station(tmp_path / "pool.jsonl", _strategy(tmp_path))
    assert rec.status == "REFUSED" and "SPAMisuse" in rec.reason


# ---- twins: the happy path is unchanged --------------------------------------

def test_the_happy_path_runs_one_trial_registered_and_resolved(tmp_path):
    pool = tmp_path / "pool.jsonl"
    rec = _station(pool, _strategy(tmp_path))
    assert rec.status == "RAN" and rec.w_cases_run == ("flat",)
    trials = read(pool)
    assert len(trials) == 1 and trials[0].is_resolved
    assert trials[0].trial_id == "N782-NESTED"


def test_the_record_is_json_and_gates_nothing(tmp_path):
    rec = _station(tmp_path / "pool.jsonl", _strategy(tmp_path)).as_record()
    json.dumps(rec)
    assert rec["status"] == "RAN" and rec["gates"] is False
    assert rec["w_cases_run"] == ["flat"] and rec["cost_basis"]
    assert set(rec["result"]) >= {"mean_return", "benchmark_mean",
                                  "spa_p_value", "spa_significant", "trial_id"}
    assert "weighted_returns" not in rec["result"], "a row carries no series"


# ---- the loop's seam ----------------------------------------------------------

@pytest.fixture
def lb(tmp_path, monkeypatch):
    import loop_background as mod
    pool = tmp_path / "trials" / "kc4_pool.jsonl"
    pool.parent.mkdir(parents=True)
    monkeypatch.setattr(mod, "POOL", pool)
    monkeypatch.setattr(mod, "log", lambda *a, **k: None)
    return mod


def _world(n=700, dev=500, seed=11):
    rng = random.Random(seed)
    p, series = 100.0, []
    for i in range(n):
        p *= math.exp(rng.gauss(0.0003, 0.012))
        series.append((f"2020-{i // 28 % 12 + 1:02d}-x{i:04d}", p))
    dev_dated = [(series[i][0], rng.gauss(0.0004, 0.01)) for i in range(1, dev)]
    pool = {"other": [rng.gauss(0.0, 0.01) for _ in dev_dated]}
    return series, dev_dated, pool, dev


def _seam(lb, strategy, **over):
    series, dev_dated, pool, dev = _world()
    kw = dict(dev_dated=dev_dated, series=series, dev_end_i=dev,
              inst_key="SPY", interval="1d", pool_rets=pool, median_hold=12.0,
              run_on="2026-11-30", cost=0.002, cost_basis="registry", pool_ids=set())
    kw.update(over)
    return lb._regime_weight_station(strategy, **kw)


def test_the_loop_has_the_seam_and_a_strategy_runs_it(lb, tmp_path):
    """PLANT: on bee20dfa the loop has no seam."""
    s = _strategy(tmp_path)
    ids = set()
    rec = _seam(lb, s, pool_ids=ids)
    assert rec["status"] in ("RAN", "REFUSED"), rec
    assert rec["gates"] is False
    if rec["status"] == "RAN":
        assert "N782-NESTED" in ids, "the loop's id set learns the trial"
        assert count(lb.POOL) == 1


def test_a_direct_judge_caller_writes_no_nested_trial(lb):
    """TWIN: nine gates and a re-judge script call the judge with no strategy."""
    rec = _seam(lb, None)
    assert rec["status"] == "NOT_CONSULTED" and rec["gates"] is False
    assert not lb.POOL.exists() or count(lb.POOL) == 0


def test_the_benchmark_is_buy_and_hold_on_the_development_dates_only(lb, tmp_path, monkeypatch):
    seen = {}

    def _spy(pool_path, **kw):
        seen.update(kw)
        return rw.StationRecord("REFUSED", "spy", (), (), kw["cost_basis"], None, {})
    monkeypatch.setattr(lb._rwt, "run_station", _spy)
    series, dev_dated, pool, dev = _world()
    _seam(lb, _strategy(tmp_path))
    bench = seen["benchmark_returns"]
    assert sorted(bench) == sorted(d for d, _ in dev_dated)
    ix = {d: i for i, (d, _) in enumerate(series)}
    for d, b in bench.items():
        i = ix[d]
        assert b == pytest.approx(math.log(series[i][1] / series[i - 1][1]))
    assert max(ix[d] for d in bench) < dev, "no held-out bar reaches the station"


def test_the_seam_never_raises(lb, tmp_path, monkeypatch):
    def _boom(*a, **k):
        raise RuntimeError("planted")
    monkeypatch.setattr(lb._rwt, "run_station", _boom)
    rec = _seam(lb, _strategy(tmp_path))
    assert rec["status"] == "RAISED" and "RuntimeError" in rec["reason"]


def test_the_judge_calls_the_seam_after_kc4_and_writes_the_row():
    import loop_background as mod
    src = inspect.getsource(mod.judge_survivor)
    kc4 = src.index("kc4 = rs.kc4_verdict(")
    seam = src.index("_regime_weight_station(")
    assert kc4 < seam
    assert '"regime_weight_station":' in src or "row[\"regime_weight_station\"]" in src


def test_the_cell_pipeline_hands_the_judge_its_strategy():
    import loop_background as mod
    src = inspect.getsource(mod.run_cell_pipeline)
    call = src[src.index("final, row = judge_survivor("):]
    call = call[:call.index("\n        # F10")]
    assert "station_strategy=strategy" in call


def test_a_nested_trial_is_not_counted_as_a_strategy_by_the_id_counter():
    """Added in the build (2026-12-02, A1). `main` numbers the next strategy by
    counting `S-BG-` pool ids that are not pilots. The loop no-op gate showed
    the wired station registering `S-BG-0001-NESTED`, which that rule would
    count as one more strategy. The counter's expression is evaluated here on
    a planted id set."""
    import ast
    import loop_background as mod
    src = inspect.getsource(mod.main)
    i = src.index("n_next = 1 + sum(")
    expr = src[i + len("n_next = "):src.index("\n\n", i)].strip()
    expr = "\n".join(l for l in expr.splitlines() if not l.strip().startswith("#"))
    ast.parse(expr, mode="eval")
    ids = {"S-BG-0001", "S-BG-0001-PILOT", "S-BG-0001-NESTED", "BG-S-BG-0001"}
    assert eval(expr, {}, {"pool_ids": ids}) == 2      # one strategy, next is 2


# ---- the footprint ------------------------------------------------------------

def test_q29_declares_the_key_the_loop_writes():
    """PLANT: Q29 read NOT_WIRED (key None)."""
    from adaptive_apex.health import station_footprint as SF
    s = SF.STATIONS["Q29.C1"]
    assert s.key == "regime_weight_station"
    src = (REPO / SF.LOOP_SOURCE).read_text(encoding="utf-8")
    import re
    assert re.search(s.marker, src)


@pytest.mark.parametrize("status,klass", [
    ("RAN", "RAN"), ("REFUSED", "DECLINED"), ("NOT_CONSULTED", "DECLINED"),
    ("RAISED", "ABSENT")])
def test_q29_classifies_each_status(status, klass):
    from adaptive_apex.health import station_footprint as SF
    s = SF.STATIONS["Q29.C1"]
    assert s.classify({"status": status, "reason": "x"})[0] == klass


def test_q29_names_a_ran_row_missing_its_checklist_fields():
    from adaptive_apex.health import station_footprint as SF
    s = SF.STATIONS["Q29.C1"]
    assert s.validate({"status": "RAN", "w_cases_run": [], "controls_used": [],
                       "cost_basis": ""})
    assert not s.validate({"status": "RAN", "w_cases_run": ["flat"],
                           "controls_used": ["buy-and-hold null"],
                           "cost_basis": "registry", "result": {"trial_id": "x"}})
