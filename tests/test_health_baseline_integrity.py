"""I04 HC-BASELINE-PURGE — every liveness sample is an observation of the
estate, or it is named. Planted both ways, and the recorded act is exercised
end to end on a temporary root.
"""

from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

from adaptive_apex.health import baseline_integrity as bi

REPO = Path(__file__).resolve().parents[1]


def _store(tmp_path, first_row: dict) -> str:
    p = tmp_path / "data" / "health" / "lineage.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(first_row) + "\n" + json.dumps({"tick": 1}) + "\n",
                 encoding="utf-8")
    return str(p)


def test_a_stage_the_nightly_does_not_record_is_foreign():
    samples = {"drill.stage": [1.0, 1.1, 99.0], "stage": [1.0],
               "c48.lineage.jsonl": [0.1], "tester.loop": [0.0]}
    got = bi.audit(samples, "2026-10-02", lambda stage: None)
    assert [(p["stage"], p["kind"], p["count"]) for p in got] == [
        ("drill.stage", "foreign-stage", 3), ("stage", "foreign-stage", 1)]


def test_an_age_above_the_stores_lifetime_is_impossible_and_named(tmp_path):
    path = _store(tmp_path, {"action": "read", "tick": 20260903})
    samples = {"c48.lineage.jsonl": [117.3, 0.02, 93.4, 0.01, 29.9, 30.5]}
    got = bi.audit(samples, "2026-10-02", lambda stage: path)
    assert len(got) == 1
    p = got[0]
    assert p["kind"] == "impossible-age" and p["indexes"] == [0, 2, 5]
    assert p["store_began"] == "2026-09-03" and p["lifetime_days"] == 30.0
    assert (p["min"], p["max"]) == (30.5, 117.3)


def test_an_old_age_on_an_old_store_is_an_observation(tmp_path):
    path = _store(tmp_path, {"date": "2026-06-01", "x": 1})
    samples = {"c30.judge_calibration.jsonl": [34.6, 22.1, 9.6]}
    assert bi.audit(samples, "2026-10-02", lambda stage: path) == []


def test_a_store_with_no_dated_first_row_is_not_judged_and_is_counted_so(tmp_path):
    path = _store(tmp_path, {"equity": 1.0, "held": False})
    samples = {"c35.t1_state.jsonl": [500.0]}
    assert bi.audit(samples, "2026-10-02", lambda stage: path) == []
    assert bi.judged_stages(samples, lambda stage: path) == 0


def test_the_first_row_day_is_the_earliest_real_date_on_the_row(tmp_path):
    assert bi.first_row_day(_store(tmp_path, {"tick": 20260903})) == "2026-09-03"
    assert bi.first_row_day(_store(
        tmp_path, {"recorded_on": "2026-09-04", "occurred_at": "2026-09-01T10:00"})
    ) == "2026-09-01"
    assert bi.first_row_day(_store(tmp_path, {"id": 20261399, "n": 3})) is None
    assert bi.first_row_day(str(tmp_path / "absent.jsonl")) is None


def test_purged_removes_exactly_what_was_named_and_drops_an_emptied_stage():
    samples = {"drill.stage": [1.0, 1.1], "c48.lineage.jsonl": [117.0, 0.02, 99.0]}
    problems = [{"stage": "drill.stage", "indexes": [0, 1]},
                {"stage": "c48.lineage.jsonl", "indexes": [0, 2]}]
    assert bi.purged(samples, problems) == {"c48.lineage.jsonl": [0.02]}


def _health(tmp_path, samples) -> Path:
    health = tmp_path / "data" / "health"
    health.mkdir(parents=True, exist_ok=True)
    (health / "alive_baselines.json").write_text(json.dumps(samples),
                                                 encoding="utf-8")
    return health


def test_the_nightly_question_names_the_stage_and_goes_green_once_clean(tmp_path):
    _store(tmp_path, {"tick": 20260903})
    health = _health(tmp_path, {"drill.stage": [1.0] * 20,
                                "c48.lineage.jsonl": [0.02, 117.3, 0.01]})
    r = bi.integrity_receipt("2026-10-02", str(tmp_path), str(health))
    assert r.outcome == "AMBER" and r.question_id == bi.QUESTION_ID
    assert "21 of 23" in r.detail
    assert "drill.stage: 20 sample(s)" in r.detail
    assert "c48.lineage.jsonl: 1 sample(s)" in r.detail
    _health(tmp_path, {"c48.lineage.jsonl": [0.02, 0.01]})
    r = bi.integrity_receipt("2026-10-02", str(tmp_path), str(health))
    assert r.outcome == "GREEN"
    assert "1 stages, 2 samples" in r.detail and "1 stages have a dated" in r.detail


def test_no_baselines_is_unmeasured_and_says_so(tmp_path):
    r = bi.integrity_receipt("2026-10-02", str(tmp_path),
                             str(tmp_path / "data" / "health"))
    assert r.outcome == "SKIPPED" and "UNMEASURED" in r.detail


def _script():
    spec = importlib.util.spec_from_file_location(
        "purge_baseline_nonobservations",
        REPO / "scripts" / "purge_baseline_nonobservations.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_recorded_act_keeps_the_original_and_changes_nothing_twice(
        tmp_path, monkeypatch, capsys):
    _store(tmp_path, {"tick": 20260903})
    before = {"drill.stage": [1.0, 1.1, 99.0],
              "c48.lineage.jsonl": [0.02, 0.03, 117.3], "tester.loop": [0.0]}
    health = _health(tmp_path, before)
    (health / "alive_last_on.json").write_text(json.dumps(
        {"drill.stage": "drill", "c48.lineage.jsonl": "2026-09-07",
         "tester.loop": "2026-10-02"}), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    mod = _script()
    out = tmp_path / "kept"

    monkeypatch.setattr("sys.argv", ["x", "--run-on", "2026-10-02"])
    assert mod.main() == 0                                    # dry run
    assert json.loads((health / "alive_baselines.json").read_text()) == before
    assert not out.exists()

    monkeypatch.setattr("sys.argv", ["x", "--apply", "--run-on", "2026-10-02",
                                     "--out", str(out)])
    assert mod.main() == 0
    assert json.loads((out / "alive_baselines.before.json").read_text()) == before
    after = json.loads((health / "alive_baselines.json").read_text())
    assert after == {"c48.lineage.jsonl": [0.02, 0.03], "tester.loop": [0.0]}
    last = json.loads((health / "alive_last_on.json").read_text())
    # the day on file was the removed sample's own, so it is cleared; an
    # untouched stage keeps its day
    assert last == {"tester.loop": "2026-10-02"}
    record = json.loads((out / "purge_record.json").read_text())
    assert (record["samples_before"], record["samples_after"]) == (7, 3)
    assert {s["stage"]: s["removed"] for s in record["stages"]} == {
        "drill.stage": 3, "c48.lineage.jsonl": 1}

    capsys.readouterr()
    assert mod.main() == 0                                    # nothing left
    assert "nothing to remove" in capsys.readouterr().out
    assert json.loads((health / "alive_baselines.json").read_text()) == after


def test_the_kept_original_is_never_overwritten(tmp_path, monkeypatch):
    health = _health(tmp_path, {"drill.stage": [1.0]})
    out = tmp_path / "kept"
    out.mkdir()
    (out / "alive_baselines.before.json").write_text("{}", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["x", "--apply", "--run-on", "2026-10-02",
                                     "--out", str(out)])
    assert _script().main() == 2
    assert json.loads((health / "alive_baselines.json").read_text()) == {
        "drill.stage": [1.0]}
    assert (out / "alive_baselines.before.json").read_text() == "{}"


def test_the_live_baselines_hold_only_observations_of_the_estate():
    """The estate-level pin. Before the recorded act of 2026-10-02 this read
    708 of 1,231 samples not observations (ledger addendum for I04)."""
    path = REPO / "data" / "health" / "alive_baselines.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    import datetime
    today = datetime.date.today().isoformat()   # a test may read the clock
    problems = bi.audit(samples, today, bi.wiring_store_of(str(REPO)))
    assert problems == [], [(p["stage"], p["kind"], p["count"]) for p in problems]


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "integrity_receipt"]
    assert len(calls) == 1
