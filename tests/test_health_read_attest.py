"""I09 HC-READ-ATTEST — a capped read is attested on the receipt; whole-
population checks stream; latest-row readers read the tail. Planted on a
temporary estate.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

from adaptive_apex.health.monitors import MonitorContext, read_attestation, run_all
from adaptive_apex.health.read_attest import QUESTION_ID, read_attest_receipt

REPO = Path(__file__).resolve().parents[1]


def _store(root: Path, rel: str, rows):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _ctx(root: Path) -> MonitorContext:
    (root / "data" / "health").mkdir(parents=True, exist_ok=True)
    return MonitorContext(run_on="2026-10-03", now=1.8e9, root=str(root),
                          health_root=str(root / "data" / "health"), read_only=True)


def test_a_head_read_over_the_cap_is_truncated_and_the_tail_is_the_newest(tmp_path):
    _store(tmp_path, "data/x.jsonl", [{"i": i} for i in range(10)])
    ctx = _ctx(tmp_path)
    head = ctx.jsonl("data/x.jsonl", limit=4)
    assert [r["i"] for r in head] == [0, 1, 2, 3] and ctx.truncated("data/x.jsonl")
    tail = ctx.jsonl("data/x.jsonl", limit=4, tail=True)
    assert [r["i"] for r in tail] == [6, 7, 8, 9]
    assert ctx.attest("data/x.jsonl") == "x.jsonl 4 of 10 rows (tail, TRUNCATED)"
    att = read_attestation(ctx)
    assert att["data/x.jsonl"]["available"] == 10 and att["data/x.jsonl"]["truncated"]


def test_rows_where_streams_the_whole_store_past_the_cap(tmp_path):
    rows = [{"event": "LOOK" if i % 2 else "OTHER", "i": i} for i in range(30)]
    _store(tmp_path, "data/y.jsonl", rows)
    ctx = _ctx(tmp_path)
    assert ctx.jsonl("data/y.jsonl", limit=5) is not None
    looks = ctx.rows_where("data/y.jsonl", lambda r: r.get("event") == "LOOK", "LOOK")
    assert len(looks) == 15 and looks[-1]["i"] == 29        # past the cap
    assert ctx.rows_where("data/none.jsonl", lambda r: True, "all") is None


def test_the_receipt_is_amber_on_a_head_truncated_read_and_green_otherwise(tmp_path):
    _store(tmp_path, "data/x.jsonl", [{"i": i} for i in range(10)])
    ctx = _ctx(tmp_path)
    ctx.jsonl("data/x.jsonl", limit=4)
    r = read_attest_receipt("2026-10-03", read_attestation(ctx))
    assert r.outcome == "AMBER" and r.question_id == QUESTION_ID
    assert "OLDEST rows" in r.detail and "x.jsonl 4 of 10 (head, TRUNCATED)" in r.detail
    ctx2 = _ctx(tmp_path / "b")
    _store(tmp_path / "b", "data/x.jsonl", [{"i": i} for i in range(3)])
    ctx2.jsonl("data/x.jsonl", limit=4)
    assert read_attest_receipt("2026-10-03", read_attestation(ctx2)).outcome == "GREEN"
    assert read_attest_receipt("2026-10-03", {}).outcome == "SKIPPED"


def test_the_whole_population_checks_see_a_fault_past_the_cap(tmp_path):
    """A back-dated entry as row 25,000 of the fabric ledger: the capped
    head read (20,000) cannot see it; the streamed check does."""
    rows = [{"event": "LOOK", "entry_id": f"e{i}", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01", "findings": "quality ok", "cost_vector": {"a": 1}}
            for i in range(25001)]
    rows[25000]["recorded_on"] = "2026-08-01"            # back-dated, past the cap
    _store(tmp_path, "data/prospecting/fabric_ledger.jsonl", rows)
    from adaptive_apex.health import monitors as m
    ctx = _ctx(tmp_path)
    outcome, detail, _ = m.c16(ctx)
    assert outcome == "RED" and "1 BACK-DATED" in detail
    assert not ctx.truncated("data/prospecting/fabric_ledger.jsonl")


def test_every_monitor_that_read_through_the_cap_says_so_on_its_receipt(tmp_path):
    _store(tmp_path, "data/tester/loop_progress.jsonl", [{"i": i} for i in range(3)])
    ctx = _ctx(tmp_path)
    results = run_all(ctx)
    stamped = [r for r in results if "read:" in r.inputs_note]
    assert stamped, "no monitor attested a capped read"
    assert all("loop_progress.jsonl 3 of 3 rows (tail)" in r.inputs_note
               for r in stamped if "loop_progress" in r.inputs_note)


def test_the_nightly_asks_the_question():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    names = [getattr(n.func, "id", "") for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)]
    assert names.count("read_attest_receipt") == 1 and names.count("read_attestation") == 1


def test_no_g_lens_wiring_over_the_fabric_ledger_reads_it_head_capped(tmp_path):
    """2026-10-04: the first nightly after I09 still said `fabric_ledger.jsonl
    20,000 of 54,140 (head, TRUNCATED)` — wiring 16's G-lens rows extractor
    was the one capped reader the sweep missed. Every wiring over the ledger
    must stream: after each extractor runs over a 25,001-row store, the
    store is not truncated."""
    rows = [{"event": "LOOK", "entry_id": f"e{i}", "occurred_at": "2026-09-01",
             "recorded_on": "2026-09-01", "findings": "quality ok", "cost_vector": {"a": 1}}
            for i in range(25001)]
    _store(tmp_path, "data/prospecting/fabric_ledger.jsonl", rows)
    from adaptive_apex.health import monitors as m
    for no, w in m.WIRINGS.items():
        if w.artifact != "data/prospecting/fabric_ledger.jsonl" or w.rows is None:
            continue
        ctx = _ctx(tmp_path)
        got = w.rows(ctx)
        assert got is not None, no
        assert not ctx.truncated("data/prospecting/fabric_ledger.jsonl"), \
            f"wiring {no} judges the fabric ledger over a head-capped read"
