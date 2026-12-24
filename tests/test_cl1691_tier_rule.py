"""CL-1691 (F283, session A2): the weekly tier rule R for creation's no-learning control, as Hussain
RULED R-CL1652-2 in ledger addendum 2048 — R adopted, rho_min 1.25, fresh evidence for each tier step
(B), the judge-reach read reported only — and as the variant gate `scripts/mc_r_cl1652_2_restart.py`
simulated it (research/R-CL1652-2-weekly-tier-rule.md sections 6 and 7).

Plants first: each test fails on the tree before the build (d397bcaf), where `learning_control` has no
engine and no tier state, the sweep's share is the constant 0.35, and a learned row names no sweep.
"""
from __future__ import annotations

import importlib.util
import inspect
import pathlib
import sys

from adaptive_apex.health import learning_control as lc
from adaptive_apex.research import hunt_allocation as ha

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _gate():
    p = ROOT / "scripts" / "mc_r_cl1652_2_tier.py"
    spec = importlib.util.spec_from_file_location("mc_r_cl1652_2_tier_pin", p)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m          # inspect.getsource finds a class through its module
    spec.loader.exec_module(m)
    return m


def _sweep(day, tick, n_learned, n_control, *, finds_learned=0, finds_control=0, judged_learned=0,
           judged_control=0):
    """One sweep's tagged rows: the first `finds_*` looks of an arm are finds, the next `judged_*`
    reached the judge and failed, the rest stopped at the screen."""
    rows = []
    for arm, n, f, j in (("learned", n_learned, finds_learned, judged_learned),
                         ("control", n_control, finds_control, judged_control)):
        for i in range(n):
            out = ("judged: PASSED FINAL PASS" if i < f else
                   "judged: FAILED" if i < f + j else "screen: absent")
            tag = {"arm": arm, "c": 0.35, "tick": tick}
            rows.append({"cell": f"S{tick}{arm[0]}{i}.US|f|d", "outcome": out,
                         "t": f"{day}T01:00:00Z", "control": tag})
    return rows


STRONG = dict(finds_learned=20)       # 20 learned finds, none in the control: meets(1.25) on its own


def test_engine_moved_unchanged_from_the_simulated_gate():
    g = _gate()
    for name in ("find_factor", "EProcess", "next_tier"):
        assert inspect.getsource(getattr(lc, name)) == inspect.getsource(getattr(g, name)), name
    assert (lc.TIERS, lc.RHO_GRID, lc.ALPHA_SIDE, lc._TRACK) == (g.TIERS, g.RHO_GRID, g.ALPHA_SIDE,
                                                                 g._TRACK)
    assert lc.RHO_MIN == 1.25 and lc.TIERS[0] == ha.CONTROL_SHARE


def test_red_plant_a_step_needs_fresh_evidence():
    # W50 carries strong learned evidence; W51 has looks but no finds. Carried over (R-A), the same
    # evidence would step again in W51; ruled B steps once and restarts the step product.
    rows = _sweep("2026-12-08", 1, 650, 350, **STRONG) + _sweep("2026-12-15", 2, 800, 200)
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["c"] == 0.20 and [s["week"] for s in st["steps"]] == ["2026-W50"]
    assert st["step_product_finds"] == 0 and st["standing"]["finds"] == 20
    assert st["standing"]["works"] is True and st["to_hussain"] == []


def test_green_twin_no_finds_holds_the_start_tier():
    rows = _sweep("2026-12-08", 1, 650, 350) + _sweep("2026-12-15", 2, 650, 350)
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["c"] == 0.35 and st["steps"] == [] and st["standing"]["works"] is False


def test_the_current_week_is_not_read():
    rows = _sweep("2026-12-29", 1, 650, 350, **STRONG)
    assert lc.tier_state(rows, on="2026-12-30")["c"] == 0.35
    assert lc.tier_state(rows, on="2027-01-05")["c"] == 0.20


def test_steps_one_tier_a_week_and_never_below_the_floor():
    rows = []
    for k, day in enumerate(("2026-11-02", "2026-11-09", "2026-11-16", "2026-11-23", "2026-11-30")):
        rows += _sweep(day, k + 1, 650, 350, **STRONG)
    st = lc.tier_state(rows, on="2026-12-29")
    assert [s["week"] for s in st["steps"]] == ["2026-W45", "2026-W46", "2026-W47"]
    assert st["c"] == 0.05 == lc.TIERS[-1]


def test_harms_and_below_go_to_hussain_and_move_no_tier():
    rows = _sweep("2026-12-08", 1, 650, 350, finds_control=15)
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["c"] == 0.35 and st["standing"]["harms"] is True
    assert {"HARMS", "BELOW_EXPECTATION"} <= {x["read"] for x in st["to_hussain"]}


def test_judge_reach_is_read_and_moves_no_tier():
    rows = _sweep("2026-12-08", 1, 650, 350, judged_learned=60, judged_control=2)
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["judge_reach"]["works"] is True and st["judge_reach"]["moves_tier"] is False
    assert st["c"] == 0.35 and st["steps"] == []


def test_a_sweep_with_one_arm_carries_no_evidence():
    rows = _sweep("2026-12-08", 1, 900, 0, **STRONG)
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["c"] == 0.35 and st["uninformative_finds"] == 20 and st["standing"]["finds"] == 0


def test_rows_without_a_sweep_are_counted_apart():
    rows = [{"cell": "A.US|f|d", "outcome": "judged: PASSED FINAL PASS", "t": "2026-12-08T01:00:00Z",
             "control": {"arm": "learned", "c": 0.35}}]
    st = lc.tier_state(rows, on="2026-12-29")
    assert st["untagged_looks"] == 1 and st["c"] == 0.35


def test_weekly_report_carries_the_rule_when_dated():
    rows = _sweep("2026-12-08", 1, 650, 350, **STRONG)
    r = lc.weekly_report(rows, on="2026-12-29")
    assert r["verdict"] == lc.WORKS and r["rule"]["c"] == 0.20 and "2048" in r["note"]


def test_the_sweep_reads_its_share_from_the_tier_state():
    share, block = ha.control_share_now(_sweep("2026-12-08", 1, 650, 350, **STRONG), on="2026-12-29")
    assert share == 0.20 and block["c"] == 0.20
    src = (ROOT / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    assert "control_share=ha.CONTROL_SHARE" not in src
    assert "ha.control_share_now(rows, on=run_on)" in src
    assert '{"arm": "learned", "c": _CONTROL["share"], "tick": _CONTROL["tick_ordinal"]}' in src
