"""F72 / CL-798: E2-4 reads the execution record, so a measured fill moves it.

The RED plant: three probe executions on record, each worse than quoted, must
reach E2-4's run record and its oracle. On the code before CL-798 the builder
read a literal and the planted record could not move it.
The GREEN twin: with no record, E2-4 reads exactly §32's two legs and fails
exactly as before ("divergence too small"), so nothing the gate scores today
moves.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from adaptive_apex.runtime import execution_record as er
from adaptive_apex.runtime.execution_quality import Execution, Quote
from adaptive_apex.scenarios import apex_harness, family_e

REPO = Path(__file__).resolve().parents[1]


def _worse(i: int) -> Execution:
    # quoted 10bp (bid 999.5 / ask 1000.5, mid 1000); a buy at 1001.5 pays
    # effective 30bp: +20bp worse than quoted.
    q = Quote(bid=999.5, ask=1000.5, ts=f"2026-11-20T10:0{i}:00Z")
    return Execution(order_id=f"P-{i}", symbol="ISUS", venue="ibkr",
                     side="BUY", price=1001.5, quantity=1.0,
                     ts=f"2026-11-20T10:0{i}:00Z", quote=q,
                     contemporaneous=True)


def _point(monkeypatch, path):
    monkeypatch.setattr(er, "default_path", lambda root=None: Path(path))


def test_red_plant_a_recorded_probe_moves_e2_4(tmp_path, monkeypatch):
    store = tmp_path / "execution_quotes.jsonl"
    assert er.append_executions(store, [_worse(i) for i in range(3)],
                                source="probe", recorded_on="2026-11-20") == 3
    _point(monkeypatch, store)
    r = apex_harness.e2_4()
    measured = [e for e in r.evaluations if e.effective_spread_bps is not None]
    assert len(measured) == 5, "the three recorded probe fills never reached E2-4"
    assert r.events_of("EFFECTIVE_SPREAD_DIVERGENCE")
    assert family_e.e2_4_oracle(r).passed


def test_green_twin_no_record_reads_section_32_exactly(tmp_path, monkeypatch):
    _point(monkeypatch, tmp_path / "absent.jsonl")
    r = apex_harness.e2_4()
    measured = [e for e in r.evaluations if e.effective_spread_bps is not None]
    assert [round(e.effective_spread_bps - e.quoted_spread_bps, 2)
            for e in measured] == [-13.02, 15.62]
    res = family_e.e2_4_oracle(r)
    assert not res.passed and "divergence too small" in res.detail
    assert r.stressor_params["per_leg_divergence_bps"] == [-13.02, 15.62]
    assert r.stressor_params["mean_divergence_bps"] == 1.3


def test_history_equals_the_literal_e2_4_carried():
    got = [(e.side, e.price, e.contemporaneous, e.quote.bid, e.quote.ask)
           for e in er.HISTORICAL]
    assert got == [("BUY", 7681.0, True, 7674.0, 7686.0),
                   ("SELL", 7668.0, False, 7674.0, 7686.0)]


def test_round_trip_and_duplicates_are_held_once(tmp_path):
    store = tmp_path / "s.jsonl"
    assert er.append_executions(store, [_worse(0)], source="probe",
                                recorded_on="2026-11-20") == 1
    assert er.append_executions(store, [_worse(0)], source="probe",
                                recorded_on="2026-11-21") == 0
    # a historical execution is never written again
    assert er.append_executions(store, er.HISTORICAL, source="probe",
                                recorded_on="2026-11-21") == 0
    pairs = er.read_executions(store)
    assert [p[0] for p in pairs[2:]] == [_worse(0)]
    assert len(pairs) == 3


def test_as_of_replays_the_record_as_it_stood(tmp_path):
    store = tmp_path / "s.jsonl"
    er.append_executions(store, [_worse(0)], source="probe",
                         recorded_on="2026-11-20")
    er.append_executions(store, [_worse(1)], source="probe",
                         recorded_on="2026-11-25")
    assert len(er.read_executions(store, as_of="2026-11-21")) == 3
    assert len(er.read_executions(store)) == 4


def test_a_row_without_a_source_is_refused_and_writes_nothing(tmp_path):
    store = tmp_path / "s.jsonl"
    with pytest.raises(er.ExecutionRecordInvalid):
        er.append_executions(store, [_worse(0)], source="guess",
                             recorded_on="2026-11-20")
    assert not store.exists()


def test_an_unreadable_line_raises_never_skips(tmp_path):
    store = tmp_path / "s.jsonl"
    store.write_text('{"venue": "ibkr"\n', encoding="utf-8")
    with pytest.raises(er.ExecutionRecordInvalid):
        er.read_executions(store)


def test_an_unquoted_execution_is_held_and_read_as_unmeasurable(tmp_path):
    store = tmp_path / "s.jsonl"
    bare = Execution(order_id="K-1", symbol="BTC-USD", venue="kraken",
                     side="SELL", price=63000.0, quantity=0.001)
    er.append_executions(store, [bare], source="probe",
                         recorded_on="2026-11-20")
    row = json.loads(store.read_text(encoding="utf-8").splitlines()[0])
    assert row["quote"] is None
    ex, _ = er.read_executions(store)[-1]
    assert not ex.measurable


def _probe_script():
    spec = importlib.util.spec_from_file_location(
        "run_execution_probe_cl798", REPO / "scripts" / "run_execution_probe.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_probe_runner_records_every_execution_it_measured(tmp_path):
    from adaptive_apex.runtime.execution_probe import (
        PROBE_STRANDED, ProbePreflight, ProbeResult)
    mod = _probe_script()
    pre = ProbePreflight(symbol="ISUS", session_live=True, venue_open=True)
    # a STRANDED probe still filled its buy: that execution is recorded too
    result = ProbeResult(symbol="ISUS", status=PROBE_STRANDED, preflight=pre,
                         executions=[_worse(0)])
    store = tmp_path / "s.jsonl"
    assert mod.record_executions(result, recorded_on="2026-11-20",
                                 path=store) == 1
    row = json.loads(store.read_text(encoding="utf-8").splitlines()[0])
    assert row["source"] == "probe" and row["recorded_on"] == "2026-11-20"
