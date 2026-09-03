"""The fabric decision ledger's refusals — stage 0 of the prospecting build.

Pins P-R10 (written at decision time), R1 (EV basis never blank), P-R29
(pin/park carries its reason), Q4's ruling (per-stage timestamps, hand-off
joins by strategy id), and the append-only property.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
    FabricLedger,
    FabricLedgerMisuse,
    MEASURED_FIELDS,
    STAGES,
)

FULL_COST = {k: 0.0 for k in BUDGET_TYPES}


def _look(entry_id="look-1", stage="sentinel", **over):
    kwargs = dict(
        entry_id=entry_id,
        event=FabricEvent.LOOK,
        recorded_on="2026-09-01",
        occurred_at="2026-09-01T00:00:00Z",
        patch_id="crypto/BTC-USD",
        stage=stage,
        cost_vector=dict(FULL_COST),
        findings="flat",
    )
    kwargs.update(over)
    return FabricEntry(**kwargs)


def test_round_trip_carries_every_field(tmp_path):
    path = tmp_path / "fabric.jsonl"
    ledger = FabricLedger(path)
    ledger.append(_look())
    rows = FabricLedger.read_all(path)
    assert len(rows) == 1
    for f in MEASURED_FIELDS:
        assert hasattr(rows[0], f)
    assert rows[0].cost_vector == FULL_COST


def test_a_look_without_a_cost_vector_is_refused():
    with pytest.raises(FabricLedgerMisuse, match="cost_vector"):
        _look(cost_vector=None)


def test_a_cost_vector_missing_a_budget_type_reads_as_zero_and_is_refused():
    short = {k: 0.0 for k in BUDGET_TYPES if k != "tokens"}
    with pytest.raises(FabricLedgerMisuse, match="seven ruled budget types"):
        _look(cost_vector=short)


def test_a_look_must_name_a_ruled_stage():
    assert set(STAGES) == {"sentinel", "L1", "L2", "L3", "hand_off"}
    with pytest.raises(FabricLedgerMisuse, match="stage"):
        _look(stage="L9")


def test_a_hand_off_look_without_a_strategy_id_breaks_the_q4_join():
    with pytest.raises(FabricLedgerMisuse, match="strategy_id"):
        _look(stage="hand_off", strategy_id=None)
    _look(stage="hand_off", strategy_id="STRAT-001")  # with the id: accepted


def test_a_focus_decision_without_decision_time_ev_or_basis_is_refused():
    for ev, basis in ((None, "some basis"), (1.5, ""), (1.5, "   ")):
        with pytest.raises(FabricLedgerMisuse, match="FOCUS_DECISION"):
            FabricEntry(
                entry_id="fd-1",
                event=FabricEvent.FOCUS_DECISION,
                recorded_on="2026-09-01",
                occurred_at="2026-09-01T00:00:00Z",
                patch_id="crypto/BTC-USD",
                expected_value=ev,
                ev_basis=basis,
            )


def test_a_shadow_promotion_names_the_displaced_patch():
    with pytest.raises(FabricLedgerMisuse, match="displaced"):
        FabricEntry(
            entry_id="sp-1",
            event=FabricEvent.SHADOW_PROMOTION,
            recorded_on="2026-09-01",
            occurred_at="2026-09-01T00:00:00Z",
            patch_id="fx/EURUSD",
        )


def test_pin_and_park_require_their_reason():
    for event in (FabricEvent.PIN, FabricEvent.PARK):
        with pytest.raises(FabricLedgerMisuse, match="reason"):
            FabricEntry(
                entry_id="p-1",
                event=event,
                recorded_on="2026-09-01",
                occurred_at="2026-09-01T00:00:00Z",
                patch_id="crypto/BTC-USD",
            )


def test_the_ledger_is_append_only_and_ids_never_repeat(tmp_path):
    path = tmp_path / "fabric.jsonl"
    ledger = FabricLedger(path)
    ledger.append(_look("look-1"))
    first_line = path.read_text(encoding="utf-8").splitlines()[0]
    ledger.append(_look("look-2"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and lines[0] == first_line
    with pytest.raises(FabricLedgerMisuse, match="already in the ledger"):
        ledger.append(_look("look-1"))
    # A fresh instance over the same file still refuses the repeat.
    with pytest.raises(FabricLedgerMisuse, match="already in the ledger"):
        FabricLedger(path).append(_look("look-2"))


def test_a_corrupt_row_refuses_the_whole_file(tmp_path):
    path = tmp_path / "fabric.jsonl"
    FabricLedger(path).append(_look())
    with path.open("a", encoding="utf-8") as fh:
        fh.write('{"entry_id": "bad", "event": "LOOK"}\n')
    with pytest.raises(FabricLedgerMisuse):
        FabricLedger.read_all(path)


def test_no_clock_is_read_anywhere_in_the_prospecting_package():
    pkg = Path(__file__).resolve().parents[1] / "adaptive_apex" / "prospecting"
    pattern = re.compile(r"datetime\.now|date\.today|time\.time\(|utcnow")
    for py in pkg.rglob("*.py"):
        assert not pattern.search(py.read_text(encoding="utf-8")), (
            f"{py.name} reads the wall clock — the standing determinism rule "
            "forbids it inside a decision path"
        )


def test_the_fabric_never_touches_the_scorecard():
    """Write authority: the fabric owns the targeting table and its own
    ledger, and never writes the scorecard (placement ruling, verbatim).
    Prose may state the rule; the pin is on the write surfaces — the
    regenerating script, the workbook file, and the writer library."""
    pkg = Path(__file__).resolve().parents[1] / "adaptive_apex" / "prospecting"
    pattern = re.compile(r"regenerate_scorecard|scorecard\.(xlsx|py)|openpyxl")
    for py in pkg.rglob("*.py"):
        for i, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            assert not pattern.search(line), f"{py.name}:{i} touches a scorecard write surface"
