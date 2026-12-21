"""F149 / CL-1212: a blind read whose run did not complete (non-zero return code, no output, or an exception) is
recorded as NOT RUN with its reason and cost, never graded as a read the reader failed. The forward block and the
tally count only completed reads, the case is retried at a later close, and the block reports how many of its
EXISTING members are runner failures without moving them (their set-aside is Hussain's, R-CL619-2). Plants are RED
on the code before this build; each has a GREEN twin on the same path."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import agent_roles as AR          # noqa: E402
from adaptive_apex.governance import blind_close as BC          # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR    # noqa: E402
from tests.test_cl619_close_blind_read import _close, _readable_entry, _runner   # noqa: E402

MODEL = "claude-opus-5-5"


def _dead(rc=1, text="", cost=0.0):
    def run(role, prompt, *, model, cwd):
        return BR.RunResult(returncode=rc, text=text, cost_usd=cost, model_ids=[], session_id="")
    return run, []


def test_plant_a_run_that_exits_1_with_no_output_is_not_run_never_a_failed_read(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_dead())
    assert not [r for r in rows if r["event"] == "read"], rows
    [nr] = [r for r in rows if r["event"] == "not_run"]
    assert "did not complete" in nr["why"] and nr["returncode"] == 1


def test_twin_a_completed_run_is_still_graded_as_a_read(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_runner())
    [rd] = [r for r in rows if r["event"] == "read"]
    assert rd["pass"] is True and not [r for r in rows if r["event"] == "not_run"]


def test_plant_a_run_that_exits_0_with_no_text_is_not_run(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_dead(rc=0, text="  \n"))
    assert [r["event"] for r in rows if r["event"] in ("read", "not_run")] == ["not_run"]


def test_twin_a_completed_run_that_names_the_wrong_file_is_still_a_failed_read(tmp_path):
    run = _runner("KLASS: K03\nLOCUS: adaptive_apex/governance/other.py\nGAP: x")
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=run)
    [rd] = [r for r in rows if r["event"] == "read" and not r.get("second")]
    assert rd["pass"] is False


def test_plant_an_exception_is_not_run_with_its_error(tmp_path):
    def run(role, prompt, *, model, cwd):
        raise RuntimeError("the model process died")
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=(run, []))
    [nr] = [r for r in rows if r["event"] == "not_run"]
    assert "died" in nr["error"] and not [r for r in rows if r["event"] == "read"]
    assert not BC.died(BC.read_record(rec)), "the intent is ended by its not_run, never reported DIED"


def test_plant_the_case_is_retried_at_a_later_close(tmp_path):
    rec, _, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_dead())
    e = _readable_entry()[0]
    assert not BC.already_read(BC.read_record(rec), e["cl"], e["fix_commit"], MODEL)
    assert BC.forward_read_cls(BC.read_record(rec)) == set()


def test_plant_a_failed_run_s_spend_still_counts_toward_the_day_cap(tmp_path):
    rec, _, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_dead(cost=0.40))
    assert abs(BC.spent_on(BC.read_record(rec), "2026-11-11") - 0.40) < 1e-9


def test_plant_the_block_names_its_existing_runner_failures_and_keeps_them():
    rows = [{"event": "read", "cl": f"CL-{i}", "model": MODEL, "pass": i % 2 == 0, "returncode": 0}
            for i in range(28)]
    rows += [{"event": "read", "cl": "CL-90", "model": MODEL, "pass": False, "returncode": 1, "cost_usd": 0.0,
              "model_ids": []},
             {"event": "read", "cl": "CL-91", "model": MODEL, "pass": False, "returncode": 1, "cost_usd": 0.0,
              "model_ids": []}]
    fb = AR.forward_block(rows, MODEL)
    # R-CL619-3, RULED 2026-12-21 (addendum 1809): set aside by the run record, still NAMED; this assertion read
    # n == 30 ("membership is unchanged") until the ruling, and is changed by function identity
    assert fb["n"] == 28, "a run that never reached a model is set aside (R-CL619-3), not a member"
    assert fb["runner_failures"]["n"] == 2 and fb["runner_failures"]["rows"] == ["CL-90", "CL-91"]
    assert fb["runner_failures"]["set_aside"] is True


def test_twin_a_block_with_no_runner_failure_says_zero():
    rows = [{"event": "read", "cl": f"CL-{i}", "model": MODEL, "pass": True, "returncode": 0} for i in range(5)]
    assert AR.forward_block(rows, MODEL)["runner_failures"]["n"] == 0


def test_the_report_says_not_run_and_why(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_dead())
    lines = BC.report_lines(BC.read_record(rec), "J1")
    assert any("NOT RUN" in ln and "did not complete" in ln for ln in lines), lines
