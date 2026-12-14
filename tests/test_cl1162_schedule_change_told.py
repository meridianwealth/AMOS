"""CL-1162 (F74): a registry schedule change is TOLD when an admitted tester
strategy's verdict stands on the superseded schedule (R-CL1162-1, PROVISIONAL).

Plants are RED on HEAD before the build (the functions do not exist); twins are
GREEN after it. Research: `research/R-CL1162-fee-change-rejudge.md`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from adaptive_apex.execution.cost_registry import CostRegistry, kraken_btc_usd_spot_taker


def _registry(recorded_v2):
    base = kraken_btc_usd_spot_taker()
    v1 = replace(base, schedule_id="T", instrument_id="TESTED.US", version="1",
                 effective_from=date(2026, 3, 1), effective_to=date(2026, 4, 1),
                 recorded_at=date(2026, 3, 1))
    v2 = replace(v1, version="2", effective_from=date(2026, 4, 1), effective_to=None,
                 recorded_at=recorded_v2)
    reg = CostRegistry()
    reg.register(v1)
    reg.register(v2)
    return reg


def _rule(reg, day, tester, passes):
    from adaptive_apex.alerts import rules
    orig = rules._fee_change_rows
    rules._fee_change_rows = lambda root: (tester, passes, [])
    try:
        return rules.fee_schedule_change("unused", day=day, registry=reg)
    finally:
        rules._fee_change_rows = orig


TESTER = [{"strategy_id": "S-T", "instrument": "TESTED.US", "verified_on": "2026-03-10"}]


def test_plant_a_landed_change_with_an_admitted_strategy_is_one_p1():
    from adaptive_apex.alerts import rules
    cands, _ = _rule(_registry(date(2026, 4, 1)), "2026-04-01", TESTER, [])
    assert len(cands) == 1
    c = cands[0]
    assert c.tier == rules.P1
    assert c.key == "fee_schedule:TESTED.US:kraken:retail_spot:2"
    assert any("S-T" in line for line in c.lines)
    assert "LANDED" in c.lines[0]


def test_twin_the_same_change_with_no_tester_row_is_not_paged():
    cands, diags = _rule(_registry(date(2026, 4, 1)), "2026-04-01", [],
                         [{"strategy_id": "S-P", "instrument": "TESTED.US",
                           "run_on": "2026-03-10"}])
    assert cands == []
    assert any("S-P" in d for d in diags), "a creation-only change is recorded"


def test_plant_a_restated_change_is_found_and_named_restated():
    from adaptive_apex.runtime.fee_change import KIND_RESTATED, schedule_changes
    reg = _registry(date(2026, 4, 3))              # recorded two days after it took effect
    [n] = schedule_changes(reg, on=date(2026, 4, 3), lookback_days=14)
    assert n.kind == KIND_RESTATED
    assert n.stood_until == date(2026, 4, 3)


def test_twin_a_keys_first_version_is_never_a_change():
    from adaptive_apex.runtime.fee_change import schedule_changes
    reg = _registry(date(2026, 4, 1))
    assert schedule_changes(reg, on=date(2026, 3, 1), lookback_days=14) == []


def test_twin_outside_the_window_nothing_is_told():
    cands, _ = _rule(_registry(date(2026, 4, 1)), "2026-04-15", TESTER, [])
    assert cands == [], "14 days after recording, the window has closed"
    cands, _ = _rule(_registry(date(2026, 4, 1)), "2026-04-14", TESTER, [])
    assert len(cands) == 1


def test_twin_the_shipped_registry_pages_nothing_on_the_build_day():
    """No deploy flood: the newest of the 11 real changes was recorded 2026-10-19."""
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.runtime.fee_change import schedule_changes
    assert schedule_changes(build_default_registry(), on=date(2026, 12, 11),
                            lookback_days=14) == []


def test_plant_evaluate_carries_the_rule():
    import inspect
    from adaptive_apex.alerts import rules
    assert "fee_schedule_change(" in inspect.getsource(rules.evaluate)


# ---- F74 S1 (cl395 void reach): the rule's tester rows come through the void
# list (forward_registry), never the registry file directly. Plant RED on
# 0d140b5d: a voided id was read as a standing verdict and paged.

def _void_root(tmp_path, void_ids):
    import json
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "config").mkdir()
    rows = [{"strategy_id": s, "instrument": "TESTED.US", "verified_on": "2026-03-10"}
            for s in ("S-VOID", "S-LIVE")]
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (tmp_path / "config" / "void_evidence.yaml").write_text(
        "voided:\n  - ruling: test ruling\n    ruled_on: 2026-03-20\n"
        "    strategy_ids: [" + ", ".join(void_ids) + "]\n", encoding="utf-8")
    return str(tmp_path)


def test_plant_a_voided_strategy_is_not_a_standing_verdict(tmp_path):
    from adaptive_apex.alerts import rules
    root = _void_root(tmp_path, ["S-VOID"])
    tester, _, diags = rules._fee_change_rows(root)
    assert [r["strategy_id"] for r in tester] == ["S-LIVE"]
    assert any("S-VOID" in d for d in diags), "a void id left out is named"


def test_plant_only_a_voided_strategy_on_the_old_schedule_pages_nothing(tmp_path):
    from adaptive_apex.alerts import rules
    root = _void_root(tmp_path, ["S-VOID", "S-LIVE"])
    cands, diags = rules.fee_schedule_change(
        root, day="2026-04-01", registry=_registry(date(2026, 4, 1)))
    assert cands == []
    assert any("S-VOID" in d for d in diags)


def test_twin_a_live_strategy_read_through_the_void_list_still_pages(tmp_path):
    from adaptive_apex.alerts import rules
    root = _void_root(tmp_path, ["S-VOID"])
    cands, _ = rules.fee_schedule_change(
        root, day="2026-04-01", registry=_registry(date(2026, 4, 1)))
    assert len(cands) == 1 and any("S-LIVE" in l for l in cands[0].lines)
    assert not any("S-VOID" in l for l in cands[0].lines)
