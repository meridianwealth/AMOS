"""CL-236 (F22 third fold, 2026-10-16): lineage rows name their writer, and a
planted row is retracted by an append-only, hash-checked VOID.

Synthetic ledgers under tmp_path only; the live ledger is never written here.
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import sys

import pytest

from adaptive_apex.health.graphs import (LineageEvent, LineageRecorder,
                                         MeasuredDependencyGraph)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _void_tool():
    spec = importlib.util.spec_from_file_location(
        "f22_void_cl236", REPO / "tools" / "fold_pending" / "F22_void_cl236_lineage_rows.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ledger(tmp_path, rows):
    rec = LineageRecorder(root=str(tmp_path))
    with open(rec.path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return rec


def _row(tick, task="creation.loop", action="write", fact="kc4_pool"):
    return {"tick": tick, "task": task, "action": action, "fact_type": fact}


def test_a_recorded_row_names_the_script_and_process_that_wrote_it(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", [str(tmp_path / "mc_loop_stage_noop.py")])
    rec = LineageRecorder(root=str(tmp_path))
    rec.record_write(20261016, "creation.loop", "kc4_pool")
    row = json.loads(open(rec.path, encoding="utf-8").read())
    assert row["run"] == f"mc_loop_stage_noop.py:{os.getpid()}"
    assert rec.events() == [LineageEvent(20261016, "creation.loop", "write",
                                         "kc4_pool", row["run"])]


def test_legacy_rows_without_a_writer_still_read(tmp_path):
    rec = _ledger(tmp_path, [_row(1), _row(2, action="read")])
    assert [e.run for e in rec.events()] == ["", ""]


def test_a_void_drops_exactly_its_rows_and_keeps_them_on_disk(tmp_path):
    rec = _ledger(tmp_path, [_row(1), _row(9), _row(9), _row(2, task="tester.loop")])
    before = open(rec.path, "rb").read()
    assert rec.void([2, 3], rule="r", reason="planted", voided_on="2026-10-16")
    assert open(rec.path, "rb").read().startswith(before)       # append-only
    ev = rec.events()
    assert [e.tick for e in ev] == [1, 2] and rec.voided == 2 and rec.void_problems == []
    assert not rec.void([3, 2], rule="r", reason="again", voided_on="2026-10-16")


def test_a_void_whose_lines_changed_is_not_applied_and_says_so(tmp_path):
    rec = _ledger(tmp_path, [_row(1), _row(9)])
    rec.void([2], rule="r", reason="planted", voided_on="2026-10-16")
    raw = open(rec.path, encoding="utf-8").read().splitlines()
    raw[1] = json.dumps(_row(8), sort_keys=True)               # the voided line is rewritten
    open(rec.path, "w", encoding="utf-8").write("\n".join(raw) + "\n")
    assert [e.tick for e in rec.events()] == [1, 8]
    assert rec.voided == 0 and len(rec.void_problems) == 1


def test_a_void_needs_a_rule_a_reason_and_lines_inside_the_ledger(tmp_path):
    rec = _ledger(tmp_path, [_row(1)])
    with pytest.raises(ValueError):
        rec.void([1], rule="r", reason=" ", voided_on="d")
    with pytest.raises(ValueError):
        rec.void([1], rule="", reason="x", voided_on="d")
    with pytest.raises(ValueError):
        rec.void([5], rule="r", reason="x", voided_on="d")


def test_duplicate_rows_never_moved_the_graph_the_void_is_for_the_record(tmp_path):
    """Station 1's measurement, as a property: the graph is built from SETS,
    so the planted duplicates moved no edge, writer or reader. What they
    moved was the record — the raw event count the nightly prints."""
    base = [_row(1, task="a"), _row(2, task="b", action="read")]
    g1 = MeasuredDependencyGraph(LineageEvent(**r) for r in base)
    g2 = MeasuredDependencyGraph(LineageEvent(**r) for r in base + [base[0]] * 300)
    assert (g1.edges, g1.writers, g1.readers) == (g2.edges, g2.writers, g2.readers)


def test_the_cl236_rule_selects_the_harness_rows_and_spares_a_stale_dated_real_loop():
    tool = _void_tool()
    rows = ([_row(20260929)] * 10 + [_row(20260930)] * 10        # the real loop
            + [_row(20261001)] * 10
            + [_row(20260903, task="tester.loop")] * 5            # stale literal launch date: REAL
            + [_row(20261007, task="tester.loop")]
            + [_row(20260930)] * 20                               # the harness, after
            + [_row(20261002)] * 10)
    picked = tool.select(rows)
    assert picked == list(range(37, 57))
    assert all(rows[n - 1]["task"] == "creation.loop" for n in picked)
