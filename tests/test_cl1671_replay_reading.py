"""F01 / CL-1671 (session A12, 2026-12-24): HC.replay.judged_rows, the health
checker's reader of the nightly replay record (`replay_record`, CL-1294 build 2).

The RED plant: a replay whose every input was recorded (post-CL-1269) and whose
recorded code does not reproduce the row reads AMBER. Its GREEN twin, the same
path: replays of manifests written before CL-1269 (no reservation recorded), which
the ladder can only call UNATTRIBUTABLE on 'reservation', stay quiet and are
counted apart. research/R-CL1671-replay-reading.md.
"""
import json
import pathlib

import pytest

from adaptive_apex.health import replay_reading as RD
from adaptive_apex.research import replay_record as RR

REL = pathlib.Path("data") / "loop_state" / RR.BASENAME
MEASURED = pathlib.Path(__file__).resolve().parents[1] / "research" / "cl1294" / "replay"


def _row(sid, cause, *, rel="r-new", on="2026-12-25", unrecorded=None, errors=None,
         agrees=True, reason=None, field=True):
    r = {"on": on, "strategy_id": sid, "today_release": rel, "cause": cause,
         "reason": reason or f"planted {cause}", "verdict_agrees": agrees,
         "reproduces_values": cause in ("REPRODUCES", "CODE", "INPUT"),
         "replayed": cause != "UNREPLAYABLE", "errors": errors or {},
         "gates": False}
    if field:
        r["unrecorded_inputs"] = list(unrecorded or [])
    return r


def _write(root, rows):
    p = pathlib.Path(root) / REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _receipt(root, shadow=False):
    return RD.replay_reading_receipt("2026-12-25", str(root), shadow=shadow)


# ---- the plant and its twin --------------------------------------------------

def test_red_plant_post_cl1269_non_reproduction_reads_amber(tmp_path):
    _write(tmp_path, [_row("S-1", "REPRODUCES"),
                      _row("S-2", "NONDETERMINISTIC", unrecorded=[])])
    r = _receipt(tmp_path)
    assert r.outcome == "AMBER", r.detail
    assert "S-2" in r.detail and "NONDETERMINISTIC" in r.detail
    assert r.question_id == RD.QUESTION


def test_green_twin_pre_cl1269_unattributable_rows_stay_quiet_and_counted_apart(tmp_path):
    rows = [_row(f"S-{i}", "UNATTRIBUTABLE", unrecorded=["reservation"],
                 reason="recorded code on recorded inputs does not reproduce the row; "
                        "inputs were RECONSTRUCTED, not read: reservation")
            for i in range(3)]
    _write(tmp_path, rows)
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "3 written before CL-1269" in r.detail
    # 0 of 3 reproduced values must never read as a judge fault
    assert "not a judge fault" in r.detail


# ---- what the mechanism does beyond the plant --------------------------------

def test_code_flip_on_recorded_inputs_reads_amber(tmp_path):
    _write(tmp_path, [_row("S-9", "CODE", agrees=False)])
    r = _receipt(tmp_path)
    assert r.outcome == "AMBER" and "S-9" in r.detail and "CODE" in r.detail


def test_today_arm_errors_read_amber_the_replay_itself_broken(tmp_path):
    # the d7cd61107 shape: every arm of today's code raised
    _write(tmp_path, [_row("S-5", "UNREPLAYABLE", agrees=None,
                           errors={"N": "AttributeError: spawn_candidate",
                                   "F": "AttributeError: spawn_candidate"})])
    r = _receipt(tmp_path)
    assert r.outcome == "AMBER" and "today's code" in r.detail


def test_recorded_code_absent_is_counted_not_raised(tmp_path):
    _write(tmp_path, [_row("S-6", "UNREPLAYABLE", agrees=True,
                           errors={"R": "the recorded code is not on disk"})])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "recorded code could not be run 1" in r.detail


def test_data_and_input_moves_are_named_not_raised(tmp_path):
    _write(tmp_path, [_row("S-7", "DATA", unrecorded=["reservation"]),
                      _row("S-8", "INPUT", agrees=False)])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "DATA 1" in r.detail and "INPUT 1" in r.detail


def test_other_unrecorded_input_is_named_apart_from_pre_cl1269(tmp_path):
    _write(tmp_path, [_row("S-3", "UNATTRIBUTABLE", unrecorded=["fill_plan"])])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN"
    assert "fill_plan" in r.detail and "0 written before CL-1269" in r.detail


def test_only_the_newest_release_is_graded(tmp_path):
    _write(tmp_path, [_row("S-1", "CODE", rel="r-old", on="2026-12-20", agrees=False),
                      _row("S-1", "REPRODUCES", rel="r-new", on="2026-12-25")])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "r-new" in r.detail and "r-old" in r.detail     # history named, not graded


def test_row_without_the_field_reads_unrecorded_from_the_ladder_reason(tmp_path):
    _write(tmp_path, [_row("S-4", "UNATTRIBUTABLE", field=False,
                           reason="recorded code on recorded inputs does not reproduce the row; "
                                  "inputs were RECONSTRUCTED, not read: reservation")])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN" and "1 written before CL-1269" in r.detail


def test_shadow_caps_amber_and_says_what_it_would_read(tmp_path):
    _write(tmp_path, [_row("S-2", "NONDETERMINISTIC", unrecorded=[])])
    r = _receipt(tmp_path, shadow=True)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail


def test_absent_record_is_unmeasured_with_its_input_named(tmp_path):
    r = _receipt(tmp_path)
    assert r.outcome == "SKIPPED"
    assert "UNMEASURED" in r.detail and "waiting on" in r.detail
    assert "replay_nightly.jsonl" in r.detail


def test_record_with_only_job_rows_is_unmeasured(tmp_path):
    _write(tmp_path, [{"on": "2026-12-25", "job": "cycle", "replayed": 0}])
    assert _receipt(tmp_path).outcome == "SKIPPED"


# ---- the shipped path: real replays through the writer, then the reader --------

def test_row_for_carries_the_ladders_unrecorded_inputs():
    f = MEASURED / "S-BG-35313.json"
    if not f.is_file():
        pytest.skip("measured replay not in this tree")
    row = RR.row_for(json.loads(f.read_text(encoding="utf-8")), on="2026-12-24",
                     today_release="r")
    assert row["unrecorded_inputs"] == ["reservation"]


def test_measured_replays_of_2026_12_24_read_green_on_the_shipped_path(tmp_path):
    files = sorted(MEASURED.glob("S-BG-*.json"))
    if len(files) != 3:
        pytest.skip("measured replays not in this tree")
    _write(tmp_path, [RR.row_for(json.loads(f.read_text(encoding="utf-8")),
                                 on="2026-12-24", today_release="r")
                      for f in files])
    r = _receipt(tmp_path)
    assert r.outcome == "GREEN", r.detail
    assert "2 written before CL-1269" in r.detail and "DATA 1" in r.detail


def test_the_nightly_asks_it_and_it_is_registered_in_shadow():
    root = pathlib.Path(__file__).resolve().parents[1]
    src = (root / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "replay_reading_receipt" in src and RD.QUESTION in src
    from adaptive_apex.health import detector_changes as DC, shadow_exit as SE
    assert any(RD.QUESTION in c.questions for c in DC.CHANGES)
    assert RD.QUESTION in SE.REGISTERED_ON
    assert RD.GATES is False
