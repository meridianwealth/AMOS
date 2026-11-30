"""F243 / CL-910 act (c): the planted exercises for protocol items P1.1 and P1.2
(`adaptive_apex/health/registration_exercise.py`), as R-CL99-4 4c was ruled
(ledger note 10592b6b under addendum 1424).

Two-way (R-24 (a)): each detector reads its RED plants as the fault and its
GREEN twin as healthy, on the shipped path (`registration_record.build`); the
receipt reads the estate, is capped in shadow, and refuses to read the estate
at all when its own detector misreads a plant. The re-point in
`config/protocol_reference.yaml` is pinned, and the lens reads it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import protocol_lens as pl  # noqa: E402
from adaptive_apex.health import reach  # noqa: E402
from adaptive_apex.health import registration_exercise as rx  # noqa: E402

RUN_ON = "2026-11-30"


def _items():
    doc = yaml.safe_load((REPO / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
    return {i["id"]: i for i in doc["items"]}


# -- the re-point ---------------------------------------------------------------

def test_p11_names_the_record_and_its_planted_exercise():
    p11 = _items()["P1.1"]
    assert p11["exercise"] and p11["exercise"]["receipt"] == rx.QID_EX_ANTE
    assert p11["exercise"]["passed_when"] == ["GREEN"]
    assert "adaptive_apex/research/registration_record.py" in p11["modules"]
    for m in p11["modules"]:
        assert (REPO / m).exists(), m


# -- clause 1: the clock ----------------------------------------------------------

def test_clock_plants_read_right_on_the_shipped_build():
    got = rx.clock_plants()
    assert len(got) == 4
    for name, want, read in got:
        assert read == want, (name, want, read)
    assert {w for _n, w, _r in got} == {rx.BEFORE, rx.AFTER, rx.UNDATED}


def test_a_row_with_no_stamp_is_never_read_as_before():
    scored = {"t": "2026-01-02T10:00:05Z", "run_id": "r", "seq": 7}
    assert rx.registered_before({"stamp": None}, scored) == rx.UNDATED
    assert rx.registered_before({}, scored) == rx.UNDATED
    row = {"stamp": {"t": "2026-01-02T10:00:01Z", "run_id": "r", "seq": 3}}
    assert rx.registered_before(row, None) == rx.UNDATED
    assert rx.registered_before(row, {**scored, "seq": 3}) == rx.UNDATED


# -- clause 2: read at judgement -------------------------------------------------

def test_judgement_plants_read_right():
    for name, want, read in rx.judgement_plants():
        assert read is want, (name, want, read)


def test_the_estate_judge_writes_the_row_and_does_not_read_it():
    loop = (REPO / rx.LOOP_SRC).read_text(encoding="utf-8")
    judge = (REPO / rx.JUDGE_SRC).read_text(encoding="utf-8")
    reads, why = rx.judge_reads_registration(loop, judge)
    assert reads is False, why
    assert "bare statement" in why


# -- the receipt ------------------------------------------------------------------

def _estate(tmp_path: Path, loop_src: str, rows=()) -> Path:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "loop_background.py").write_text(loop_src, encoding="utf-8")
    jd = tmp_path / "adaptive_apex" / "research"
    jd.mkdir(parents=True)
    (jd / "judge.py").write_text("X = 1\n", encoding="utf-8")
    if rows:
        st = tmp_path / "data" / "trials"
        st.mkdir(parents=True)
        (st / "registration_record.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return tmp_path


_STAMPED = {"trial_id": "B1", "version": 2,
            "stamp": {"t": "2026-11-30T01:00:00.000Z", "run_id": "r", "seq": 4}}


def test_receipt_is_amber_on_a_judge_that_discards_the_row(tmp_path):
    root = _estate(tmp_path, rx._PLANT_DISCARDS, [_STAMPED])
    r = rx.ex_ante_receipt(RUN_ON, str(root))
    assert r.question_id == rx.QID_EX_ANTE and r.outcome == "AMBER", r.detail
    assert "judgement:" in r.detail and "carries the run's stamp" in r.detail


def test_receipt_names_an_unstamped_newest_row(tmp_path):
    root = _estate(tmp_path, rx._PLANT_DISCARDS, [{"trial_id": "B0", "version": 1}])
    r = rx.ex_ante_receipt(RUN_ON, str(root))
    assert r.outcome == "AMBER" and "clock: the newest row (B0, version 1) carries no stamp" in r.detail


def test_a_judge_that_passes_the_row_on_is_still_capped(tmp_path):
    """The GREEN twin of the judgement clause: the row reaches the verdict,
    which a data-flow reading cannot show is USED, so the receipt says so."""
    root = _estate(tmp_path, rx._PLANT_READS, [_STAMPED])
    r = rx.ex_ante_receipt(RUN_ON, str(root))
    assert r.outcome == "AMBER" and "capped" in r.detail
    assert "binds the row as reg" in r.detail


def test_shadow_files_the_amber_as_skipped(tmp_path):
    root = _estate(tmp_path, rx._PLANT_DISCARDS, [_STAMPED])
    r = rx.ex_ante_receipt(RUN_ON, str(root), shadow=True)
    assert r.outcome == "SKIPPED" and r.detail.startswith("SHADOW")


def test_an_empty_store_is_unmeasured_not_passed(tmp_path):
    root = _estate(tmp_path, "def other():\n    pass\n")
    r = rx.ex_ante_receipt(RUN_ON, str(root))
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail


def test_a_blind_detector_reads_nothing_about_the_estate(tmp_path, monkeypatch):
    root = _estate(tmp_path, rx._PLANT_DISCARDS, [_STAMPED])
    monkeypatch.setattr(rx, "registered_before", lambda row, scored: rx.BEFORE)
    r = rx.ex_ante_receipt(RUN_ON, str(root))
    assert r.outcome == "ERROR" and "MISREAD ITS PLANTS" in r.detail


# -- the lens reads it, and the gate knows it --------------------------------------

def test_the_lens_grades_p11_from_the_receipt(tmp_path):
    root = tmp_path
    mod = root / "adaptive_apex" / "research" / "registration_record.py"
    mod.parent.mkdir(parents=True)
    mod.write_text("X = 1\n", encoding="utf-8")
    (root / "data" / "health").mkdir(parents=True)
    (root / "data" / "health" / "reach.json").write_text(json.dumps(
        {"run_on": RUN_ON, "unreached": [], "uncalled": [], "modules": 1, "reached": 1,
         "defs": 0, "reached_files": ["adaptive_apex/research/registration_record.py"],
         "tree_digest": reach.tree_digest(str(root))}), encoding="utf-8")
    p11 = dict(_items()["P1.1"])
    p11["modules"] = ["adaptive_apex/research/registration_record.py"]
    (root / "config").mkdir()
    doc = {"version": 1, "recorded_on": RUN_ON, "sources": {"AHM2019": {"grade": "A", "citation": "t"}},
           "items": [p11], "limits": ["none"]}
    (root / "config" / "protocol_reference.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    ledger = root / "data" / "health" / "harness_ledger.jsonl"
    for outcome, state in (("AMBER", "FAILING"), ("SKIPPED", "UNEXERCISED"), ("GREEN", "PRESENT")):
        ledger.write_text(json.dumps({"run_on": RUN_ON, "question_id": rx.QID_EX_ANTE,
                                      "outcome": outcome, "detail": "x"}) + "\n", encoding="utf-8")
        why, grades, _ = pl.grade_all(str(root), RUN_ON)
        assert why is None, why
        assert grades[0].state == state, (outcome, grades[0].state, grades[0].reason)


def test_the_question_is_registered_with_the_detector_gate():
    from adaptive_apex.health import detector_changes as dc
    claimed = {q for reg in dc.CHANGES for q in reg.questions}
    assert rx.QID_EX_ANTE in claimed
    assert rx.QID_EX_ANTE not in dc.unclaimed_questions(str(REPO))


def test_the_nightly_asks_it():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    assert "registration_exercise" in src and '"HC.plants.ex_ante" in in_shadow' in src
