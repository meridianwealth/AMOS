"""I36 HC-FIELD-REACH — a field in a store that no code and no page reads.
The backlog is recorded; what joins it is named. Planted both ways.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health import field_reach as fr

REPO = Path(__file__).resolve().parents[1]


def _write(root: Path, rel: str, text: str):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _store(root: Path, rows, rel="data/tester/telemetry.jsonl"):
    _write(root, rel, "".join(json.dumps(r) + "\n" for r in rows))


def _estate(root: Path, **extra):
    _store(root, [dict({"strategy_id": f"S-{i}", "running_score": i * 0.1,
                        "exit_code": "stop", "cost_basis": "fees"}, **extra)
                  for i in range(40)])
    _write(root, "scripts/loop_tester.py",
           'def step(row):\n    return row["running_score"], row.get("strategy_id")\n')


def _ask(root: Path, day="2026-10-02", **kw):
    return fr.field_reach_receipt(day, str(root), str(root / "health"), **kw)


def test_reads_are_subscripts_gets_in_tests_and_attributes_and_pages(tmp_path):
    _write(tmp_path, "adaptive_apex/x.py",
           'def f(r, o):\n    a = r["one"]\n    b = r.get("two")\n'
           '    c = "three" in r\n    d = o.four\n    r["five"] = 1\n    return a, b, c, d\n')
    _write(tmp_path, "page.html", "<div>{{ six }}</div>")
    read = fr.names_read(str(tmp_path))
    assert {"one", "two", "three", "four"} <= read and "five" not in read
    assert "six" in fr.page_text(str(tmp_path))


def test_the_first_night_records_and_the_unread_field_is_in_the_record(tmp_path):
    _estate(tmp_path)
    r, joined = _ask(tmp_path)
    assert r.outcome == "SKIPPED" and "recorded tonight" in r.detail
    state = json.loads((tmp_path / "health" / fr.STATE_BASENAME).read_text())
    assert state["unread"] == ["data/tester/telemetry.jsonl::exit_code"]
    assert "1 of 3 fields" in r.detail and "1 prose fields not judged" in r.detail
    assert _ask(tmp_path, day="2026-10-03")[0].outcome == "GREEN"


def test_a_field_that_joins_the_unread_is_named_and_stays_named(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _estate(tmp_path, fill_quality="full")
    r, joined = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "AMBER" and joined == ["data/tester/telemetry.jsonl::fill_quality"]
    assert "data/tester/telemetry.jsonl: `fill_quality`" in r.detail
    assert "exit_code" not in r.detail
    # ~~assert _ask(tmp_path, day="2026-10-04")[0].outcome == "AMBER"~~
    # Dated correction, 2026-12-01 (F20 / CL-1018, session A8; research/
    # R-CL993-2-saturated-record-alarms-four-steps.md, gate BUILD R3): named the
    # night it joins, then COUNTED in the backlog (HC.field_reach read AMBER
    # 54 of 54 live nights under "stays named").
    r, _ = _ask(tmp_path, day="2026-10-04")
    assert r.outcome == "GREEN" and "backlog 1 field(s)" in r.detail


def test_the_same_field_with_a_reader_in_code_or_on_a_page_is_not_named(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _estate(tmp_path, fill_quality="full")
    _write(tmp_path, "scripts/loop_tester.py",
           'def step(row):\n    return row["running_score"], row.get("strategy_id"), row.get("fill_quality")\n')
    assert _ask(tmp_path, day="2026-10-03")[0].outcome == "GREEN"
    _estate(tmp_path, fill_quality="full", venue_session="ams")
    _write(tmp_path, "scripts/loop_tester.py",
           'def step(row):\n    return row["running_score"], row.get("strategy_id"), row.get("fill_quality")\n')
    _write(tmp_path, "crew.html", "<td>{{ r.venue_session }}</td>")
    assert _ask(tmp_path, day="2026-10-04")[0].outcome == "GREEN"


def test_a_prose_field_is_for_people_and_is_not_judged(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _estate(tmp_path, fill_note="partial", basis="measured", why="x")
    r, joined = _ask(tmp_path, day="2026-10-03")
    assert r.outcome == "GREEN" and joined == []


def test_the_record_shrinks_when_a_reader_appears_and_never_grows(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path)
    _write(tmp_path, "scripts/loop_tester.py",
           'def step(row):\n    return row["running_score"], row.get("strategy_id"), row["exit_code"]\n')
    _ask(tmp_path, day="2026-10-03")
    state = json.loads((tmp_path / "health" / fr.STATE_BASENAME).read_text())
    assert state["unread"] == []
    _estate(tmp_path)                                   # reader gone: it is news
    assert _ask(tmp_path, day="2026-10-04")[0].outcome == "AMBER"


def test_in_shadow_it_measures_and_read_only_writes_nothing(tmp_path):
    _estate(tmp_path)
    _ask(tmp_path, read_only=True)
    assert not (tmp_path / "health").exists()
    _ask(tmp_path)
    _estate(tmp_path, fill_quality="full")
    r, joined = _ask(tmp_path, day="2026-10-03", shadow=True)
    assert joined and r.outcome == "SKIPPED" and r.detail.startswith("SHADOW")


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", "") == "field_reach_receipt"]
    assert len(calls) == 1
