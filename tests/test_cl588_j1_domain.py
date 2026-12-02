"""F123 / CL-588 — R-CL588-1 option D', built PROVISIONAL (session A2, 2026-12-02; four steps in
research/R-CL588-1-j1-noise.md). J1 of `scripts/mc_cl490_whole_window.py` reads its pre-registered
0.01 point bar on the immaterial worlds INSIDE R-CL490-2's ruled domain (addendum 1052,
`t0_parity.VERDICT_DOMAIN_MAX_TICK_BP`, imported), every seed. The out-of-domain rate and the
in-domain 95% upper limit are recorded and decide nothing. J2-J5, the plants and the bar are unchanged.

PLANT: an in-domain false-alarm rate over 0.01 fails J1; a seed with no in-domain world fails J1.
TWIN: seed 5's measured counts (0 of 171 in the domain, 3 of 29 outside) hold J1, where today's
whole-world reading (3 of 200) fails it.
"""
from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl490_whole_window as G  # noqa: E402
from adaptive_apex.testing import t0_parity  # noqa: E402


def _res(in_n, in_x, out_n, out_x):
    """A run_seed result whose J2 holds, carrying only J1's inputs as the gate computes them."""
    counts = {"imm": in_n + out_n, "a2_fp": in_x + out_x, "imm_in": in_n, "a2_fp_in": in_x,
              "imm_out": out_n, "a2_fp_out": out_x, "old": 40, "old_a2_miss": 0, "old_a0_miss": 40,
              "mat": 100, "a2_tp": 90, "a0_tp": 80, "a0_fp": in_x + out_x, "w6_imm": 0, "w6_a2_alarm": 0}
    return {"counts": counts, "rates": G.rates_of(counts)}


def test_the_domain_is_the_shipped_verdicts_own_constant():
    assert G.J1_DOMAIN_SOURCE is t0_parity
    assert G.j1_domain() == t0_parity.VERDICT_DOMAIN_MAX_TICK_BP == 5.0


def test_twin_seed_5s_measured_counts_hold_j1_on_the_ruled_domain():
    r = _res(171, 0, 29, 3)
    assert r["rates"]["a2_fpr"] == 0.015                      # today's reading: RED
    assert G.invariants(r)["J1"] is True and G.invariants(r)["J2"] is True
    assert r["rates"]["a2_fpr_out_of_domain"] == 3 / 29       # recorded, decides nothing


def test_plant_an_in_domain_rate_over_the_bar_fails_j1():
    assert G.invariants(_res(165, 2, 35, 0))["J1"] is False   # 0.0121
    assert G.invariants(_res(165, 1, 35, 0))["J1"] is True    # 0.0061


def test_plant_a_seed_with_no_in_domain_world_fails_j1():
    assert G.invariants(_res(0, 0, 200, 0))["J1"] is False


def test_the_in_domain_upper_limit_is_recorded_beside_the_point():
    r = _res(171, 0, 29, 3)["rates"]
    assert 0.017 < r["a2_fpr_in_domain_ucl95"] < 0.018       # 1 - 0.05 ** (1/171)
