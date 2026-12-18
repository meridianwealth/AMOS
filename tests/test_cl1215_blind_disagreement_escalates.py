"""F149 / CL-1215: FIX_DRILL step 16 at the close. A blind read that DISAGREES takes a second reader from another
perspective; two disagreements refer the row to the sitting, and the close's relay says so. A second read the cap
stops is recorded as owed, never silently dropped. A second read never enters the tally or the forward block (those
measure the qualified first-perspective task). Plants are RED on the code before this build; each has a GREEN twin."""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import agent_roles as AR          # noqa: E402
from adaptive_apex.governance import blind_close as BC          # noqa: E402
from adaptive_apex.governance import blind_read_runner as BR    # noqa: E402
from tests.test_cl619_close_blind_read import _close, _readable_entry   # noqa: E402

MODEL = "claude-opus-5-5"
RIGHT = "KLASS: K03\nLOCUS: adaptive_apex/governance/thing_runner.py\nGAP: no caller"
WRONG = "KLASS: K03\nLOCUS: adaptive_apex/governance/other.py\nGAP: x"


def _seq(*answers):
    calls = []

    def run(role, prompt, *, model, cwd):
        calls.append(prompt)
        return BR.RunResult(returncode=0, text=answers[min(len(calls) - 1, len(answers) - 1)], cost_usd=0.30,
                            model_ids=[model], session_id=f"s{len(calls)}")
    return run, calls


def test_plant_a_disagreement_takes_a_second_reader_from_another_perspective(tmp_path):
    run = _seq(WRONG, RIGHT)
    rec, rows, calls = _close(tmp_path, _readable_entry(), model=MODEL, runner=run)
    reads = [r for r in rows if r["event"] == "read"]
    assert len(calls) == 2 and len(reads) == 2, rows
    assert reads[1]["second"] is True and reads[1]["perspective"] == "store"
    assert "store" in calls[1].lower() and "consumer" in calls[0].lower()
    assert not [r for r in rows if r["event"] == "referred"]


def test_twin_an_agreeing_read_takes_no_second_reader(tmp_path):
    rec, rows, calls = _close(tmp_path, _readable_entry(), model=MODEL, runner=_seq(RIGHT))
    assert len(calls) == 1 and not [r for r in rows if r.get("second")]


def test_plant_two_disagreements_refer_the_row_to_the_sitting(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_seq(WRONG, WRONG))
    [ref] = [r for r in rows if r["event"] == "referred"]
    assert ref["to"] == "sitting" and ref["cl"] == "CL-900" and ref["advisory"] is True
    lines = BC.report_lines(BC.read_record(rec), "J1")
    assert any("TO THE SITTING" in ln for ln in lines), lines


def test_twin_a_second_reader_that_agrees_says_so_and_refers_nothing(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_seq(WRONG, RIGHT))
    lines = BC.report_lines(BC.read_record(rec), "J1")
    assert any("second reader (store) AGREES" in ln for ln in lines), lines
    assert not any("TO THE SITTING" in ln for ln in lines)


def test_plant_a_second_read_the_cap_stops_is_recorded_owed(tmp_path):
    rec, rows, calls = _close(tmp_path, _readable_entry(), model=MODEL, runner=_seq(WRONG), max_reads=1)
    assert len(calls) == 1
    [owed] = [r for r in rows if r["event"] == "not_run" and r.get("second")]
    assert "second reader owed" in owed["why"]
    assert any("second reader owed" in ln for ln in BC.report_lines(BC.read_record(rec), "J1"))


def test_plant_a_second_read_never_enters_the_tally_or_the_block(tmp_path):
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=_seq(WRONG, RIGHT))
    kept = BC.read_record(rec)
    assert BC.tally(kept) == {MODEL: (0, 1)}, "the first read decides the tally; the second never overwrites it"
    fb = AR.forward_block(kept, MODEL)
    assert fb["n"] == 1 and fb.get("k") is None


def test_twin_a_runner_failure_on_the_first_read_takes_no_second_reader(tmp_path):
    def run(role, prompt, *, model, cwd):
        return BR.RunResult(returncode=1, text="", cost_usd=0.0, model_ids=[], session_id="")
    rec, rows, _ = _close(tmp_path, _readable_entry(), model=MODEL, runner=(run, []))
    assert not [r for r in rows if r.get("second")] and not [r for r in rows if r["event"] == "referred"]
