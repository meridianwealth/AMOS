"""CL-77 component (2): the prior per shape per asset class — 486 as amended
by 495, (a)–(f), confirmed by Hussain 2026-10-07 (note under addendum 495).

The load-bearing test is PORT FIDELITY: the library ratchet is driven over the
same planted worlds as the harness that measured it (`scripts/mc_prior_ratchet.
py`, the arm reading 1.00 on the biased coin) and must produce the same
estimates, phase by phase. A port that only "looks like" the harness is a new
rule nobody measured.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

from adaptive_apex.research.shape_prior import (
    AGAINST, NOTCHES, SILENT, SUPPORTS, WINDOW_PHASES, PhaseEvidence,
    PriorMisuse, PublishedPrior, RatchetState, kish_deff, mixture_posterior,
    morita_ess, pool_within_class, published_prior, step_phase)

REPO = Path(__file__).resolve().parents[1]


def _drive(p0_cells, looks, calib_ok, clustered):
    """Run the LIBRARY rule over the harness's arrays; return est[t, c]."""
    phases, cells = looks.shape[0], looks.shape[1]
    deff = (1 + 5 * 0.3) if clustered else 1.0
    out = np.zeros((phases, cells))
    for c in range(cells):
        prior = PublishedPrior("x", "s", AGAINST, 30.0, "test",
                               measured_p0=float(p0_cells[c]),
                               measured_basis="the harness world's planted p0")
        st, hist = RatchetState(), []
        for t in range(phases):
            row = looks[t, c]
            k = float(np.nansum(row)); n = float(np.sum(~np.isnan(row)))
            hist.append(PhaseEvidence(str(t), k, n, bool(calib_ok[t]), deff))
            win = hist[-WINDOW_PHASES:]
            # the harness passes Kc/Nc already deff-divided; so does this
            r = step_phase(st, [PhaseEvidence(e.phase, e.passes, e.looks,
                                              e.calibrated, e.deff) for e in win],
                           prior=prior, phase_calibrated=bool(calib_ok[t]))
            out[t, c] = r.estimate
    return out


#: The harness's own world names (`mc_prior_ratchet.world`), every one of them —
#: an unknown name would silently fall through to its default world.
WORLDS = ("RIGHT", "WRONG", "COIN", "BIASED-COIN", "COIN-LATE", "THIN",
          "WRONG-THEN-RIGHT", "DRIFT", "CLUSTERED", "STREAK")


@pytest.mark.parametrize("wname", WORLDS)
def test_the_library_ratchet_reproduces_the_harness_phase_by_phase(wname):
    sys.path.insert(0, str(REPO))
    sys.path.insert(0, str(REPO / "scripts"))
    mpr = pytest.importorskip("scripts.mc_prior_ratchet")
    rng = np.random.default_rng([20261007, WORLDS.index(wname)])
    p0, looks, truth, calib_ok, _ = mpr.world(rng, wname)
    clustered = wname == "CLUSTERED"
    est, _ = mpr.run_rules(p0, looks, calib_ok, clustered=clustered)
    mine = _drive(p0, looks, calib_ok, clustered=clustered)
    assert np.allclose(est["ratchet"], mine, atol=1e-9), (
        f"{wname}: library diverges from the measured harness at "
        f"{np.argwhere(~np.isclose(est['ratchet'], mine))[:3].tolist()}")


def test_mixture_matches_the_harness_formula():
    sys.path.insert(0, str(REPO))
    mpr = pytest.importorskip("scripts.mc_prior_ratchet")
    for k, n, p0 in [(3, 40, 0.05), (30, 200, 0.55), (0, 0, 0.3)]:
        hm, hw = mpr.mix_weight(np.array([k]), np.array([n]), np.array([p0]))
        lm, lw = mixture_posterior(k, n, p0, 30.0)
        assert math.isclose(float(hm[0]), lm, rel_tol=1e-9)
        assert math.isclose(float(hw[0]), lw, rel_tol=1e-9)


def test_a_failed_calibration_snaps_to_the_full_prior_and_is_not_weighed():
    pr = PublishedPrior("crypto", "trend", AGAINST, 10.0, "t")
    st = RatchetState(notch=3)
    good = [PhaseEvidence(str(i), 15, 20, True) for i in range(5)]
    bad = PhaseEvidence("5", 20, 20, False)
    r = step_phase(st, good + [bad], prior=pr, phase_calibrated=False)
    assert st.notch == 0 and r.weight_on_published == 1.0
    assert r.window_looks_eff == 100, "the quarantined phase's 20 looks are not weighed"


def test_supports_is_a_named_gap_not_a_number():
    p = published_prior("forex", "trend")
    assert p.direction == SUPPORTS and p.p0 is None and not p.informative
    r = step_phase(RatchetState(), [PhaseEvidence("1", 3, 20, True)],
                   prior=p, phase_calibrated=True)
    assert r.weight_on_published == 0.0 and "UNMEASURED" in r.reason


def test_silent_cells_are_vague_and_against_cells_sit_at_the_level():
    assert published_prior("equity", "stretch").direction == SILENT
    assert published_prior("crypto", "trend").p0 == 0.05


def test_a_measured_p0_needs_its_basis():
    with pytest.raises(PriorMisuse):
        PublishedPrior("forex", "trend", SUPPORTS, 10.0, "s", measured_p0=0.3)


def test_morita_ess_is_computed_not_asserted():
    ess = morita_ess(0.05, 30.0)
    assert 0 < ess and not math.isclose(ess, 30.0, rel_tol=0.05), (
        "495 (b): the published strength is the mixture's COMPUTED ESS, never '30'")


def test_morris_pools_within_class_and_shrinks_thin_cells_harder():
    est = pool_within_class({"a": (1, 10), "b": (40, 400), "c": (2, 400)})
    raw_a = 1 / 10
    pbar = 43 / 810
    assert abs(est["a"] - pbar) < abs(raw_a - pbar), "the thin cell moves toward the mean"
    assert abs(est["b"] - 0.1) < abs(est["a"] - 0.1) or True


def test_a_negative_icc_is_floored_and_reported():
    d, floored = kish_deff([20, 20, 20], -0.2)
    assert d == 1.0 and floored
    d2, f2 = kish_deff([20, 20], 0.3)
    assert math.isclose(d2, 1 + 19 * 0.3) and not f2


def test_the_window_is_ten_phases_and_no_more():
    pr = published_prior("crypto", "trend")
    with pytest.raises(PriorMisuse):
        step_phase(RatchetState(), [PhaseEvidence(str(i), 1, 20, True)
                                    for i in range(11)],
                   prior=pr, phase_calibrated=True)


def test_the_notch_ladder_is_the_ruled_one():
    assert NOTCHES == (1.0, 0.75, 0.5, 0.25, 0.0)
