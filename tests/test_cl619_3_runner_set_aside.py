"""R-CL619-3 (F149 / CL-616), RULED by Hussain 2026-12-21, addendum 1809: the runner failures inside RP-BLIND-3's
forward block are SET ASIDE by the run-record criterion (non-zero return code, no model id, USD 0.00), and the
block fills to FORWARD_BLOCK_N completed reads; n and the bar are unchanged.

Plants (RED on a3675087, where a run that never reached a model was a failed member) and twins (a run that
reached a model stays a member, graded as recorded). Research: research/R-CL619-3-runner-failures-in-block-four-steps.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance import agent_roles as AR  # noqa: E402

MODEL = "claude-opus-5-5"


def _read(i, ok=True, **kw):
    r = {"event": "read", "cl": f"CL-{i}", "model": MODEL, "pass": ok, "returncode": 0, "cost_usd": 0.5,
         "model_ids": [MODEL]}
    r.update(kw)
    return r


def _never_ran(i):
    return {"event": "read", "cl": f"CL-{i}", "model": MODEL, "pass": False, "returncode": 1, "cost_usd": 0.0,
            "model_ids": []}


def test_plant_a_run_that_never_reached_a_model_is_not_a_block_member():
    rows = [_read(i) for i in range(5)] + [_never_ran(90), _never_ran(91)] + [_read(i) for i in range(5, 8)]
    fb = AR.forward_block(rows, MODEL)
    assert fb["n"] == 8, "the two never-ran rows are set aside, not members"
    assert fb["runner_failures"]["n"] == 2 and fb["runner_failures"]["rows"] == ["CL-90", "CL-91"]
    assert fb["runner_failures"]["set_aside"] is True


def test_plant_the_block_fills_to_n_completed_reads_past_the_set_aside():
    rows = [_never_ran(900 + j) for j in range(10)] + [_read(i, ok=(i % 4 != 0)) for i in range(AR.FORWARD_BLOCK_N)]
    fb = AR.forward_block(rows, MODEL)
    assert fb["status"] == "COMPLETE" and fb["n"] == AR.FORWARD_BLOCK_N
    assert fb["runner_failures"]["n"] == 10 and fb["runner_failures"]["set_aside"] is True
    # the 100 members are the completed reads only: 3 in 4 pass (i % 4 != 0), none of the never-ran rows
    assert fb["k"] == 75


def test_plant_a_full_block_with_set_asides_is_still_filling_until_n_completed():
    rows = [_read(i) for i in range(AR.FORWARD_BLOCK_N - 10)] + [_never_ran(900 + j) for j in range(10)]
    fb = AR.forward_block(rows, MODEL)
    assert fb["status"] == "FILLING" and fb["n"] == AR.FORWARD_BLOCK_N - 10


def test_twin_a_failed_run_that_reached_a_model_stays_a_member_graded_as_recorded():
    rows = [_read(i) for i in range(4)] + [_read(50, ok=False, returncode=1, cost_usd=0.3, model_ids=[MODEL])]
    fb = AR.forward_block(rows, MODEL)
    assert fb["n"] == 5


def test_plant_a_run_that_reached_a_model_is_not_named_a_runner_failure():
    rows = [_read(i) for i in range(4)] + [_read(50, ok=False, returncode=1, cost_usd=0.3, model_ids=[MODEL])]
    assert AR.forward_block(rows, MODEL)["runner_failures"]["n"] == 0


def test_twin_a_zero_cost_row_with_return_code_zero_stays_a_member():
    rows = [_read(i) for i in range(3)] + [_read(60, ok=False, cost_usd=0.0, model_ids=[])]
    fb = AR.forward_block(rows, MODEL)
    assert fb["n"] == 4 and fb["runner_failures"]["n"] == 0


def test_twin_no_runner_failures_reads_as_before():
    rows = [_read(i) for i in range(6)]
    fb = AR.forward_block(rows, MODEL)
    assert fb["n"] == 6 and fb["status"] == "FILLING" and fb["runner_failures"]["n"] == 0
