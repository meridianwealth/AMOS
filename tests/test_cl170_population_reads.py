"""CL-170 — a whole-population check reads the whole population.

Components 37, 38, 40 and 42 judged the FIRST 20,000 rows of the tester
telemetry, and Q50.G1 the first 20,000 receipts of the harness ledger; both
stores outgrew the cap (2026-10-09: 20,504 and 22,242). Each test plants a
defective row PAST the cap, where the old read could not see it, and a
healthy twin that differs only by that row being healthy.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.health.monitors import (GREEN, MonitorContext, build_registry,
                                           read_attestation, run_all)

CAP = 20_000
REG = build_registry()


def _ctx(root):
    return MonitorContext(run_on="2026-10-09", now=1.8e9, root=str(root),
                          health_root=str(root / "health"))


def _period(i, **over):
    r = {"shape": "period", "strategy_id": f"S{i % 7}", "stage": "T1",
         "period_end": "2026-10-01", "cusum_state": {"shortfall_vs_dial": 0},
         "dials_vs_f28": {"cost": 1}, "channels": ["shortfall_vs_dial"]}
    r.update(over)
    return r


def _telemetry(root, last):
    p = root / "data" / "tester" / "telemetry.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for i in range(CAP + 5):
            fh.write(json.dumps(_period(i)) + "\n")
        fh.write(json.dumps(last) + "\n")


@pytest.mark.parametrize("qid,field", [("Q37.G1", "cusum_state"),
                                       ("Q42.G1", "dials_vs_f28"),
                                       ("Q42.C1", "dials_vs_f28")])
def test_a_period_row_past_the_cap_is_graded(tmp_path, qid, field):
    _telemetry(tmp_path, _period(1))
    assert REG[qid](_ctx(tmp_path)).outcome == GREEN          # healthy twin
    bad = tmp_path / "bad"
    _telemetry(bad, {k: v for k, v in _period(1).items() if k != field})
    res = REG[qid](_ctx(bad))
    assert res.outcome != GREEN, (qid, res.detail)


def test_a_bare_receipt_past_the_cap_is_graded(tmp_path):
    def ledger(root, last):
        p = root / "health" / "harness_ledger.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            for _ in range(CAP + 5):
                fh.write(json.dumps({"run_on": "2026-10-01",
                                     "inputs_note": "x"}) + "\n")
            fh.write(json.dumps(last) + "\n")
    ledger(tmp_path, {"run_on": "2026-10-09", "inputs_note": "y"})
    assert REG["Q50.G1"](_ctx(tmp_path)).outcome == GREEN
    ledger(tmp_path / "b", {"run_on": "2026-10-09", "inputs_note": ""})
    res = REG["Q50.G1"](_ctx(tmp_path / "b"))
    assert res.outcome == "RED" and str(CAP + 6) in res.detail


def test_neither_store_is_read_head_capped_any_more(tmp_path):
    _telemetry(tmp_path, _period(1))
    ctx = _ctx(tmp_path)
    run_all(ctx)
    att = read_attestation(ctx)
    assert not [r for r, a in att.items()
                if a["truncated"] and a["mode"] == "head"], att
