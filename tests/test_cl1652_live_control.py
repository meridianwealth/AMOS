"""CL-1652 (F283, session A2): the no-learning control WIRED at 35% of creation's budget, as
R-CL1652-1 was RULED (ledger addendum 2039), and the weekly comparison report that states no verdict.

Plants first: each test fails on the tree before the wiring (10c99967), where `build_plan` takes no
control share, `fold_arms` reads every look as the learner's evidence, and no row carries an arm.
"""
from __future__ import annotations

import inspect
import pathlib

from adaptive_apex.health import learning_control as lc
from adaptive_apex.research import hunt_allocation as ha

ROOT = pathlib.Path(__file__).resolve().parents[1]
CELLS = {"equity@1d": 300, "crypto@1d": 300, "forex@1d": 300}


def _plan(rows=(), share=0.35, budget=100):
    return ha.build_plan(progress_rows=list(rows), cells_by_arm=CELLS, n_effects=5, tick_ordinal=7,
                         on="2026-12-24", phase="p", density_gate=(True, ""), quota=([], {}),
                         budget_override=budget, control_share=share)


def test_red_plant_the_control_takes_35pct_before_the_learner_fills():
    p = _plan()
    c = p["control"]
    assert ha.CONTROL_SHARE == 0.35 and c["cells"] == 35 and c["seed"] == ha.CONTROL_SEED
    assert c["p"] == 35 / 900 and "2039" in c["basis"]
    # water_fill rounds each arm on its own (existing behaviour): 3 arms may round up by 1 in all
    assert 64 <= sum(a["cells"] for a in p["arms"].values()) <= 66


def test_green_twin_share_zero_is_todays_plan():
    p = _plan(share=0.0)
    assert p["control"]["cells"] == 0 and p["control"]["p"] == 0.0
    assert sum(a["cells"] for a in p["arms"].values()) <= 100


def test_the_learner_never_reads_a_control_look():
    rows = [{"cell": "AAA.US|f|2026-12-01", "outcome": "FINAL PASS", "control": {"arm": "control"}},
            {"cell": "BBB.US|f|2026-12-01", "outcome": "screen: absent", "control": {"arm": "learned"}},
            {"cell": "CCC.US|f|2026-12-01", "outcome": "FINAL PASS"}]
    f = ha.fold_arms(rows)["equity@1d"]
    assert f["looks"] == 2 and f["finds"] == 1


def test_the_draw_reads_no_learned_quantity():
    params = set(inspect.signature(ha.control_block).parameters)
    assert params == {"budget", "queued_cells", "share", "tick_ordinal"}
    params = set(inspect.signature(lc.control_uniform).parameters)
    assert params == {"seed", "tick_ordinal", "cell"}


def test_weekly_report_counts_each_arm_and_states_no_verdict():
    rows = [
        {"cell": "A.US|f|d", "outcome": "FINAL PASS", "t": "2026-12-21T01:00:00Z",
         "control": {"arm": "learned"}},
        {"cell": "B.US|f|d", "outcome": "screen: absent", "t": "2026-12-22T01:00:00Z",
         "control": {"arm": "learned"}},
        {"cell": "C.US|f|d", "outcome": "screen: absent", "t": "2026-12-22T01:00:00Z",
         "control": {"arm": "control"}},
        {"cell": "D.US|f|d", "outcome": "FINAL PASS", "t": "2026-12-29T01:00:00Z",
         "control": {"arm": "control"}},
        {"cell": "E.US|f|d", "outcome": "FINAL PASS", "t": "2026-12-29T01:00:00Z"},
        {"cell": "F.US|f|d", "outcome": "seeded: x", "t": "2026-12-29T01:00:00Z",
         "control": {"arm": "learned"}},
    ]
    r = lc.weekly_report(rows)
    assert list(r["weeks"]) == ["2026-W52", "2026-W53"]
    w = r["weeks"]["2026-W52"]
    assert w["learned"] == {"looks": 2, "finds": 1} and w["control"] == {"looks": 1, "finds": 0}
    cum = r["cumulative"]
    assert cum["learned"]["looks"] == 2 and cum["control"] == {"looks": 2, "finds": 1}
    assert r["untagged_looks"] == 1 and r["verdict"] is None
    assert "no verdict" in r["note"] and "2039" in r["note"]
    assert cum["p_learned_greater"] is not None and cum["finds_per_1000"]["control"] == 500.0


def test_the_sweep_draws_per_cell_tags_rows_and_records_the_spend():
    src = (ROOT / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    # CL-1691 (addendum 2048): the share is R's tier, no longer the constant start tier
    assert "control_share=_ctl_share" in src and "ha.control_share_now(rows, on=run_on)" in src
    assert '_cu(int(_CONTROL["seed"]), int(_CONTROL["tick_ordinal"]), base) < _CONTROL["p"]' in src
    assert 'row["control"] = dict(_CONTROL_ARM[cell])' in src
    assert '("share", "cells", "p", "run", "truncated", "seed")' in src
    # a control look skips the LEARNER's caps, never the quota or the gates before them
    assert "if (not _ctl and not _is_quota\n" in src.replace("\r\n", "\n")
