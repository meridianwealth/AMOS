"""CL-1691 (F283, session A2): R's HARMS and below-expectation reads go to Hussain at once, as
R-CL1652-2 was RULED (ledger addendum 2048, "proposal accepted" on step 3's rule: "HARMS: no step, and
the read goes to Hussain at once"). The sweep writes R's tier state on its plan (`control_tier`); the
alert rule reads the NEWEST plan and raises one P1 per read.

Plants first: each test fails on the tree before the build, where no rule reads the plan's tier.
"""
from __future__ import annotations

import inspect
import json

from adaptive_apex.alerts import rules


def _root(tmp_path, *plans):
    d = tmp_path / "data" / "loop_state"
    d.mkdir(parents=True)
    with open(d / "bg_hunt_allocation.jsonl", "w", encoding="utf-8") as fh:
        for p in plans:
            fh.write(json.dumps(p) + "\n")
    return str(tmp_path)


def _plan(to_hussain, finds=12):
    return {"kind": "plan", "on": "2026-12-29",
            "control_tier": {"c": 0.35, "standing": {"finds": finds}, "to_hussain": to_hussain,
                             "weeks_read": ["2026-W50", "2026-W52"]}}


HARMS = [{"read": "HARMS", "finds": 12, "why": "the learned arm finds less often"}]


def test_red_plant_harms_on_the_newest_plan_pages_him(tmp_path):
    root = _root(tmp_path, _plan([]), _plan(HARMS))
    cands, diags = rules.learning_control_reads(root)
    assert [c.tier for c in cands] == [rules.P1] and "HARMS" in cands[0].title
    assert cands[0].key == "learning_control:HARMS:12" and diags == []


def test_green_twin_nothing_to_send(tmp_path):
    cands, diags = rules.learning_control_reads(_root(tmp_path, _plan(HARMS), _plan([])))
    assert cands == [] and diags == []


def test_a_plan_without_the_tier_or_no_store_says_so(tmp_path):
    cands, diags = rules.learning_control_reads(str(tmp_path))
    assert cands == [] and diags and "absent" in diags[0]


def test_evaluate_polls_it():
    assert "learning_control_reads(root)" in inspect.getsource(rules.evaluate)
