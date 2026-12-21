"""F06 / CL-1469: the nested regime-weight trial carries F06's regime label.

CL-782 (2026-12-02) wired `regime_weight_test.run_station` into the creation
loop, two weeks after CL-738 had labelled every registration path that then
existed. Its `<sid>-NESTED` episode was registered with `regime_label` None,
and `scripts/mc_f06_trial_slots.py`'s E twin has read 46 of 48 since that day:
the two unlabelled rows were exactly the `S-BG-0001-NESTED` registrations (one
per drive mode), measured 2026-12-21 on seed 7.

Plants (RED on HEAD 26d5ab34): the label is the FILTERED composition of the
stream's own dates; a station call without labels refuses with a record and
registers nothing; a stream date with no label refuses the same way; the hub
hands its labels to the station. Twins (GREEN on HEAD): a direct
`run_nested_test` call without labels registers as it always did.
"""

from __future__ import annotations

import ast
import json
import random
from pathlib import Path

from adaptive_apex.research import regime_weight_test as rw
from adaptive_apex.research.regime_lag import measure_lag
from adaptive_apex.research.trial_registry import join_regime_label, parse_regime_label

REPO = Path(__file__).resolve().parents[1]

def _lag():
    truth = {f"t{i:03d}": ("A" if i < 10 else "B", "SMOOTHED") for i in range(20)}
    calls = {f"t{i:03d}": ("A" if i < 10 else "B", "FILTERED") for i in range(20)}
    return measure_lag(calls, truth)


def _returns(n=300, seed=4):
    rng = random.Random(seed)
    return {f"d{i:04d}": rng.gauss(0.0005, 0.01) for i in range(n)}


def _labels(dates):
    """Two states, so the composition is not trivially one state."""
    return {d: ("LOW_VOLATILITY_RANGE" if i % 3 else "VOLATILE_ADVANCE", "FILTERED")
            for i, d in enumerate(sorted(dates))}


def _kw(strategy, r, **over):
    kw = dict(strategy=strategy, dated_returns=r,
              benchmark_returns={d: 0.0003 for d in r}, lag=_lag(),
              median_hold_bars=10.0, pool_returns={"other": [0.0001] * len(r)},
              run_on="2026-08-28", seed=7, cost_basis="net of registry cost")
    kw.update(over)
    return kw


def _pool_rows(pool):
    if not pool.exists():
        return []
    return [json.loads(x) for x in pool.read_text(encoding="utf-8").splitlines() if x.strip()]


def _spawn_ok(tmp_path, sid):
    from tests.test_cl782_regime_station_wire import _strategy as s782
    return s782(tmp_path, sid=sid)


# ---- plants -----------------------------------------------------------------

def test_plant_the_nested_registration_carries_the_streams_composition(tmp_path):
    pool, r = tmp_path / "pool.jsonl", _returns()
    labels = _labels(r)
    rec = rw.run_station(pool, **_kw(_spawn_ok(tmp_path, "L1"), r, regime_labels=labels))
    assert rec.status == "RAN", rec.reason
    reg = [x for x in _pool_rows(pool) if x["event"] == "REGISTERED"]
    assert [x["trial_id"] for x in reg] == ["L1-NESTED"]
    assert reg[0]["regime_label"] == join_regime_label(labels, sorted(r))
    assert sum(parse_regime_label(reg[0]["regime_label"]).values()) == len(r)


def test_plant_a_station_without_labels_refuses_and_registers_nothing(tmp_path):
    pool, r = tmp_path / "pool.jsonl", _returns()
    rec = rw.run_station(pool, **_kw(_spawn_ok(tmp_path, "L2"), r))
    assert rec.status == "REFUSED"
    assert "regime labels" in rec.reason
    assert _pool_rows(pool) == []


def test_plant_a_stream_date_without_a_label_refuses_before_registering(tmp_path):
    pool, r = tmp_path / "pool.jsonl", _returns()
    labels = _labels(r)
    labels.pop(sorted(r)[150])
    rec = rw.run_station(pool, **_kw(_spawn_ok(tmp_path, "L3"), r, regime_labels=labels))
    assert rec.status == "REFUSED"
    assert "regime label" in rec.reason
    assert _pool_rows(pool) == []


def test_plant_a_hindsight_label_is_refused_not_registered(tmp_path):
    pool, r = tmp_path / "pool.jsonl", _returns()
    labels = {d: ("LOW_VOLATILITY_RANGE", "SMOOTHED") for d in r}
    rec = rw.run_station(pool, **_kw(_spawn_ok(tmp_path, "L4"), r, regime_labels=labels))
    assert rec.status == "REFUSED"
    assert _pool_rows(pool) == []


def _calls_with_keyword(tree, func_attr, keyword):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if name == func_attr:
                hits.append(any(k.arg == keyword for k in node.keywords))
    return hits


def test_plant_the_hub_hands_its_labels_to_the_station():
    """The loop's one station call, and the judge's one call of the seam, each
    pass the judge's own FILTERED labels."""
    tree = ast.parse((REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8"))
    assert _calls_with_keyword(tree, "run_station", "regime_labels") == [True]
    assert _calls_with_keyword(tree, "_regime_weight_station", "regime_labels") == [True]


# ---- twins ------------------------------------------------------------------

def test_twin_a_direct_nested_test_without_labels_registers_as_before(tmp_path):
    pool, r = tmp_path / "pool.jsonl", _returns()
    res = rw.run_nested_test(pool, **{k: v for k, v in _kw(_spawn_ok(tmp_path, "T1"), r).items()
                                      if k != "cost_basis"})
    reg = [x for x in _pool_rows(pool) if x["event"] == "REGISTERED"]
    assert res.trial_id == "T1-NESTED" and len(reg) == 1
    assert reg[0]["regime_label"] is None


def test_twin_the_envelope_refusals_still_come_first(tmp_path):
    """A refusal the envelope already made (an empty pool) is reported as
    itself, not as the missing labels."""
    pool, r = tmp_path / "pool.jsonl", _returns()
    rec = rw.run_station(pool, **_kw(_spawn_ok(tmp_path, "T2"), r, pool_returns={}))
    assert rec.status == "REFUSED"
    assert "regime labels" not in rec.reason
    assert _pool_rows(pool) == []
