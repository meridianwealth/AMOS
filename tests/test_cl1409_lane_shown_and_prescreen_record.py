"""F327 / CL-1409, two of its three parts: a PARK is shown on the targeting
table with its reason (P-R29 / C-G12), and the P-R36 pre-screener's record
says "cannot screen", not "queue drained", when screen-on-touch has already
verdicted every snapshot node (C-G5).

THE DEFECT (measured 2026-12-10, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5): `emission.run_tick` dropped a parked patch's rows with
`continue` and nothing on the table showed the park; and with every snapshot
node routed before the pre-screen pass, `pre_screen_tick` returned
"queue drained" with 0 screened, which reads as nothing to screen.

PLANTS (RED on the shipped code) are the `test_plant_*` functions; their
GREEN twins (same path, healthy) are the `test_twin_*` functions.
"""

from __future__ import annotations

import datetime as _dt

import pytest

from adaptive_apex.prospecting.emission import run_tick
from adaptive_apex.prospecting.fabric_ledger import (
    FabricEntry,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.pre_screener import pre_screen_tick
from adaptive_apex.prospecting.screening_gate import (
    ScreeningBuckets,
    ScreenOnTouchGate,
)
from adaptive_apex.prospecting.targeting_table import (
    TargetingTable,
    TargetingTableMisuse,
    load as load_table,
)
from adaptive_apex.prospecting.universe_graph import (
    InstrumentNode,
    UniverseSnapshot,
)

ON = "2026-09-01"
NODES = (("AAPL.US", "equity/US/tech"), ("MSFT.US", "equity/US/tech"),
         ("JPM.US", "equity/US/financials"))


class _Verdict:
    bucket, basis, screened_on = "approved", "planted", ON


class _Gate(ScreenOnTouchGate):
    """Every node approved, and the verdict cached like the real gate's."""

    def __init__(self):
        super().__init__(ScreeningBuckets(), {})
        self.seen = set()

    def route(self, instrument, venue, asset_class, *, on):  # noqa: D401
        self.seen.add((instrument, venue))
        return _Verdict()


class _Buckets:
    def __init__(self, gate):
        self.gate = gate

    def get(self, instrument, venue):
        return "approved" if (instrument, venue) in self.gate.seen else None


def _snapshot():
    return UniverseSnapshot(version="u-plant", taken_on=ON, all_nodes=tuple(
        InstrumentNode(instrument=i, venue="eodhd", asset_class="equity",
                       market=p.split("/")[1], segment=p.split("/")[2])
        for i, p in NODES))


def _series(step=0.004):
    e = _dt.date.fromisoformat(ON)
    out, price = [], 100.0
    for i in range(300):
        price *= (1.0 + step) if i % 2 else (1.0 - step)
        out.append(((e - _dt.timedelta(days=299 - i)).isoformat(), price))
    return out


def _lane(ledger, event, patch, reason="planted one-line reason"):
    ledger.append(FabricEntry(
        entry_id=f"lane-{event.value}-{patch}", event=event,
        recorded_on=ON, occurred_at=ON, patch_id=patch, reason=reason))


def _tick(tmp_path, gate=None):
    ledger = FabricLedger(tmp_path / "ledger.jsonl")
    run_tick(snapshot=_snapshot(), gate=gate or _Gate(), ledger=ledger,
             provider=lambda node: _series(), on=ON,
             table_path=tmp_path / "table.json", top_n=10)
    return load_table(tmp_path / "table.json")


# ---- P-R29: a PARK is shown, not dropped silently -----------------------

def test_plant_a_parked_patch_is_shown_on_the_table_with_its_reason(tmp_path):
    """RED on HEAD: the parked patch's rows vanished and nothing showed it."""
    _lane(FabricLedger(tmp_path / "ledger.jsonl"), FabricEvent.PARK,
          "equity/US/tech", "parked: planted")
    t = _tick(tmp_path)
    assert {r.instrument for r in t.rows} == {"JPM.US"}   # still leaves rows
    lane = {m["patch_id"]: m for m in t.manual_lane}
    assert lane["equity/US/tech"]["event"] == "PARK"
    assert lane["equity/US/tech"]["reason"] == "parked: planted"
    assert lane["equity/US/tech"]["instruments_held_out"] == 2


def test_twin_a_pin_ranks_first_and_is_also_shown(tmp_path):
    _lane(FabricLedger(tmp_path / "ledger.jsonl"), FabricEvent.PIN,
          "equity/US/financials", "pinned: planted")
    t = _tick(tmp_path)
    assert t.rows[0].instrument == "JPM.US" and t.rows[0].pinned
    assert [m["event"] for m in t.manual_lane] == ["PIN"]
    assert t.manual_lane[0]["instruments_held_out"] == 0


def test_twin_no_lane_entries_means_an_empty_block(tmp_path):
    t = _tick(tmp_path)
    assert t.manual_lane == () and len(t.rows) == 3


def test_twin_a_lane_entry_without_a_reason_is_refused():
    with pytest.raises(TargetingTableMisuse):
        TargetingTable(generated_on=ON, ledger_ref="x", manual_lane=(
            {"patch_id": "p", "event": "PARK", "reason": " "},))


# ---- P-R36: the record says cannot screen --------------------------------

class _Gov:
    dual_prices: dict = {}


def _prescreen(tmp_path, gate):
    return pre_screen_tick(
        snapshot=_snapshot(), gate=gate, governor=_Gov(), spend_so_far={},
        ledger=FabricLedger(tmp_path / "pre.jsonl"), on=ON, tick_id="t1")


def test_plant_an_empty_queue_after_touch_reads_cannot_screen(tmp_path):
    """RED on HEAD: 0 screened was reported as 'queue drained'."""
    gate = _Gate()
    gate.buckets = _Buckets(gate)
    for i, _ in NODES:
        gate.route(i, "eodhd", "equity", on=ON)          # the tick's touch
    out = _prescreen(tmp_path, gate)
    assert out["screened"] == 0
    assert out["stopped_because"].startswith("cannot screen")
    assert "3 snapshot nodes" in out["stopped_because"]


def test_twin_untouched_nodes_are_screened_and_the_queue_drains(tmp_path):
    gate = _Gate()
    gate.buckets = _Buckets(gate)
    gate.route("AAPL.US", "eodhd", "equity", on=ON)
    out = _prescreen(tmp_path, gate)
    assert out["screened"] == 2 and out["stopped_because"] == "queue drained"
