"""I27 HC-FREEZE — the checker writes the freeze board from effective REDs,
scoped per freeze_policy; each loop reads it at its gate, fail-open.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.freeze_board import (ACTS, FRESH_DAYS, board_line, build_board,
                                               frozen, read_board, record_refusal,
                                               write_board)

REPO = Path(__file__).resolve().parents[1]


def _eff(qid, comp, effective="RED", raw="RED"):
    return {qid: {"raw": raw, "effective": effective, "reason": "planted", "suite": None,
                  "escalated": False, "component_no": comp, "checker": "ALIVE"}}


def test_an_effective_red_freezes_its_loops_act_and_a_downgraded_one_does_not(tmp_path):
    eff = {}
    eff.update(_eff("Q26.A1", 26))                      # Spawn — CREATION LOOP
    eff.update(_eff("Q41.A1", 41))                      # Promotion judge — TESTING LOOP
    eff.update(_eff("Q2.A1", 2))                        # Screen gate — PROSPECTING LOOP
    eff.update(_eff("Q50.C1", 50))                      # Harness — unscoped
    eff.update(_eff("Q30.A1", 30, effective="AMBER"))   # downgraded: no freeze
    board = build_board("2026-10-03", eff)
    acts = sorted(f["act"] for f in board["freezes"])
    assert acts == ["level_moves", "promotions", "spawn_and_judge"]
    assert board["unscoped_effective_red"] == ["Q50.C1"]
    write_board(board, health_root=str(tmp_path))
    assert read_board(str(tmp_path))["run_on"] == "2026-10-03"
    for act in ACTS:
        is_frozen, why = frozen(act, str(tmp_path), today="2026-10-03")
        assert is_frozen and "FROZEN by the health checker's board" in why
    hist = (tmp_path / "freeze_board_history.jsonl").read_text().splitlines()
    assert len(hist) == 1
    assert "3 freeze(s)" in board_line(board)


def test_an_empty_board_no_board_and_a_stale_board_freeze_nothing(tmp_path):
    assert frozen("spawn_and_judge", str(tmp_path / "none")) == (False, "no freeze board on disk (fail-open)")
    board = build_board("2026-10-03", _eff("Q26.A1", 26, effective="AMBER"))
    write_board(board, health_root=str(tmp_path))
    ok, why = frozen("spawn_and_judge", str(tmp_path), today="2026-10-03")
    assert not ok and "no freeze on spawn_and_judge" in why
    assert "empty" in board_line(board) and "inert" in board_line(board)
    write_board(build_board("2026-09-01", _eff("Q26.A1", 26)), health_root=str(tmp_path))
    ok, why = frozen("spawn_and_judge", str(tmp_path), today="2026-10-03")
    assert not ok and f"> {FRESH_DAYS}" in why and "stale" in why
    (tmp_path / "freeze_board.json").write_text("{not json", encoding="utf-8")
    assert frozen("promotions", str(tmp_path))[0] is False
    try:
        frozen("not_an_act", str(tmp_path))
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown act was accepted")


def test_a_refusal_is_recorded_and_never_raises(tmp_path):
    record_refusal("promotions", "TESTING LOOP", "FROZEN", "2026-10-03", detail="t2 skipped",
                   health_root=str(tmp_path))
    rows = [json.loads(l) for l in (tmp_path / "freeze_refusals.jsonl").read_text().splitlines()]
    assert rows == [{"act": "promotions", "detail": "t2 skipped", "loop": "TESTING LOOP",
                     "on": "2026-10-03", "reason": "FROZEN"}]
    record_refusal("promotions", "TESTING LOOP", "x", "2026-10-03", health_root=str(tmp_path / "f.txt" / "x"))


def _gate_calls(path: Path):
    src = path.read_text(encoding="utf-8")
    return [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
            and getattr(n.func, "id", "") == "frozen"
            and n.args and isinstance(n.args[0], ast.Constant)]


def test_each_loop_reads_the_board_at_the_act_the_policy_names():
    acts = {}
    for script, act in (("loop_background.py", "spawn_and_judge"), ("loop_tester.py", "promotions"),
                        ("run_prospecting.py", "level_moves")):
        calls = _gate_calls(REPO / "scripts" / script)
        assert len(calls) == 1, f"{script}: {len(calls)} gate reads"
        assert calls[0].args[0].value == act
        assert any(k.arg == "health_root" for k in calls[0].keywords), f"{script}: relative health root"
        acts[script] = act
    assert set(acts.values()) == set(ACTS)
    nightly = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    names = [getattr(n.func, "id", "") for n in ast.walk(ast.parse(nightly)) if isinstance(n, ast.Call)]
    assert names.count("build_board") == 1 and names.count("write_board") == 1
