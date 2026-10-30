"""F65 / CL-203: the regime-proposal occasion's size on persistent and long-memory
volatility, at the live labeller. The worlds and the decision rule are the gate's
own (`scripts/mc_f65_occasion_size.py`); nothing here reads a live store."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import mc_f65_occasion_size as G                               # noqa: E402
from adaptive_apex.research import regime_proposals as RP      # noqa: E402


def _cells(a0, a1, a2):
    return {f"{k}/live/+0.0000": {"A0": r0, "A1": r1, "A2": r2}
            for k, r0, r1, r2 in zip(G.KINDS, a0, a1, a2)}


def test_the_rule_keeps_A0_when_it_passes():
    d = G.decide(_cells([0.05] * 4, [0.06] * 4, [0.05] * 4))
    assert d["chosen"] == "A0"


def test_the_rule_keeps_A0_when_no_arm_passes():
    # the deciding run's own shape: A0 under the floor on one cell, both
    # bootstraps over the cell ceiling on long memory
    d = G.decide(_cells([0.0, 0.015, 0.05, 0.04], [0.07, 0.07, 0.09, 0.125],
                        [0.07, 0.075, 0.095, 0.13]))
    assert d["chosen"] == "A0" and not any(v["passes"] for v in d["arms"].values())


def test_a_tie_between_bootstrap_arms_goes_to_the_shorter_block():
    d = G.decide(_cells([0.0] * 4, [0.06] * 4, [0.05] * 4))
    assert d["chosen"] == "A1"


def test_the_worlds_are_seeded_and_the_right_length():
    a, b = G.closes("FD0.35", 3), G.closes("FD0.35", 3)
    assert a == b and len(a) == G.N
    assert G.closes("AR0.985", 3) != G.closes("AR0.985", 4)
    assert len(G.closes("MARKOV", 3, -0.0002)) == G.N


def test_the_stationary_bootstrap_keeps_length_and_draws_only_observed_returns():
    r = np.arange(500, dtype=float)
    out = G.stationary_bootstrap(np.random.default_rng(1), r, 50)
    assert len(out) == 500 and set(out) <= set(r)


def test_gph_reads_white_noise_as_short_memory_and_the_fd_world_as_long():
    rng = np.random.default_rng(5)
    noise = list(100 * np.exp(np.cumsum(rng.standard_normal(3000) * 0.01)))
    assert abs(G.gph(noise)) < 0.2
    assert np.median([G.gph(G.closes("FD0.35", 7700000 + i)) for i in range(20)]) > 0.15


def test_j1_reads_a_cell_ceiling_and_the_pooled_ceiling():
    assert G.j1({"a": 0.05, "b": 0.06, "c": 0.07})
    assert not G.j1({"a": 0.02, "b": 0.02, "c": 0.11})        # one cell over 0.10
    assert not G.j1({"a": 0.08, "b": 0.08, "c": 0.08})        # pooled over 0.075


def test_the_gate_holds_the_live_size_and_sees_the_retired_labellers(tmp_path):
    g = G.run_gate(4, 40, plants=("uncorrected", "unbounded"))
    assert g["invariants"]["J1"], g["cells"]
    assert g["plants_red"] == {"uncorrected": True, "unbounded": True}


def test_the_live_statistic_is_the_markov_correction_the_decision_kept():
    h = [0] * 200 + [1] * 100 + [0] * 200 + [1] * 100
    cov = RP.coverage_test(h, 0.30)
    dep = RP.markov_dependence(h)
    assert cov["adjusted_lr"] == pytest.approx(cov["kupiec_lr"] / dep["inflation"], rel=1e-4)
