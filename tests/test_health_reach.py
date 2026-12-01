"""I19 HC-REACH — a module or a function that joins what nothing running
reaches is named; the backlog is recorded, not re-alarmed. Planted both ways
on a temporary root.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import reach

REPO = Path(__file__).resolve().parents[1]


def _write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _estate(root: Path):
    """One standing loop that reaches `engine` and not `shelf`."""
    _write(root, "adaptive_apex/__init__.py", "")
    _write(root, "adaptive_apex/engine.py",
           "def fire():\n    return 1\n\n\ndef spare():\n    return 2\n\n\n"
           "def _private():\n    return 3\n")
    _write(root, "adaptive_apex/shelf.py", "def idle():\n    return 0\n")
    _write(root, "scripts/loop_tester.py",
           "from adaptive_apex.engine import fire\n\nfire()\n")


def _ask(root: Path, day="2026-10-02", **kw):
    r, got = reach.reach_receipt(day, str(root), str(root / "health"), **kw)
    return r, got


def test_the_first_night_records_and_raises_nothing(tmp_path):
    _estate(tmp_path)
    r, got = _ask(tmp_path)
    assert r.outcome == "SKIPPED" and "recorded tonight" in r.detail
    assert got["unreached"] == ["adaptive_apex/shelf.py"]
    assert got["uncalled"] == ["adaptive_apex/engine.py::spare"]
    assert "1 of 2 modules" in r.detail and "1 of 2 public functions" in r.detail
    state = json.loads((tmp_path / "health" / reach.STATE_BASENAME).read_text())
    assert state["recorded_on"] == "2026-10-02"


def test_the_recorded_backlog_is_not_alarmed_again(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    r, _ = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "GREEN"
    assert "nothing has joined the unreached since 2026-10-02" in r.detail


def test_a_module_built_and_wired_to_nothing_is_named(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "adaptive_apex/fold_agreement.py",
           "def fold_agreement(xs):\n    return len(xs)\n")
    _write(tmp_path, "tests/test_fold_agreement.py",
           "from adaptive_apex.fold_agreement import fold_agreement\n")
    r, _ = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "AMBER"
    assert "adaptive_apex/fold_agreement.py (module, in no closure)" in r.detail
    # ~~... and it stays named: the record never grows by itself~~
    # ~~assert _ask(tmp_path, day="2026-10-04")[0].outcome == "AMBER"~~
    # Dated correction, 2026-12-01 (F20 / CL-993, session A8; the four steps in
    # research/R-CL993-2-saturated-record-alarms-four-steps.md, gate
    # scripts/mc_cl993_reach_two_tiers.py BUILD R3): "stays named" was the
    # saturation itself (AMBER 54 of 54 live nights). It is named the night it
    # joins; on the next quiet night it is COUNTED in the backlog, not re-raised.
    r, _ = _ask(tmp_path, day="2026-10-04")
    assert r.outcome == "GREEN" and "backlog 1 built and not reached" in r.detail


def test_the_same_module_with_a_caller_in_a_standing_loop_is_not(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "adaptive_apex/fold_agreement.py",
           "def fold_agreement(xs):\n    return len(xs)\n")
    _write(tmp_path, "scripts/loop_tester.py",
           "from adaptive_apex.engine import fire\n"
           "from adaptive_apex.fold_agreement import fold_agreement\n\n"
           "fire()\nfold_agreement([1])\n")
    assert _ask(tmp_path, day="2026-10-03")[0].outcome == "GREEN"


def test_a_function_in_a_reached_module_that_nothing_reached_uses_is_named(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "adaptive_apex/engine.py",
           "def fire():\n    return 1\n\n\ndef spare():\n    return 2\n\n\n"
           "def permutation_test(xs):\n    return xs\n")
    r, _ = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "AMBER"
    assert ("permutation_test in adaptive_apex/engine.py (used by no reached "
            "file)") in r.detail
    assert "spare" not in r.detail                 # recorded on the first night


def test_a_function_that_loses_its_last_caller_is_named(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "scripts/loop_tester.py", "import adaptive_apex.engine\n")
    r, _ = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "AMBER" and "fire in adaptive_apex/engine.py" in r.detail


def test_a_name_used_as_a_dispatch_string_counts_as_reached(tmp_path):
    _estate(tmp_path)
    _write(tmp_path, "scripts/loop_tester.py",
           "import adaptive_apex.engine as e\n\n"
           "for name in ('fire', 'spare'):\n    getattr(e, name)()\n")
    _, got = _ask(tmp_path)
    assert got["uncalled"] == []


def test_the_record_shrinks_when_something_is_wired_and_never_grows(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "scripts/loop_tester.py",
           "from adaptive_apex.engine import fire\nimport adaptive_apex.shelf\n\n"
           "fire()\n")
    _ask(tmp_path, day="2026-10-03")
    state = json.loads((tmp_path / "health" / reach.STATE_BASENAME).read_text())
    assert state["unreached"] == [] and state["recorded_on"] == "2026-10-02"
    # un-wire it again: it is not in the record any more, so it is named
    _estate(tmp_path)
    r, _ = _ask(tmp_path, day="2026-10-04")
    assert r.outcome == "AMBER" and "adaptive_apex/shelf.py" in r.detail


def test_read_only_writes_nothing(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path, read_only=True)
    assert not (tmp_path / "health").exists()


def test_what_runs_is_the_managers_own_table_plus_the_nightly():
    from scripts import daemon_manager
    got = reach.entries(str(REPO))
    assert reach.NIGHTLY in got
    assert {argv[0] for argv, _ in daemon_manager.LOOPS.values()} <= set(got)


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "reach_receipt"]
    assert len(calls) == 1
