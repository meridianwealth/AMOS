"""F230 / CL-880: H45's live half reads a door's forward SEPARATION, never a per-cell false-negative rate.

Plant first (research/R-CL880-rejected-cell-outcomes.md, gate scripts/mc_cl880_forward_label.py):
  * plant  `test_plant_a_door_that_refuses_the_better_cells_reads_better_forward`: a planted forward record
    in which the refused cells earn more after their verdicts; the live reading must say so;
  * twin   `test_twin_a_null_record_reads_no_separation`: the same path with no difference between sides.
On HEAD before this build the module does not exist, so both fail there by construction; the plant is
the gap (no live reading of any door), the twin is the honest null.
"""
from __future__ import annotations

import json
import math
import random

import pytest

from adaptive_apex.health import forward_separation as FS  # noqa: E402  (a plain import: RED on HEAD)


def _cells(seed, *, n_ref=200, n_pass=40, dates=60, edge_ref=0.0, edge_pass=0.0, common=True):
    rng = random.Random(seed)
    ds = [f"2026-09-{1 + d // 2:02d}T{d % 2}" for d in range(dates)]
    m = {d: rng.gauss(0, 0.01) if common else 0.0 for d in ds}
    out = []
    for i in range(n_ref + n_pass):
        refused = i < n_ref
        mu = edge_ref if refused else edge_pass
        out.append({"passed": {"final": not refused},
                    "forward": [[d, m[d] + mu + rng.gauss(0, 0.015)] for d in ds]})
    return out


def test_plant_a_door_that_refuses_the_better_cells_reads_better_forward():
    sep = FS.separation(_cells(7, edge_ref=0.004), "final")
    assert sep["state"] == "MEASURED"
    assert sep["t"] > FS.Z_95 and "BETTER" in sep["reading"]


def test_twin_a_null_record_reads_no_separation():
    sep = FS.separation(_cells(7), "final")
    assert sep["state"] == "MEASURED"
    assert abs(sep["t"]) <= FS.Z_95 and sep["reading"] == "no separation at the 95% level"


def test_a_thin_side_is_unmeasured_not_a_figure():
    sep = FS.separation(_cells(11, n_pass=5), "final")
    assert sep["state"] == "UNMEASURED" and "below the floor" in sep["reason"]


def test_too_few_dates_is_unmeasured():
    sep = FS.separation(_cells(11, dates=10), "final")
    assert sep["state"] == "UNMEASURED"


def test_a_row_that_does_not_say_is_left_out_not_counted_as_refused():
    cells = _cells(3) + [{"passed": {"final": None}, "forward": [["2026-09-01T0", 9.0]]}]
    assert FS.separation(cells, "final")["refused_cells"] == 200


def test_receipts_never_claim_a_false_negative_rate(tmp_path):
    d = tmp_path / FS.RECORD_DIR
    d.mkdir(parents=True)
    rec = {"cells": _cells(5, edge_ref=0.004), "depth": {"median": 60, "max": 60}}
    (d / "run_2026-11-20.json").write_text(json.dumps(rec), encoding="utf-8")
    rs = FS.live_receipts("2026-11-20", str(tmp_path))
    assert [r.question_id for r in rs] == [f"H45.live.{g}" for g in FS.LIVE_GATES]
    fin = [r for r in rs if r.question_id == "H45.live.final"][0]
    assert fin.outcome == "GREEN" and "BETTER" in fin.detail
    for r in rs:
        assert "FN=" not in r.detail and "not a false-negative rate" in r.inputs_note
    # a gate the planted cells do not carry is UNMEASURED, never a figure
    assert all(r.outcome == "SKIPPED" for r in rs if r.question_id != "H45.live.final")


def test_no_record_is_one_skipped_receipt(tmp_path):
    rs = FS.live_receipts("2026-11-20", str(tmp_path))
    assert len(rs) == 1 and rs[0].outcome == "SKIPPED" and "UNMEASURED" in rs[0].detail


def test_gate_passed_reads_the_row_as_the_judge_wrote_it():
    row = {"g1_state": "FAILED", "final_pass": False,
           "g1_doors": {"sample_sufficiency": "CANNOT_EVALUATE", "regime_lag": "PASSED"}}
    assert FS.gate_passed(row, "G1") is False
    assert FS.gate_passed(row, "final") is False
    assert FS.gate_passed(row, "sample_sufficiency") is False
    assert FS.gate_passed(row, "regime_lag") is True
    assert FS.gate_passed(row, "kc1_risk_gate") is None


def test_verdict_of_record_is_the_first_daily_row():
    rows = [{"family": "f", "instrument": "X", "run_on": "2026-10-02", "interval": "1d", "k": 2},
            {"family": "f", "instrument": "X", "run_on": "2026-09-01", "interval": "1d", "k": 1},
            {"family": "f", "instrument": "X", "run_on": "2026-08-01", "interval": "4h", "k": 0}]
    (only,) = FS.verdicts_of_record(rows)
    assert only["k"] == 1


def test_follow_earns_only_after_the_last_consumed_bar_through_the_shipped_engine():
    import scripts.run_specifications as rs
    rng = random.Random(1)
    px, series = 100.0, []
    for i in range(rs.WARMUP + 400):
        px *= math.exp(rng.gauss(0.0003, 0.01))
        series.append((f"D{i:05d}", px))
    last = series[rs.WARMUP + 300][0]
    row = {"strategy_id": "S-PLANT", "family": "buy_and_hold", "instrument": "X.US",
           "run_on": "2026-11-01", "data": {"consumed": {"last": last}},
           "g1_state": "FAILED", "final_pass": False, "cost": {"round_trip_bps": 14.0}}
    c = FS.follow(row, series)
    assert c["decides"] is False and c["passed"]["final"] is False
    assert c["forward"], c.get("reason")
    assert all(d > last for d, _ in c["forward"])
    # the shipped engine decides at a close and fills at the NEXT bar's close, so the first forward
    # return is the second bar after the last consumed one: one bar fewer than the bars after it
    assert len(c["forward"]) == len(series) - (rs.WARMUP + 300) - 2
