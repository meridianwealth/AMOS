"""F120 / CL-1476: a run-room command's duration is read against its own limit (R-CL1476-1, PROVISIONAL).

Plants and twins pre-registered in research/R-CL1476-command-headroom.md section 4 (commit 10198ac0). Each plant is
RED on the commit before the build (the module did not exist); each twin is the same path, healthy.
"""
import json
import os
import time

import pytest

from adaptive_apex.health import command_headroom as CH

LIMITS = {"CMD-006": 120, "CMD-007": 300}
CUR, OLD = "r20261207-0ba5bb7", "r20261205-667fad2"


def _s(wall, rel=CUR, seq=1):
    return {"seq": seq, "wall_s": wall, "release_id": rel}


def test_p1_plant_one_emit_past_a_third_of_the_limit_reads_amber_naming_it():
    o, line, _ = CH.grade([_s(61.3)], [], LIMITS, CUR)
    assert o == "AMBER"
    assert "CMD-006" in line and "61.3" in line and "N=1" in line and "120" in line


def test_p1_twin_a_fast_emit_reads_green():
    assert CH.grade([_s(3.2)], [], LIMITS, CUR)[0] == "GREEN"


def test_p2_plant_an_emit_past_the_limit_reads_red():
    assert CH.grade([_s(141.0)], [], LIMITS, CUR)[0] == "RED"


def test_p2_twin_an_emit_under_the_line_reads_green():
    assert CH.grade([_s(39.0)], [], LIMITS, CUR)[0] == "GREEN"


def test_p3_plant_a_timed_out_run_reads_red_naming_the_runner():
    runs = [{"cmd": "CMD-007", "state": "failed", "dur_s": 300.2,
             "detail": "timed out after 300s — killed; receipt filed on the chain"}]
    o, line, _ = CH.grade([], runs, LIMITS, CUR)
    assert o == "RED" and "CMD-007" in line


def test_p3_twin_a_quick_verified_run_reads_green():
    runs = [{"cmd": "CMD-007", "state": "verified", "dur_s": 2.587, "detail": "artefact witnessed"}]
    assert CH.grade([], runs, LIMITS, CUR)[0] == "GREEN"


def test_p4_plant_a_slow_emit_under_an_old_release_is_listed_and_not_graded():
    o, line, rows = CH.grade([_s(200.0, OLD, 1), _s(10.0, CUR, 2)], [], LIMITS, CUR)
    assert o == "GREEN"
    assert any(r.get("release_id") == OLD and not r.get("graded") for r in rows)


def test_p4_twin_both_under_the_current_release_reads_red():
    assert CH.grade([_s(200.0, CUR, 1), _s(10.0, CUR, 2)], [], LIMITS, CUR)[0] == "RED"


def _charter(tmp_path, seq):
    st = tmp_path / "charter" / "state"
    st.mkdir(parents=True, exist_ok=True)
    at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 30))
    (st / "L.json").write_text(json.dumps({"meta": {"seq": seq, "emitted_at": at}}), encoding="utf-8")
    return str(tmp_path / "charter")


def _rows(tmp_path):
    p = tmp_path / CH.STORE_REL
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


REL = {"release_id": CUR, "commit": "0ba5bb7ee0424febd18a0257772587d1b4f7e0bc"}


def test_p5_plant_one_seq_polled_twice_appends_one_row(tmp_path):
    ch = _charter(tmp_path, 7)
    assert CH.sample_emit(str(tmp_path), ch, "2026-12-21T21:00:00", release=REL) is True
    assert CH.sample_emit(str(tmp_path), ch, "2026-12-21T21:05:00", release=REL) is False
    rows = _rows(tmp_path)
    assert len(rows) == 1
    assert rows[0]["seq"] == 7 and rows[0]["release_id"] == CUR and 25 <= rows[0]["wall_s"] <= 120


def test_p5_twin_two_seqs_append_two_rows(tmp_path):
    CH.sample_emit(str(tmp_path), _charter(tmp_path, 7), "2026-12-21T21:00:00", release=REL)
    CH.sample_emit(str(tmp_path), _charter(tmp_path, 8), "2026-12-21T21:05:00", release=REL)
    assert [r["seq"] for r in _rows(tmp_path)] == [7, 8]


@pytest.mark.parametrize("text", [None, '{"meta": {"seq": 1, "emitt', '{"other": 1}'])
def test_sampler_never_raises_and_writes_nothing_on_a_bad_l_json(tmp_path, text):
    st = tmp_path / "charter" / "state"
    st.mkdir(parents=True)
    if text is not None:
        (st / "L.json").write_text(text, encoding="utf-8")
    assert CH.sample_emit(str(tmp_path), str(tmp_path / "charter"), "2026-12-21T21:00:00", release=REL) is False
    assert _rows(tmp_path) == []


def test_receipt_in_shadow_reads_skipped_and_names_what_it_would_read(tmp_path):
    p = tmp_path / CH.STORE_REL
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(_s(141.0)) + "\n", encoding="utf-8")
    r, line = CH.headroom_receipt("2026-12-21", str(tmp_path), shadow=True, release_id=CUR, runs=[])
    assert r.question_id == "HC.command.headroom" and r.outcome == "SKIPPED"
    assert "SHADOW" in r.detail and "RED" in r.detail


def test_warn_fraction_is_the_pre_registered_third():
    assert CH.WARN_FRACTION == pytest.approx(1 / 3)
