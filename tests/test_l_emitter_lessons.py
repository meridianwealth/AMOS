"""D2 (charter build order, CR-035 proposed, 2026-09-19): lessons keyed
per record — the forward lessons ledger projected by strategy id, REAL
rows only, newest first per strategy, counts and causes; absent ledger
omits the key; the live emit carries it with declared sources.
"""
from __future__ import annotations

import json

from adaptive_apex.reporting import l_emitter as e

T0 = 1_790_000_000.0


def _row(i, sid, cause="data_revision", kind="REAL", resolved=False, route=None):
    return {"lesson_id": f"L-{i}", "kind": kind, "date": f"2026-09-{10 + i:02d}",
            "source": "t0_parity", "strategy_id": sid, "cause": cause,
            "statement": f"[{kind}] {sid}: lesson {i}", "resolved": resolved,
            "response_route": route}


def test_lessons_are_keyed_by_strategy_newest_first_real_only(tmp_path):
    """F21 (2026-09-22): this test used to assert `a["unresolved"] == 2` and
    `a["recent"][1]["resolved"] is True`, believing a `resolved` field written
    on a row of the LESSONS LEDGER. It pinned the defect. That ledger carries
    no resolution field and is never written - F5 put resolutions in their own
    append-only store for exactly that reason - so the emitter was reading a
    field its writer never writes, and 13 real resolutions with dated evidence
    read as nothing. The row below still claims `resolved=True` and must now be
    disbelieved, which is the property. See research/R-F21-lesson-resolution-join.md
    and tests/test_lessons_emit_join.py."""
    d = tmp_path / "data" / "forward"
    d.mkdir(parents=True)
    rows = [_row(1, "S-A"), _row(2, "S-A", resolved=True), _row(3, "S-B", cause="intake_mismatch"),
            _row(4, "S-A", kind="PLACEHOLDER"), _row(5, "S-A", route="respawn")]
    (d / "lessons.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out = e._lessons(str(tmp_path), per_strategy=2)
    assert out["count"] == 4 and set(out["strategies"]) == {"S-A", "S-B"}
    a = out["strategies"]["S-A"]
    assert a["n"] == 3 and a["rows"] == 3          # three distinct lessons, filed once each
    assert a["unresolved"] == 3                    # the ledger's own claim is not the record
    assert [r["id"] for r in a["recent"]] == ["L-5", "L-2"]          # newest first, bounded
    assert a["recent"][0]["route"] == "respawn" and a["recent"][1]["resolved"] is False
    assert out["causes"] == {"data_revision": 3, "intake_mismatch": 1}
    assert "keyed by strategy id" in out["note"]


def test_absent_ledger_omits_the_key(tmp_path):
    assert e._lessons(str(tmp_path)) is None


def test_lessons_on_the_live_emit_with_declared_sources():
    """F21 (2026-09-22): the key gained `rows` and `resolved`, and the declared
    sources gained the resolution store. The exact key set is kept exact - it is
    the pin that catches a field added without being thought about - and the
    source list is checked because a key that reads a file and does not declare
    it is a key nobody can audit."""
    assert "lessons" in e.SLICE
    assert e.SECTION_SOURCES["lessons"] == ["data/forward/lessons.jsonl",
                                            "data/forward/lesson_resolutions.jsonl"]
    obj = e.build_l(now=T0)
    assert obj is not None and "lessons" in obj
    ls = obj["lessons"]
    assert set(ls) == {"count", "rows", "resolved", "strategies", "causes", "window", "note"}
    assert ls["rows"] >= ls["count"], "a lesson may be filed many times; it is never filed less than once"
    for sid, v in ls["strategies"].items():
        assert v["n"] >= 1 and len(v["recent"]) <= 5 and all(len(r["statement"]) <= 200 for r in v["recent"])
        assert v["rows"] >= v["n"] and v["unresolved"] <= v["n"]
        assert len({r["id"] for r in v["recent"]}) == len(v["recent"]), "recent is one row per lesson"
