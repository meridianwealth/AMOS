"""CL-1652 (F283, session A2): the no-learning control's draw, test and verdict, unwired.

Plant: C0's reading (finds per look of the focus arms against the RESIDUAL shadow, on the counts that
chose the focus) must read WORKS in a world where every arm is equal; the green twin is the shipped
control, drawn before the learner, on the same world.
"""
from __future__ import annotations

import pathlib
import random

import pytest

from adaptive_apex.health import learning_control as lc

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_draw_is_deterministic_and_has_its_share():
    a = [lc.is_control(1652, t, f"cell{i}", 0.2) for t in range(20) for i in range(500)]
    b = [lc.is_control(1652, t, f"cell{i}", 0.2) for t in range(20) for i in range(500)]
    assert a == b
    assert 0.19 < sum(a) / len(a) < 0.21
    assert not any(lc.is_control(1652, 1, f"c{i}", 0.0) for i in range(100))


def test_draw_refuses_a_share_outside_range():
    with pytest.raises(lc.LearningControlMisuse):
        lc.is_control(1, 1, "x", 1.0)


def test_conditional_p_matches_the_closed_form_when_control_finds_nothing():
    # k finds all in the learned arm: p = share ** k
    assert lc.conditional_p(10, 900, 0, 100) == pytest.approx(0.9 ** 10)


def test_unmeasured_reads_none_and_inconclusive():
    assert lc.conditional_p(0, 100, 0, 100) is None
    assert lc.conditional_p(3, 0, 0, 100) is None
    assert lc.verdict(0, 100, 0, 100) == lc.INCONCLUSIVE


def test_verdict_names_works_and_harms():
    assert lc.verdict(60, 800, 0, 200) == lc.WORKS
    assert lc.verdict(0, 800, 30, 200) == lc.HARMS
    assert lc.verdict(8, 800, 2, 200) == lc.INCONCLUSIVE


def _world(rng, n_arms=6, rate=0.01, looks=600):
    return [sum(rng.random() < rate for _ in range(looks)) for _ in range(n_arms)]


def _false_works_rate(reading, reps=300):
    rng = random.Random(1652)
    hits = 0
    for _ in range(reps):
        if reading == "plant":
            finds = _world(rng)                  # learner's own looks choose AND are graded
            top = sorted(range(6), key=lambda a: -finds[a])[:2]
            fl, nl = sum(finds[a] for a in top), 1200
            fc, nc = sum(finds[a] for a in range(6) if a not in top), 2400
        else:
            fl = sum(_world(rng))                # learned looks, 3600
            nl = 3600
            fc, nc = sum(rng.random() < 0.01 for _ in range(400)), 400   # control drawn first
        hits += lc.verdict(fl, nl, fc, nc, horizon_reads=1) == lc.WORKS
    return hits / reps


@pytest.mark.parametrize("reading", ["shipped", pytest.param("plant", marks=pytest.mark.xfail(
    strict=True, reason="RED plant: grading focus against its own residual reads WORKS with no edge"))])
def test_no_false_learning_in_an_equal_world(reading):
    assert _false_works_rate(reading) <= 0.05


def test_unwired_nothing_on_the_sweep_path_imports_it():
    """Dated change, 2026-12-24 (CL-1652, R-CL1652-1 RULED, addendum 2039): the control is now WIRED,
    and only the creation sweep imports the module (`control_uniform` at its defer gate);
    `hunt_allocation` names it in its basis text. Before the ruling this asserted no importer.
    Dated change, 2026-12-24 (CL-1691, addendum 2048): `hunt_allocation.control_share_now` imports
    `tier_state`, and the alert rule `rules.learning_control_reads` and its phone wording
    (`wording.py`, key `learning_control:`) name it; neither imports the module."""
    hits = [p.name for p in list((ROOT / "adaptive_apex").rglob("*.py")) + [ROOT / "scripts" / "loop_background.py"]
            if p.name != "learning_control.py" and "learning_control" in p.read_text(encoding="utf-8")]
    assert sorted(hits) == ["hunt_allocation.py", "loop_background.py", "rules.py", "wording.py"]
