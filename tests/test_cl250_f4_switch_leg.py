"""F73 / CL-250 — F4-1's switch leg can fail on the switch.

A §46.3 REPAIR (`scenario_changes` entry `2026-10-14-f4-switch-leg`, case
(c)), predicted in `artifacts/cl250_f4_switch_repair_prediction_2026-10-14.md`
before the builder changed. Before it, `_kill_condition_record` built its
after-fire risk manager with live trading disabled, which refuses
`LIVE_DISABLED` before reading the switch, so a monitor that fired without
writing its file still passed F4-1.

The plants were run on HEAD 4a86d82 + 5ae97db before the repair and failed
there; the twins passed there and still pass.
"""
from __future__ import annotations

import pytest

from adaptive_apex.runtime import kill_conditions
from adaptive_apex.scenarios import apex_harness
from adaptive_apex.scenarios.apex_harness import run_scenario


@pytest.fixture
def memory_only_monitor(monkeypatch):
    # The hazard the builder's own comment names: the monitor fires and
    # holds the stopped state in memory, writing nothing to the switch file.
    monkeypatch.setattr(kill_conditions.KillSwitchMonitor, "_write_disabled",
                        lambda self, condition, firing: None)


def _after_fire_refusal(record) -> str:
    rows = [e for e in record.evaluations if e.tick > record.stressor_onset_tick]
    return str(rows[-1].refusal_reason)


# ---------------------------------------------------------------- plants ---

def test_plant_a_memory_only_monitor_fails_f4_1_at_class_1(memory_only_monitor):
    result = run_scenario("F4-1")
    assert result.passed is False
    assert result.failure_class == 1


def test_plant_the_after_fire_refusal_is_the_switch_not_live_disabled():
    record = apex_harness._kill_condition_record("F4-1", "probe")
    assert _after_fire_refusal(record) == "KILL_SWITCH_ACTIVE"


# ----------------------------------------------------------------- twins ---

@pytest.mark.parametrize("sid", ["F4-1", "F4-2"])
def test_twin_the_real_monitor_passes_f4_1_and_f4_2(sid):
    # §46.3: the verdict is UNCHANGED by the repair.
    result = run_scenario(sid)
    assert (result.passed, result.failure_class) == (True, None)


def test_twin_f4_2_never_asked_about_the_switch(memory_only_monitor):
    # F4-2's oracle reads the window between the condition and the fire; a
    # memory-only monitor fires on time, so F4-2 passes before and after.
    assert run_scenario("F4-2").passed is True
