"""F331 / CL-1412 — a hand_off row carries the stamp class it was handed
down with (PLANT: RED on the pre-build handoff.sync, GREEN after), so the
P-R40 boundary reads the class at hand-down and not today's table's."""

from __future__ import annotations

import json

from adaptive_apex.prospecting import handoff as ho
from adaptive_apex.prospecting import vindication_arms as va
from adaptive_apex.prospecting.fabric_ledger import FabricLedger
from adaptive_apex.research import trial_registry as tr

BASIS = "CL-1412 plant world, chosen a priori"
NL = chr(10)


def test_plant_hand_off_carries_its_stamp_class(tmp_path):
    pool = tmp_path / "pool.jsonl"
    pool.write_text(json.dumps(tr.Trial(
        trial_id="EP-S1", date="2026-11-02", trial_type=tr.TrialType.EPISODE,
        basis=BASIS, strategy_id="S1", instrument_bar_size="TAB.US 1d"
    ).as_row(tr.TrialEvent.REGISTERED)) + NL, encoding="utf-8")
    led = FabricLedger(tmp_path / "led.jsonl")
    ho.sync(ledger=led, on="2026-11-03", tick="t1", pool_path=pool,
            table_rows=[{"instrument": "TAB.US", "stamps": {
                "liquidity_tier": "tier2", "spread_tier": "wide"}}],
            snapshot_nodes=[{"instrument": "TAB.US", "patch_id": "equity/US/tech"}])
    (e,) = [x for x in FabricLedger.read_all(led.path) if x.stage == "hand_off"]
    assert va.class_at_handdown(e.findings) == "tier2|wide"
    assert "gate: " in e.findings
