"""F72 / CL-1017: the DEFERRED list prints each deferred row's occasion READING (R-CL1017-1, addendum 1549).

`adaptive_apex/governance/occasion_readers.py` (fca29cb8) reads whether a deferred row's occasion has come,
from the store that records it, and was called by nothing (addendum 1524, K03). Hussain ruled CL-1017
DEFERRED to the first measurable live or probe execution in the execution record (addendum 1549, "ys");
its wiring onto `tools/rulings_tickets.py`'s DEFERRED list is what this pins.

The watch reads the LIVE tree's store (`live_root`), never the tree the tool runs from: in a worktree the
store is absent by design (stores are out of git), so a code-root read would print NOT_YET there forever.

RED plants fail on the HEAD before the wiring; the GREEN twin is the occasion line the list always printed.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.runtime import execution_record as ER
from adaptive_apex.runtime.execution_quality import Execution, Quote

_TOOL = Path(__file__).resolve().parents[1] / "tools" / "rulings_tickets.py"

_CL1017 = {"id": "CL-1017", "open": True, "class": RL.DEFERRED,
           "occasion": "the first measurable live or probe execution in the execution record; then E2-4 is re-scored"}
_CL221 = {"id": "CL-221", "open": True, "class": RL.DEFERRED,
          "occasion": "the futures eligibility question, raised again once Stage 1 is exited"}


def _tool():
    spec = importlib.util.spec_from_file_location("rulings_tickets_cl1017", _TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(monkeypatch, capsys, rows, root):
    T = _tool()
    monkeypatch.setattr(T.RL, "deferred_watch", lambda *a, **k: list(rows))
    monkeypatch.setattr(T, "_occasion_root", lambda: root, raising=False)
    T._print_deferred()
    return capsys.readouterr().out


def _live_row(tmp_path, source="live"):
    ex = Execution(order_id="K-9", symbol="BTC-USD", venue="kraken", side="BUY", price=100.15, quantity=0.01,
                   ts="2026-12-04T10:00:00Z", quote=Quote(bid=100.0, ask=100.2, ts="2026-12-04T10:00:00Z"),
                   contemporaneous=True)
    ER.append_executions(ER.default_path(tmp_path), [ex], source=source, recorded_on="2026-12-04")


# ---- RED plants ----

def test_plant_a_deferred_row_with_a_reader_prints_not_yet_on_an_absent_store(monkeypatch, capsys, tmp_path):
    out = _run(monkeypatch, capsys, [_CL1017], tmp_path)
    assert "CL-1017 occasion NOT_YET" in out


def test_plant_the_first_live_execution_prints_arrived_with_its_day(monkeypatch, capsys, tmp_path):
    _live_row(tmp_path)
    out = _run(monkeypatch, capsys, [_CL1017], tmp_path)
    assert "CL-1017 occasion ARRIVED" in out and "2026-12-04" in out and "re-score E2-4" in out


def test_plant_a_history_row_is_not_the_occasion(monkeypatch, capsys, tmp_path):
    _live_row(tmp_path, source="history")
    out = _run(monkeypatch, capsys, [_CL1017], tmp_path)
    assert "CL-1017 occasion NOT_YET" in out and "ARRIVED" not in out


def test_plant_an_unreadable_store_is_said_not_read_as_not_yet(monkeypatch, capsys, tmp_path):
    ER.default_path(tmp_path).mkdir(parents=True)
    out = _run(monkeypatch, capsys, [_CL1017], tmp_path)
    assert "CL-1017 occasion UNREADABLE" in out and "NOT_YET" not in out


def test_plant_a_free_text_occasion_says_it_has_no_reader(monkeypatch, capsys, tmp_path):
    out = _run(monkeypatch, capsys, [_CL221], tmp_path)
    assert "CL-221 occasion NO_READER" in out


def test_plant_a_reader_on_a_row_that_is_not_deferred_is_said(monkeypatch, capsys, tmp_path):
    out = _run(monkeypatch, capsys, [_CL221], tmp_path)
    assert "CL-1017 occasion NOT_YET (reader registered; the row is not DEFERRED)" in out


def test_plant_a_live_root_that_cannot_be_resolved_is_said(monkeypatch, capsys):
    T = _tool()
    monkeypatch.setattr(T.RL, "deferred_watch", lambda *a, **k: [_CL1017])

    def _boom():
        raise ValueError("the stamp names no live_root")
    monkeypatch.setattr(T, "_occasion_root", _boom, raising=False)
    T._print_deferred()
    out = capsys.readouterr().out
    assert "CL-1017: " in out and "occasion readings could not be taken" in out and "live_root" in out


def test_plant_the_watch_reads_the_live_tree_not_the_code_root():
    T = _tool()
    from adaptive_apex.governance.live_root import live_root
    assert Path(T._occasion_root()) == Path(live_root(T.ROOT))


# ---- GREEN twin ----

def test_twin_each_deferred_row_still_prints_its_occasion_line(monkeypatch, capsys, tmp_path):
    T = _tool()
    monkeypatch.setattr(T.RL, "deferred_watch", lambda *a, **k: [_CL1017, _CL221])
    monkeypatch.setattr(T, "_occasion_root", lambda: tmp_path, raising=False)
    T._print_deferred()
    out = capsys.readouterr().out
    assert "rulings DEFERRED to an occasion (2)" in out
    assert f"  CL-1017: {_CL1017['occasion']}" in out
    assert f"  CL-221: {_CL221['occasion']}" in out
