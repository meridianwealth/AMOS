"""F211 / CL-780 (b), B4: a stalled cross-asset panel is judged by the ADOPTED
ALIVE pass, and the shadow pass leaves it alone.

Before this build the panel was graded only by HC.store_liveness, which the
detector gate refuses (SHADOW, never raised), so a panel that stopped
advancing under a live loop alarmed nowhere
(research/R-CL780-regime-stall-ungraded.md section 14.3). B4 lists it in
`store_liveness.ADOPTED_STORES`; `run_health_checker.alive_step` judges it,
and `_wired` keeps the shadow pass off it. The scored gate is
scripts/mc_cl780_2_panel_alarm.py (pre-registered at ef9213bd); these nodes
pin its plants and twins in the suite.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_cl780_2_panel_alarm as G  # noqa: E402
from adaptive_apex.health import store_liveness as SL  # noqa: E402


def test_the_panel_is_an_adopted_store_at_component_19():
    assert SL.ADOPTED_STORES[G.PANEL] == (19, "Regime detection")
    assert SL.STAGE_PREFIX + G.PANEL in SL._wired(".")


@pytest.mark.parametrize("seed", [7802, 20261203])
def test_plant_a_stalled_panel_goes_amber_on_the_adopted_pass_and_escalates(seed, tmp_path):
    r = G.q1_q3(seed, str(tmp_path))
    looks = r["plant"]["looks"]
    assert all(l["component"] == 19 for l in looks)
    assert r["first_amber"] is not None
    assert r["first_amber"] <= r["first_past_deadline"] + 1
    assert all(l["outcome"] == "GREEN" for l in looks if l["day"] < r["first_amber"])
    assert r["Q3"] == "CAUGHT"


@pytest.mark.parametrize("seed", [7802, 20261203])
def test_twin_a_panel_written_before_each_look_stays_green_and_never_escalates(seed, tmp_path):
    r = G.q1_q3(seed, str(tmp_path))
    assert [l["outcome"] for l in r["twin"]["looks"]] == ["GREEN"] * 10
    assert r["twin"]["escalated_days"] == []


def test_plant_the_shadow_pass_does_not_name_the_adopted_panel(tmp_path):
    assert G.q2(str(tmp_path))["panel_named"] is False


def test_twin_the_shadow_pass_still_names_an_unadopted_stale_store(tmp_path):
    assert G.q2(str(tmp_path))["other_named"] is True


def test_the_panels_own_history_raises_no_false_amber(tmp_path):
    r = G.q4(str(tmp_path))
    assert r["n"] == 17 and r["unjudged"] == 0 and r["ambers"] == []


def test_a_four_day_holiday_look_reads_green(tmp_path):
    assert G.q5(str(tmp_path))["outcome"] == "GREEN"


def test_the_loop_ledgers_are_judged_exactly_as_before(tmp_path):
    assert G.q6(str(tmp_path))["Q6"] == "IDENTICAL"
