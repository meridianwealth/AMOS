"""F20 / CL-1247 (RULED A1, "adopt", ledger addendum 1687): a liveness deadline is not widened by
the outages it exists to catch. Baselines are built in memory (read_only); nothing reads the live tree.
"""
from __future__ import annotations

import os
import random
import sys

from adaptive_apex.health.checkers.alive import (
    ADMIT_RUN, AliveBaselines, StageObservation, admitted, check_alive)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _presence_like(tmp_path, outage=21.09):
    """The live presence store's shape: daily-looked spacings near 1.0 and one 21-day outage."""
    b = AliveBaselines(root=str(tmp_path / "none"), read_only=True)
    xs = [1.0, 0.99, 1.0, 1.01, 1.0, 0.98, 1.0, 1.02] * 4 + [outage] + [1.0, 0.99, 1.01, 1.0] * 6
    for x in xs:
        b.record("presence", x)
    return b


def _look(b, age):
    obs = StageObservation("2026-12-10", "presence", age_ticks=age, queue_len=0, heartbeat_age=0.0)
    return check_alive(obs, b, 11, "Prospecting fabric")[0].outcome


def test_red_a_store_frozen_two_days_ambers_after_a_past_outage(tmp_path):
    """RED plant (CL-1155's case): frozen two days; as built the 21-day spacing held the deadline
    near 4 days and this read GREEN."""
    b = _presence_like(tmp_path)
    assert b.deadline("presence") < 2.0
    assert _look(b, 2.0) == "AMBER"


def test_green_a_fresh_store_reads_green(tmp_path):
    """GREEN twin: the same baseline, a store written half a day ago."""
    assert _look(_presence_like(tmp_path), 0.5) == "GREEN"


def test_green_no_outage_deadline_is_unchanged_by_the_replay(tmp_path):
    """With no spacing above its limit nothing is held out: the replay keeps every sample."""
    xs = [1.0, 0.99, 1.0, 1.01, 1.0, 0.98, 1.0, 1.02] * 5
    assert admitted(xs) == xs


def test_a_real_change_of_cadence_is_admitted_after_three_in_a_row(tmp_path):
    """Three long spacings in a row are a change, not an outage: they set the limit."""
    xs = [1.0, 0.99, 1.0, 1.01, 1.0, 0.98, 1.0, 1.02] * 3
    assert admitted(xs + [3.0] * (ADMIT_RUN - 1)) == xs
    assert admitted(xs + [3.0] * ADMIT_RUN) == xs + [3.0] * ADMIT_RUN


def test_the_library_replay_is_the_gates(tmp_path):
    """The mechanism was moved unchanged from the gate that simulated it (cdbfabd9)."""
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    import mc_cl1247_alive_deadline as G
    rng = random.Random(1247)
    for _ in range(200):
        xs = [abs(rng.gauss(1, 0.2)) + (rng.random() < 0.08) * rng.uniform(3, 20) for _ in range(rng.randint(6, 60))]
        assert admitted(xs) == G.admitted(xs)
