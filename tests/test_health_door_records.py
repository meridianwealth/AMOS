"""I16 HC-DOOR-TALLY and I17 HC-VERDICT-REPLAY — a gate that has never
rejected, a value compared with itself, and a verdict its own record does not
reproduce. Planted both ways on a temporary root; no door is named in the
module under test.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import door_records as dr

REPO = Path(__file__).resolve().parents[1]
DAY = "2026-10-02"


def _door(state, value, threshold):
    return {"state": state, "value": value, "threshold": threshold, "reason": ""}


def _store(root: Path, rows, rel="data/loop_state/judged.jsonl"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _ask(root: Path):
    return {r.question_id: r for r in dr.door_receipts(DAY, str(root))}


def _healthy(n=40):
    """A door that passes at or above 1.0 and has rejected."""
    return [{"doors": {"edge_floor": _door("PASSED" if i % 3 else "FAILED",
                                           1.5 if i % 3 else 0.4, 1.0)}}
            for i in range(n)]


def test_a_healthy_door_draws_nothing(tmp_path):
    _store(tmp_path, _healthy())
    got = _ask(tmp_path)
    assert [r.outcome for r in got.values()] == ["GREEN"] * 3
    assert "1 doors found" in got["HC.door.tally"].inputs_note


def test_a_door_with_no_rejection_on_record_is_named(tmp_path):
    rows = [{"doors": {"lag_gate": _door("PASSED", 0.0, 29.0)}} for _ in range(40)]
    _store(tmp_path, rows)
    r = _ask(tmp_path)["HC.door.tally"]
    assert r.outcome == "AMBER"
    assert "`lag_gate` has never rejected: PASSED on 40 of 40 verdicts" in r.detail
    assert "data/loop_state/judged.jsonl" in r.detail
    # one rejection anywhere and it is no longer named
    _store(tmp_path, rows + [{"doors": {"lag_gate": _door("FAILED", 31.0, 29.0)}}])
    assert _ask(tmp_path)["HC.door.tally"].outcome == "GREEN"


def test_a_value_equal_to_its_own_threshold_is_named_at_the_floor(tmp_path):
    def rows(n_equal):
        return ([{"doors": {"envelope": _door("PASSED", 0.25, 0.25)}}] * n_equal
                + [{"doors": {"envelope": _door("FAILED", 0.9, 0.3)}}] * 5
                + [{"doors": {"envelope": _door("PASSED", 0.1, 0.3)}}] * 10)
    _store(tmp_path, rows(30))
    r = _ask(tmp_path)["HC.door.equal"]
    assert r.outcome == "AMBER" and "equal to its own threshold on 30 rows" in r.detail
    _store(tmp_path, rows(29))
    assert _ask(tmp_path)["HC.door.equal"].outcome == "GREEN"


def test_a_verdict_its_record_does_not_reproduce_is_counted_and_named(tmp_path):
    rows = _healthy(60)
    # the fault: PASSED stored beside a value far below the threshold
    rows += [{"doors": {"edge_floor": _door("PASSED", -810.3, 1.0)}}] * 7
    _store(tmp_path, rows)
    r = _ask(tmp_path)["HC.door.replay"]
    assert r.outcome == "AMBER"
    assert "`edge_floor`: 7 of 67 verdicts do not follow" in r.detail
    assert "most pass at or above it" in r.detail


def test_the_comparison_is_learned_so_a_pass_below_door_is_not_a_fault(tmp_path):
    rows = [{"doors": {"cost_limit": _door("PASSED" if i % 2 else "FAILED",
                                           0.2 if i % 2 else 3.0, 1.0)}}
            for i in range(50)]
    _store(tmp_path, rows)
    assert _ask(tmp_path)["HC.door.replay"].outcome == "GREEN"


def test_a_door_under_the_floor_is_not_judged(tmp_path):
    _store(tmp_path, [{"doors": {"lag_gate": _door("PASSED", 0.0, 29.0)}}] * 29)
    got = _ask(tmp_path)
    assert [r.outcome for r in got.values()] == ["GREEN"] * 3
    assert "0 with 30 verdicts or more" in got["HC.door.tally"].inputs_note


def test_no_door_anywhere_is_unmeasured_not_green(tmp_path):
    _store(tmp_path, [{"verdict": "PASS"}] * 40)
    assert {r.outcome for r in _ask(tmp_path).values()} == {"SKIPPED"}


def test_a_door_is_found_at_any_depth_and_across_stores(tmp_path):
    deep = [{"stations": [{"gate": {"inner": _door("PASSED", 2.0, 1.0)}}]}] * 20
    _store(tmp_path, deep, "data/tester/a.jsonl")
    _store(tmp_path, deep, "data/tester/b.jsonl")
    r = _ask(tmp_path)["HC.door.tally"]
    assert r.outcome == "AMBER" and "PASSED on 40 of 40" in r.detail
    assert "data/tester/a.jsonl, data/tester/b.jsonl" in r.detail


def test_a_door_that_cannot_evaluate_is_not_counted_as_a_verdict(tmp_path):
    rows = ([{"doors": {"envelope": _door("CANNOT_EVALUATE", 0.3, None)}}] * 40
            + [{"doors": {"envelope": _door("PASSED", 0.1, 0.3)}}] * 10)
    _store(tmp_path, rows)
    got = _ask(tmp_path)
    assert [r.outcome for r in got.values()] == ["GREEN"] * 3     # 10 verdicts


def test_the_module_names_no_door():
    src = (REPO / "adaptive_apex" / "health" / "door_records.py").read_text(
        encoding="utf-8")
    code = "\n".join(
        ast.get_source_segment(src, n) or "" for n in ast.parse(src).body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)))
    for name in ("regime_lag", "drawdown_envelope", "kc1_risk_gate",
                 "kc2_return_floor", "cost_speed_limit"):
        assert name not in code, f"{name} is named in the code, not derived"


def test_the_nightly_asks_the_three_questions():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "door_receipts"]
    assert len(calls) == 1
