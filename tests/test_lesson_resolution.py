"""F5 (charter build order addendum 21, 2026-09-20): a lesson resolves only
by its cause's rule on a record dated on/after it (registry) or after it
(admission, parity); the lessons ledger is never written; the resolution
store is append-only and idempotent; an absent record store resolves
nothing of its kind; an unruled cause is listed, never silently open."""

import json
import os

from adaptive_apex.testing import lesson_resolution as lr


def _les(i, cause, sid, date):
    return {"lesson_id": f"L{i}", "kind": "REAL", "date": date, "cause": cause, "strategy_id": sid,
            "statement": "s"}


def test_intake_mismatch_resolves_on_a_registry_row_on_or_after_the_lesson_or_a_later_admission():
    lessons = [_les(1, "intake_mismatch", "S1", "2026-09-09"), _les(2, "intake_mismatch", "S2", "2026-09-09"),
               _les(3, "intake_mismatch", "S3", "2026-09-12")]
    registry = [{"strategy_id": "S1", "verified_on": "2026-09-09"}, {"strategy_id": "S3", "verified_on": "2026-09-11"}]
    progress = [{"cycle_on": "2026-09-18", "intake": {"admitted": ["S2"]}}]
    out = lr.resolve(lessons, progress, [], registry)
    by = {r["lesson_id"]: r for r in out["resolved"]}
    assert by["L1"]["resolved_on"] == "2026-09-09" and lr.REGISTRY in by["L1"]["evidence"]   # same day counts
    assert by["L2"]["resolved_on"] == "2026-09-18" and lr.TESTER_PROGRESS in by["L2"]["evidence"]
    assert "L3" not in by and out["open"] == 1            # a row BEFORE the lesson resolves nothing


def test_data_revision_resolves_only_on_a_later_parity_ok_row():
    lessons = [_les(1, "data_revision", "S1", "2026-09-10"), _les(2, "data_revision", "S2", "2026-09-10")]
    parity = [{"strategy_id": "S1", "data_date": "2026-09-12", "verdict": "PARITY_OK"},
              {"strategy_id": "S2", "data_date": "2026-09-12", "verdict": "DEFECT_DATA_REVISION"},
              {"strategy_id": "S2", "data_date": "2026-09-09", "verdict": "PARITY_OK"}]
    out = lr.resolve(lessons, [], parity, [])
    assert [r["lesson_id"] for r in out["resolved"]] == ["L1"] and out["resolved"][0]["resolved_on"] == "2026-09-12"
    assert out["open"] == 1


def test_absent_record_stores_resolve_nothing_and_unruled_causes_are_listed():
    lessons = [_les(1, "intake_mismatch", "S1", "2026-09-09"), _les(2, "data_revision", "S1", "2026-09-09"),
               _les(3, "drawdown outside envelope", "S1", "2026-09-09"),
               {"lesson_id": "P", "kind": "PLACEHOLDER", "cause": "intake_mismatch", "strategy_id": "S1", "date": "2026-09-01"}]
    out = lr.resolve(lessons, None, None, None)
    assert out["resolved"] == [] and out["open"] == 3 and out["unruled"] == ["drawdown outside envelope"]


def test_append_is_its_own_store_idempotent_and_dated_by_the_evidence(tmp_path):
    root = str(tmp_path)
    os.makedirs(os.path.join(root, "data", "forward")); os.makedirs(os.path.join(root, "data", "tester"))
    with open(os.path.join(root, lr.LESSONS), "w") as fh:
        fh.write(json.dumps(_les(1, "intake_mismatch", "S1", "2026-09-09")) + "\n")
    with open(os.path.join(root, lr.REGISTRY), "w") as fh:
        fh.write(json.dumps({"strategy_id": "S1", "verified_on": "2026-09-11"}) + "\n")
    before = open(os.path.join(root, lr.LESSONS), encoding="utf-8").read()
    r1 = lr.append_resolutions(root, "2026-09-20")
    r2 = lr.append_resolutions(root, "2026-09-21")
    assert r1["appended"] == 1 and r2["appended"] == 0 and r2["already"] == 1
    rows = [json.loads(l) for l in open(os.path.join(root, lr.RESOLUTIONS), encoding="utf-8")]
    assert len(rows) == 1 and rows[0]["resolved_on"] == "2026-09-11" and rows[0]["recorded_on"] == "2026-09-20"
    assert open(os.path.join(root, lr.LESSONS), encoding="utf-8").read() == before     # the ledger untouched
    assert lr.resolved_ids(root) == {"L1"}
    assert lr.resolved_ids(str(tmp_path / "nowhere")) is None


def test_absent_lessons_ledger_appends_nothing(tmp_path):
    r = lr.append_resolutions(str(tmp_path), "2026-09-20")
    assert r["appended"] == 0 and "absent" in r["note"]
