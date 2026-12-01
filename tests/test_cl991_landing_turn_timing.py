"""F232 / CL-991: the landing-turn tests' verdicts depended on how fast the
machine was, not on whether the turn excludes.

The gap (research/R-CL991-landing-turn-timing.md): three tests in
`tests/test_cl874_landing_turn.py` ordered concurrent events by elapsed time.
  * the waiter test asserted `waited > 0.2` against a holder that held for
    1.0 s, while the waiter's own setup (`turn_dir`, a git call of about 1 s
    under load) ran before its clock started;
  * the plant ordered its two landers with `time.sleep(0.3)`, so a slow first
    landing made the OTHER lander the one refused;
  * the twin joined its landers for 30 s and then read their results, so a
    lander still running was read as a lander that never landed.
Measured 2026-12-01 on this tree: eight concurrent runs of that file, 23 reds
over the three tests, none of them a breach of exclusion.

Each PLANT below runs the cl874 scenario with the load INJECTED (a slow step
in exactly the place the machine was slow), and must pass: the scenario's
verdict may not depend on the step's speed. Each TWIN runs the same scenario
with nothing injected.
"""
from __future__ import annotations

import threading
import time

import pytest

from adaptive_apex.governance import landing_turn as LT
from adaptive_apex.governance import safe_commit as SC
from tests import test_cl874_landing_turn as T

repo = T.repo          # the same scratch-repository fixture


def _slow_turn_dir(monkeypatch, seconds):
    """The waiter's setup runs as slowly as a git call on a loaded machine."""
    real = LT.turn_dir

    def slow(r):
        time.sleep(seconds)
        return real(r)
    monkeypatch.setattr(LT, "turn_dir", slow)


def _slow_first_landing(monkeypatch, seconds):
    """The first lander's landing takes as long as git does under load."""
    real = SC.land

    def slow(r, p, message, session=None):
        if message == "land a.md":
            time.sleep(seconds)
        return real(r, p, message, session=session)
    monkeypatch.setattr(SC, "land", slow)


def test_plant_the_waiter_holds_when_its_setup_is_slower_than_the_hold(repo, monkeypatch):
    """RED on the cl874 build: setup 1.5 s against a 1.0 s hold read waited ~0."""
    _slow_turn_dir(monkeypatch, 1.5)
    T.test_a_waiter_lands_after_the_holder_lets_go(repo)


def test_twin_the_waiter_with_nothing_injected(repo):
    T.test_a_waiter_lands_after_the_holder_lets_go(repo)


def test_plant_the_moved_refusal_falls_on_the_second_lander_when_the_first_is_slow(repo, monkeypatch):
    """RED on the cl874 build: a first landing slower than the 0.3 s sleep let
    the second lander land first, and the first was the one refused."""
    _slow_first_landing(monkeypatch, 0.8)
    T.test_plant_two_landers_without_the_turn_one_is_refused_moved(repo)


def test_twin_the_moved_refusal_with_nothing_injected(repo):
    T.test_plant_two_landers_without_the_turn_one_is_refused_moved(repo)


def test_plant_a_lander_still_running_is_named_not_read_as_missing(repo, monkeypatch):
    """RED on the cl874 build: a lander still running at the join was read as a
    lander that never landed ("assert ['land b.md'] == [...]"). Now the
    scenario says which lander is still running."""
    real = SC.land
    gate = threading.Event()

    def blocked(r, p, message, session=None):
        if message == "land a.md":
            gate.wait(120)
        return real(r, p, message, session=session)
    monkeypatch.setattr(SC, "land", blocked)
    monkeypatch.setattr(T, "JOIN_S", 1.0, raising=False)
    before = set(threading.enumerate())
    try:
        with pytest.raises(AssertionError, match=r"still running"):
            T.test_twin_two_landers_inside_the_turn_both_land(repo)
    finally:
        gate.set()
        for t in set(threading.enumerate()) - before:
            t.join(120)


def test_twin_both_landers_land_inside_the_turn_with_nothing_injected(repo):
    T.test_twin_two_landers_inside_the_turn_both_land(repo)
