"""CL-1652 (F283, session A2): C4, the planted-world learning test that R-CL1652-1 RULED
(ledger addendum 2039) and research/R-CL1652-1-learning-efficacy.md section 6 (6) describes.

The SHIPPED allocator (`hunt_allocation.build_plan`, with the 35% control) runs 16 phases of a planted
world whose arms have known find rates. Credit ON (the learner reads its own looks) is set against a
FROZEN twin (its allocation never sees a look) and a RED twin whose looks are credited to shuffled
arms. Scored by EXPECTED finds of each allocation (cells x the planted rate), so noise in the draw
does not decide the test. It spends no real looks. It says whether the mechanism CAN learn, never
whether it does on our markets.
"""
from __future__ import annotations

import random

import pytest

from adaptive_apex.research import hunt_allocation as ha

SYMS = {"equity@1d": "AAA.US", "crypto@1d": "BTC.CC", "forex@1d": "EUR.FOREX"}
CELLS = {a: 300 for a in SYMS}
BUDGET = 120
PHASES = 16
SEEDS = (1652, 2039, 7)


def _run(rates, seed, mode):
    rng = random.Random(seed)
    rows, learned_exp, learned_looks, control_exp, control_looks = [], 0.0, 0, 0.0, 0
    for ph in range(PHASES):
        seen = [] if mode == "frozen" else rows
        plan = ha.build_plan(progress_rows=seen, cells_by_arm=CELLS, n_effects=5, tick_ordinal=ph,
                             on="2026-12-24", phase=f"p{ph}", density_gate=(True, ""),
                             quota=([], {}), budget_override=BUDGET,
                             control_share=ha.CONTROL_SHARE)
        ctrl = plan["control"]["cells"]
        for arm, a in plan["arms"].items():
            n = int(a["cells"])
            learned_exp += n * rates[arm]
            learned_looks += n
            for _ in range(n):
                hit = rng.random() < rates[arm]
                credit_arm = rng.choice(list(SYMS)) if mode == "shuffled" else arm
                rows.append({"cell": f"{SYMS[credit_arm]}|f|{ph}",
                             "outcome": "FINAL PASS" if hit else "screen: absent",
                             "control": {"arm": "learned"}})
        for arm in SYMS:                       # the control: uniform over cells
            n = ctrl * CELLS[arm] / sum(CELLS.values())
            control_exp += n * rates[arm]
            control_looks += n
    return learned_exp / learned_looks, control_exp / control_looks


def _mean(rates, mode):
    out = [_run(rates, s, mode) for s in SEEDS]
    return sum(o[0] for o in out) / len(out), sum(o[1] for o in out) / len(out)


DIFFER = {"equity@1d": 0.002, "crypto@1d": 0.03, "forex@1d": 0.002}
EQUAL = {a: 0.01 for a in SYMS}


def test_credit_on_learns_where_yields_differ():
    on, ctl = _mean(DIFFER, "on")
    frozen, _ = _mean(DIFFER, "frozen")
    assert on >= 1.5 * frozen, (on, frozen)
    assert on >= 1.5 * ctl, (on, ctl)


def test_red_shuffled_credit_learns_nothing():
    shuffled, _ = _mean(DIFFER, "shuffled")
    on, _ = _mean(DIFFER, "on")
    frozen, _ = _mean(DIFFER, "frozen")
    assert shuffled < on and shuffled <= 1.2 * frozen, (shuffled, on, frozen)


def test_equal_world_shows_no_false_learning():
    on, ctl = _mean(EQUAL, "on")
    frozen, _ = _mean(EQUAL, "frozen")
    assert on == pytest.approx(frozen) == pytest.approx(ctl)
