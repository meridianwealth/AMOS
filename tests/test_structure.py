"""I38e HC-STRUCTURE — a function no ordinary function in this estate is as
long as is named when it JOINS the record; the backlog is recorded, not
re-alarmed. Two-way per R-24 (a): the planted 250-line function reads AMBER
by name; the same body split into stations reads GREEN, on the same path.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import structure as st  # noqa: E402


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "estate"
    (root / "adaptive_apex" / "x").mkdir(parents=True)
    (root / "adaptive_apex" / "x" / "small.py").write_text(
        "def a():\n    return 1\n\n\ndef b(y):\n    z = y + 1\n    return z\n", encoding="utf-8")
    return root


def _long_body(n_lines: int, locals_n: int) -> str:
    lines = ["def stages(x):"]
    for i in range(locals_n):
        lines.append(f"    v{i} = x + {i}")
    while len(lines) < n_lines:
        lines.append("    x = x + 1")
    lines.append("    return x")
    return "\n".join(lines) + "\n"


def _split_body() -> str:
    parts = []
    for s in range(5):
        parts.append(f"def stage_{s}(x):")
        for i in range(8):
            parts.append(f"    v{i} = x + {i}")
        for _ in range(38):
            parts.append("    x = x + 1")
        parts.append("    return x\n\n")
    return "\n".join(parts)


def test_first_night_records_the_backlog_and_raises_nothing(tmp_path):
    root = _tree(tmp_path)
    (root / "adaptive_apex" / "x" / "big.py").write_text(_long_body(260, 45), encoding="utf-8")
    r, got = st.structure_receipt("2026-10-04", str(root))
    assert r.outcome == "SKIPPED" and "recorded tonight" in r.detail
    assert "1 of 3 functions over 200 lines, 1 of them with more than 40 locals" in r.detail
    r, _ = st.structure_receipt("2026-10-05", str(root))
    assert r.outcome == "GREEN" and "nothing joined" in r.detail      # the backlog is not re-alarmed


def test_two_way_a_planted_long_function_joins_and_its_split_twin_is_quiet(tmp_path):
    root = _tree(tmp_path)
    st.structure_receipt("2026-10-04", str(root))                      # the record
    # the fault: one 250-line function with 45 shared locals
    (root / "adaptive_apex" / "x" / "fault.py").write_text(_long_body(250, 45), encoding="utf-8")
    r, _ = st.structure_receipt("2026-10-05", str(root))
    assert r.outcome == "AMBER" and "adaptive_apex/x/fault.py::stages (251 lines, 46 locals)" in r.detail
    # shadow cap
    r, _ = st.structure_receipt("2026-10-05", str(root), read_only=True, shadow=True)
    assert r.outcome == "SKIPPED" and r.detail.startswith("SHADOW")
    # the twin: the same work as five 48-line stations
    (root / "adaptive_apex" / "x" / "fault.py").unlink()
    (root / "adaptive_apex" / "x" / "twin.py").write_text(_split_body(), encoding="utf-8")
    r, got = st.structure_receipt("2026-10-06", str(root))
    assert r.outcome == "GREEN", r.detail
    assert not got["over"]


def test_a_function_leaving_the_set_shrinks_the_record(tmp_path):
    root = _tree(tmp_path)
    big = root / "adaptive_apex" / "x" / "big.py"
    big.write_text(_long_body(260, 45), encoding="utf-8")
    st.structure_receipt("2026-10-04", str(root))
    big.write_text(_split_body(), encoding="utf-8")
    st.structure_receipt("2026-10-05", str(root))
    import json
    state = json.loads((root / "data" / "health" / st.STATE_BASENAME).read_text(encoding="utf-8"))
    assert state["over"] == []
    big.write_text(_long_body(260, 45), encoding="utf-8")            # back again: it JOINS
    r, _ = st.structure_receipt("2026-10-06", str(root))
    assert r.outcome == "AMBER"


def test_the_live_tree_names_the_checker_itself_first():
    """Measured 2026-10-04: 17 functions over 200 lines, the longest three
    being pipeline.process_market_event, full_assurance.run_full_assurance
    and loop_background.main. The lens names its own estate; this pins
    only that the survey runs and that the thresholds are the stated ones."""
    got = st.survey(str(REPO))
    assert got["functions"] > 1000
    assert st.LENGTH == 200 and st.LOCALS == 40
    assert all(v["length"] > st.LENGTH for v in got["over"].values())
