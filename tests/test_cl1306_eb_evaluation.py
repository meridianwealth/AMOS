"""CL-1306 (F301): an empirical-Bayes reading of the weekly judged batch: the missed-edge estimate
(Storey pi0) and a per-family normal-normal shrinkage of each row's evidence. Recorded, never deciding.
Research: research/R-CL1305-stepdown-and-eb.md."""
from __future__ import annotations

import pytest

from adaptive_apex.research import batch_control as BC
from adaptive_apex.research import eb_evaluation as EB


def _uniform(n):
    return [(i + 0.5) / n for i in range(n)]


def test_plant_masked_week_reads_its_missed_edges():
    """RED plant on HEAD (no reading exists): 30 null rows spread over (0, 1) and 10 real rows at
    p 0.01, which BHY at q 0.05 refuses all of. The reading names about 10 missed edges."""
    ps = _uniform(30) + [0.01] * 10
    r = EB.missed_reading(ps, discoveries=0, threshold=0.0, lam=EB.PI0_LAMBDA)
    assert r["state"] == EB.READ
    assert r["pi0"] == pytest.approx(0.75)
    assert r["missed_est"] == pytest.approx(10.0)
    assert r["decides"] is False


def test_twin_null_week_reads_no_missed_edges():
    """GREEN twin, same path: 40 null rows, nothing refused that was real."""
    r = EB.missed_reading(_uniform(40), discoveries=0, threshold=0.0, lam=EB.PI0_LAMBDA)
    assert r["pi0"] == pytest.approx(1.0)
    assert r["missed_est"] == pytest.approx(0.0)


def test_small_week_is_unmeasured_not_a_number():
    r = EB.missed_reading([0.01, 0.9, 0.5], discoveries=0, threshold=0.0, lam=EB.PI0_LAMBDA)
    assert r["state"] == EB.UNMEASURED
    assert r["missed_est"] is None and r["pi0"] is None


def test_unscored_rows_enter_at_one():
    r = EB.missed_reading([None] * 20 + [0.01] * 20, discoveries=0, threshold=0.0,
                          lam=EB.PI0_LAMBDA)
    assert r["m"] == 40 and r["unscored"] == 20


def test_lambda_is_required_and_checked():
    with pytest.raises(EB.EBMisuse):
        EB.missed_reading(_uniform(40), discoveries=0, threshold=0.0, lam=1.0)


def test_shrink_pulls_toward_family_mean():
    z = [3.0, 0.0, 0.2, -0.1, 0.1, 2.5, 2.8, 3.1]
    g = ["a"] * 5 + ["b"] * 3
    out = EB.eb_shrink(z, g)
    a = [o for o in out if o["group"] == "a"]
    assert a[0]["posterior_mean"] < 3.0                 # the outlier in a null-ish family shrinks
    assert all(0.0 <= o["shrink"] <= 1.0 for o in out)
    assert all(0.0 <= o["p_positive"] <= 1.0 for o in out)


def test_shrink_with_no_spread_is_the_family_mean():
    out = EB.eb_shrink([0.5, 0.5, 0.5], ["a", "a", "a"])
    assert all(o["tau2"] == 0.0 and o["posterior_mean"] == pytest.approx(0.5) for o in out)


def test_week_record_carries_no_eb_reading_while_its_gate_is_red():
    """The registered gate (scripts/mc_cl1306_eb_reading.py, prereg d8f43153) went RED on the
    GREEN readings, so by the pre-registration the reading is wired nowhere: the week record is
    BHY's alone. A later variant that passes its own gate retires this test deliberately."""
    pending = [{"batch_id": f"p{i}", "door_p": 0.01, "family": "f1", "run_on": "2026-12-14"}
               for i in range(10)]
    judged = [{"batch_id": f"j{i}", "door_p": p, "family": "f2", "run_on": "2026-12-14"}
              for i, p in enumerate(_uniform(30))]
    wc = BC.close_week("2026-W51", pending, judged)
    rec = wc.record(closed_on="2026-12-21")
    assert "eb_reading" not in rec
    assert EB.GATE_STATE == "RED"
    assert len(wc.promoted) == 0 and len(wc.refused) == 10      # BHY's decision, unchanged
