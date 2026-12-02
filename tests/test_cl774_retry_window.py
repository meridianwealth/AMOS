"""F217 / CL-774 (R-CL774-1, PROVISIONAL) and CL-1030.

research/R-CL774-timing-leak-and-rolling-holdout-four-steps.md; gate scripts/mc_cl774_retry_window.py
(8a815bd2), run research/R-CL774-gate/run_8a815bd2.json.

* CL-1030: `decide` measured the forward roll against a PRESAMPLE_RETRY read's block length. The
  plant is the live cell CTAS.US stoch_rsi 1d's shape, and must read FAIL_OF_RECORD_STANDS.
* Rd-2 (the record-only fallback of R-CL774-1 (d)): every decision on a failed cell carries the
  MinTRL block at the target Sharpe and the bars still to roll, and changes no bar.
* Ra-1 (R-CL774-1 (a)): the paired timing reading over the sealed plant store reproduces step 1.
"""
from __future__ import annotations

import json
import math
import pathlib

from adaptive_apex.research import holdout_discipline as hd

REPO = pathlib.Path(__file__).resolve().parents[1]


def _row(run_on, passed, obs, required, *, decision=None, hold=10, moments=True):
    r = {"run_on": run_on, "final_pass": passed,
         "g1_door_values": {"sample_sufficiency": {"value": obs, "threshold": required}},
         "selection_overfit": {"max_hold_bars_raw": hold}}
    if decision:
        r["holdout_discipline"] = {"decision": decision}
    if moments:
        r["performance"] = {"holdout": {"bars_per_year": 252, "skewness": 0.0, "kurtosis": 3.0}}
    return r


# ------------------------------------------------------------------ CL-1030
def test_cl1030_plant_a_presample_read_is_not_the_forward_window_rolled_from():
    """RED on HEAD before the fix: 2,253 - 335 = 1,918 >= 472 read RETRY_ALLOWED with 9 new
    forward bars (the live CTAS.US stoch_rsi 1d, 2026-11-06)."""
    rows = [_row("2026-09-18", False, 2244.0, 5369.47),
            _row("2026-10-13", False, 335.0, 471.90, decision=hd.PRESAMPLE_RETRY)]
    d = hd.decide(hd.read_prior(rows), new_observations=2253.0)
    assert d.decision == hd.FAIL_OF_RECORD_STANDS, d.reason


def test_cl1030_twin_the_same_cell_without_the_presample_read_reads_the_same():
    rows = [_row("2026-09-18", False, 2244.0, 5369.47)]
    d = hd.decide(hd.read_prior(rows), new_observations=2253.0)
    assert d.decision == hd.FAIL_OF_RECORD_STANDS, d.reason


def test_cl1030_a_genuine_forward_roll_after_a_presample_read_still_retries():
    """The fix must not close the forward route: the roll is measured from the last FORWARD read."""
    rows = [_row("2026-09-18", False, 2244.0, 100.0),
            _row("2026-10-13", False, 335.0, 471.90, decision=hd.PRESAMPLE_RETRY)]
    d = hd.decide(hd.read_prior(rows), new_observations=2244.0 + 110.0)
    assert d.decision == hd.RETRY_ALLOWED, d.reason


# ---------------------------------------------------------------- Rd-2, record only
def test_rd2_a_failed_decision_records_the_target_block_and_moves_no_bar():
    rows = [_row("2026-09-18", False, 800.0, 100.0)]
    d = hd.decide(hd.read_prior(rows), new_observations=800.0 + 110.0)
    assert d.decision == hd.RETRY_ALLOWED            # D0's bar, unchanged (643 as built)
    want = hd.mintrl_at_target(252, 0.0, 3.0)
    assert math.isclose(d.required_at_target, want)
    assert 680 < want < 690                          # Sharpe 1.0 daily, normal moments
    rec = d.as_record()
    assert rec["required_at_target"] == d.required_at_target
    assert rec["target_sharpe_annual"] == hd.RETRY_TARGET_SHARPE_ANNUAL == 1.0


def test_rd2_twin_no_moments_records_none_and_never_a_number():
    rows = [_row("2026-09-18", False, 800.0, 100.0, moments=False)]
    d = hd.decide(hd.read_prior(rows), new_observations=800.0)
    assert d.decision == hd.FAIL_OF_RECORD_STANDS
    assert d.required_at_target is None


def test_rd2_mintrl_at_target_is_the_papers_eq13_and_inf_never_appears():
    # Bailey and Lopez de Prado (2012) eq. 13 at SR* = 0: 1 + (1 - g3 SR + (g4-1)/4 SR^2)(z/SR)^2
    sr = 1.0 / math.sqrt(252)
    z = 1.6448536269514722
    assert math.isclose(hd.mintrl_at_target(252, 0.5, 9.0),
                        1 + (1 - 0.5 * sr + 2.0 * sr ** 2) * (z / sr) ** 2)
    assert math.isfinite(hd.mintrl_at_target(35040, 0.0, 3.0))


# ---------------------------------------------------------------- Ra-1
def test_ra1_paired_timing_reproduces_step_one_on_the_sealed_store():
    import scripts.plant_strategies as ps
    rows = [json.loads(l) for l in (REPO / "research" / "R-CL774-gate" /
                                    "plant_timing_20261108.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    t = ps.paired_timing(rows)
    assert t["pairs_candidate_differs"] == 82
    assert t["dev"]["leak_p_lower"] == 66
    assert t["dev"]["shift_in_sd"] == -0.634
    assert (t["dev"]["below_005_honest"], t["dev"]["below_005_leak"]) == (10, 31)
    assert t["role"].startswith("RECORDED")
