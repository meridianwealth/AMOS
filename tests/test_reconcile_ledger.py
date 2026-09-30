"""The live drift meter: one row per pass, a mismatch aged from its first row."""
from __future__ import annotations

import ast
import pathlib

import pytest

from adaptive_apex.runtime import reconcile_ledger as rl
from adaptive_apex.runtime.reconciler import PerIdentityReconciler

REPO = pathlib.Path(__file__).resolve().parents[1]


def _report(venue_qty, local_qty):
    return PerIdentityReconciler().reconcile(
        venue_positions=[{"symbol": "BTC-USD", "quantity": venue_qty}] if venue_qty else [],
        local_positions=[{"symbol": "BTC-USD", "quantity": local_qty}] if local_qty else [],
        venue_orders=[], local_orders=[])


def test_a_clean_pass_writes_a_clean_row(tmp_path):
    p = tmp_path / "r.jsonl"
    row = rl.record(p, _report(1.0, 1.0), as_of="2026-09-30T10:00:00Z", source="test")
    assert row["asked"] and row["clean"] and row["mismatches"] == []
    # the cash leg was not observed: named on the row, not drift, not clean
    assert row["unobserved"] == ["cash"]
    assert rl.read_rows(p) == [row]


def test_a_mismatch_is_recorded_by_identity_with_its_detail(tmp_path):
    p = tmp_path / "r.jsonl"
    row = rl.record(p, _report(1.0, 0.0), as_of="2026-09-30T10:00:00Z", source="test")
    assert row["clean"] is False
    assert row["mismatches"][0]["identity"] == "BTC-USD"
    assert row["mismatches"][0]["kind"] == "MISSING_LOCALLY"


def test_a_pass_that_could_not_ask_the_venue_is_never_clean(tmp_path):
    p = tmp_path / "r.jsonl"
    row = rl.record(p, {"status": "RECONCILE_FAILED", "reason": "timeout"},
                    as_of="2026-09-30T10:00:00Z", source="test")
    assert row["asked"] is False and row["clean"] is None


def test_as_of_is_required():
    with pytest.raises(ValueError):
        rl.make_row(_report(1.0, 1.0), as_of="", source="test")


def test_persisted_since_is_the_first_row_of_the_unbroken_run(tmp_path):
    p = tmp_path / "r.jsonl"
    rl.record(p, _report(1.0, 1.0), as_of="t1", source="test")
    rl.record(p, _report(1.0, 0.0), as_of="t2", source="test")
    rl.record(p, _report(1.0, 0.0), as_of="t3", source="test")
    s = rl.drift_summary(rl.read_rows(p))
    assert s["clean_now"] is False
    assert s["open"]["BTC-USD"]["persisted_since"] == "t2"
    assert s["asked_passes"] == 3


def test_a_mismatch_that_clears_and_returns_starts_a_new_run(tmp_path):
    p = tmp_path / "r.jsonl"
    rl.record(p, _report(1.0, 0.0), as_of="t1", source="test")
    rl.record(p, _report(1.0, 1.0), as_of="t2", source="test")
    rl.record(p, _report(1.0, 0.0), as_of="t3", source="test")
    s = rl.drift_summary(rl.read_rows(p))
    assert s["open"]["BTC-USD"]["persisted_since"] == "t3"


def test_a_failed_pass_neither_clears_nor_extends_a_run(tmp_path):
    p = tmp_path / "r.jsonl"
    rl.record(p, _report(1.0, 0.0), as_of="t1", source="test")
    rl.record(p, {"status": "RECONCILE_FAILED", "reason": "x"}, as_of="t2", source="test")
    s = rl.drift_summary(rl.read_rows(p))
    assert s["open"]["BTC-USD"]["persisted_since"] == "t1"
    assert s["newest_as_of"] == "t1"


def test_the_count_reconcilers_report_is_folded_into_the_same_shape(tmp_path):
    p = tmp_path / "r.jsonl"
    row = rl.record(p, {"venue_position_count": 1, "local_position_count": 0,
                        "venue_order_count": 0, "local_order_count": 0,
                        "position_mismatch": True, "order_mismatch": False},
                    as_of="t1", source="test")
    assert row["mismatches"] == [{"kind": "COUNT_MISMATCH", "identity": "positions",
                                  "detail": "venue 1 vs local 0"}]


def test_the_summary_line_says_unmeasured_when_nothing_has_asked(tmp_path):
    assert "UNMEASURED" in rl.summary_line(tmp_path / "absent.jsonl")


def test_the_summary_line_names_open_mismatches(tmp_path):
    p = tmp_path / "r.jsonl"
    rl.record(p, _report(1.0, 0.0), as_of="t1", source="test")
    line = rl.summary_line(p)
    assert "1 OPEN" in line and "BTC-USD MISSING_LOCALLY since t1" in line
    assert "unchecked: cash" in line


def test_the_module_reads_no_clock():
    src = (REPO / "adaptive_apex" / "runtime" / "reconcile_ledger.py").read_text(encoding="utf-8")
    calls = {ast.unparse(n.func) for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)}
    assert not (calls & {"time.time", "datetime.now", "datetime.utcnow"})


def test_the_two_runners_record_every_reconciliation():
    for name in ("run_live_bot.py", "run_live_loop.py"):
        src = (REPO / "adaptive_apex" / name).read_text(encoding="utf-8")
        assert "reconcile_ledger" in src, name
        assert ".reconcile()" in src, name
