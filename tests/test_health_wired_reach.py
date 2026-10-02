"""I12 HC-WIRED-REACH — WIRED means reached by something that runs; pinned by
a test and reached by nothing is TESTED, a grade of its own.
"""

from __future__ import annotations

from pathlib import Path

from adaptive_apex.health import spec_requirements as sr

REPO = Path(__file__).resolve().parents[1]


def _req(rid="creation.station.x"):
    return sr.Requirement(req_id=rid, kind="station", loop="creation", label="x",
                          spec_file="s.yaml", spec_line=1, spec_anchor="x",
                          status="IN_FORCE")


def _grade(code, tests, closure=("adaptive_apex.live",), files=("scripts/loop.py",),
           rows=5):
    out = sr.grade_all(
        [_req()], code_hits={"creation.station.x": code},
        test_hits={"creation.station.x": tests}, closure=set(closure),
        ledger_rows={"creation": rows}, closure_files=set(files))
    return out[0]["grade"]


def test_cited_only_where_nothing_running_reaches_and_pinned_is_tested_not_wired():
    assert _grade(["adaptive_apex/shelf.py:10"], ["tests/test_shelf.py:3"]) == "TESTED"
    assert _grade(["adaptive_apex/shelf.py:10"], []) == "PRESENT"


def test_cited_in_a_reached_module_is_wired_and_measured_once_the_ledger_has_rows():
    assert _grade(["adaptive_apex/live.py:10"], [], rows=0) == "WIRED"
    assert _grade(["adaptive_apex/live.py:10"], []) == "MEASURED"


def test_a_script_counts_only_when_a_standing_loop_reaches_it():
    assert _grade(["scripts/loop.py:5"], []) == "MEASURED"
    assert _grade(["scripts/mc_one_off_study.py:5"], ["tests/t.py:1"]) == "TESTED"
    assert _grade(["scripts/mc_one_off_study.py:5"], []) == "PRESENT"


def test_a_caller_with_no_file_set_keeps_the_old_script_rule():
    out = sr.grade_all(
        [_req()], code_hits={"creation.station.x": ["scripts/any.py:1"]},
        test_hits={}, closure=set(), ledger_rows={"creation": 5})
    assert out[0]["grade"] == "MEASURED"


def test_the_two_stations_nothing_calls_no_longer_grade_wired(tmp_path):
    """The estate-level pin. Before this build the nested regime test and the
    ensemble station graded WIRED on a test's word (fault log CL-51, CL-52)."""
    _rs, _fs, meta = sr.requirements_report("2026-10-02", REPO,
                                            out_path=tmp_path / "sr.json")
    import json
    grades = {r["req_id"]: r["grade"] for r in json.loads(
        (tmp_path / "sr.json").read_text(encoding="utf-8"))["requirements"]}
    assert grades["creation.station.regime_weight_test"] == "TESTED"
    assert grades["creation.station.spec_ensemble"] == "TESTED"
    assert "TESTED" in meta["grade_basis"]
    assert "creation.station.spec_ensemble" in meta["unreached"]
