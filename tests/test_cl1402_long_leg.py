"""F321 / CL-1402 (PROVISIONAL R-CL1402-1): the attention index's long-leg share.

Plants (RED on the pre-build head 9a996750) and their GREEN twins. Contract
C-O8, RULED (Hussain 2026-12-10, Q10): "an effect that rests on the short leg
alone scores EXACTLY ZERO; a mixed effect credits only the long leg."
Research: research/R-CL1402-1-long-leg-four-steps.md; gate
scripts/mc_cl1402_long_leg.py (GREEN 4866f0b0).
"""
from __future__ import annotations

import types

import pytest

from adaptive_apex.prospecting.attention_index import (PatchEvidence,
                                                       attention_index)


def _ev(**kw):
    base = dict(patch_id="p", looks=5, finds=2.0, spend=5.0, trials_in_cluster=3)
    base.update(kw)
    return PatchEvidence(**base)


def _idx(ev):
    return attention_index(ev, pool_yield_per_cost=0.3, window_looks=40)


# --- the index -------------------------------------------------------------

def test_plant_a_measured_short_leg_only_patch_scores_exactly_zero():
    """PLANT: on HEAD the exploration bonus is added after the extractability
    product, so a measured share of 0 still scored the bonus."""
    v = _idx(_ev(long_leg_share=0.0))
    assert v.value == 0.0
    assert "C-O8" in v.basis and "EXACTLY 0" in v.basis


def test_twin_a_full_long_leg_scores_as_the_neutral_prior_did():
    assert _idx(_ev(long_leg_share=1.0)).value == _idx(_ev()).value


def test_twin_a_mixed_patch_credits_only_its_long_leg():
    full, half = _idx(_ev(long_leg_share=1.0)), _idx(_ev(long_leg_share=0.5))
    none_ = _idx(_ev(long_leg_share=1e-9))
    bonus = none_.value  # the yield term vanishes; the bonus remains
    assert half.value - bonus == pytest.approx((full.value - bonus) * 0.5)


def test_plant_b_unmeasured_prior_states_its_consequence():
    """PLANT: on HEAD the basis named the prior and not what it costs."""
    b = _idx(_ev()).basis
    assert "C-O8 UNENFORCED" in b
    assert "C-O9 unenforced" in b and "C-O10 unenforced" in b


# --- the screen record ------------------------------------------------------

def test_plant_c_on_off_keeps_both_legs():
    """PLANT: on HEAD `OnOff` carried the difference only."""
    from adaptive_apex.research.screen_core import on_off
    oo = on_off([0.01, 0.03, -0.02, -0.04], [1, 1, 0, 0])
    assert oo.mean_on == pytest.approx(0.02)
    assert oo.mean_off == pytest.approx(-0.03)
    assert oo.difference == pytest.approx(0.05)


def test_twin_c_insufficient_side_has_no_legs():
    from adaptive_apex.research.screen_core import on_off
    oo = on_off([0.01, 0.03, -0.02], [1, 1, 0])
    assert not oo.sufficient and oo.mean_on is None and oo.mean_off is None


def _outcome(oo, p=0.01):
    from adaptive_apex.research.screen_core import ScreenOutcome
    cal = types.SimpleNamespace(p_value=p, floor=0.001, draws=999,
                                null_model="block-resample", seed=7,
                                statistic=1.5)
    return ScreenOutcome(instrument="X", shape="s", statistic="direction",
                         trial_id="T", calibration=cal, level=0.05,
                         dev_bars=100, observations=100, on_off_reported=oo)


def test_plant_d_calibrated_line_carries_legs_the_fold_reads():
    """PLANT: on HEAD the calibrated line kept only "on-off ..."."""
    from adaptive_apex.research.screen_core import on_off
    from adaptive_apex.prospecting.long_leg import screen_legs
    line = _outcome(on_off([0.01, 0.03, -0.02, -0.04], [1, 1, 0, 0])).result_summary()
    present, legs = screen_legs(line)
    assert present and legs == (pytest.approx(200.0), pytest.approx(-300.0))
    assert line.startswith("p=")  # the p-value stays first


def test_twin_d_legs_clause_never_says_present_or_absent():
    """`loop_background` reads the verdict by substring; the clause must not
    change it."""
    from adaptive_apex.research.screen_core import on_off
    absent = _outcome(on_off([0.01, 0.03, -0.02, -0.04], [1, 1, 0, 0]), p=0.5)
    line = absent.result_summary()
    assert "edge present" not in line and line.count("edge absent") == 1


# --- the fold ---------------------------------------------------------------

def _row(tid, inst, summary, event="RESOLVED"):
    return {"event": event, "trial_id": tid, "instrument_bar_size": f"{inst} 1d",
            "result_summary": summary}


def test_plant_e_short_leg_only_patch_folds_to_zero_and_mixed_is_pooled():
    from adaptive_apex.prospecting.long_leg import patch_long_leg
    rows = [
        _row("SCREEN-A-1", "A", "edge present: on -2.0 vs off -30.0 bps/day, dev only"),
        _row("SCREEN-A-2", "A", "edge present: on -1.0 vs off -20.0 bps/day, dev only"),
        _row("SCREEN-B-1", "B", "edge present: on 30.0 vs off -10.0 bps/day, dev only"),
        _row("SCREEN-B-2", "B", "edge present: on 10.0 vs off -30.0 bps/day, dev only"),
    ]
    got = patch_long_leg(rows, {"A": "pa", "B": "pb"}.get)
    assert got["pa"].share == 0.0 and got["pa"].short_only == 2
    assert got["pb"].share == pytest.approx(20.0 / 40.0)  # pooled: 20 / (20 + 20)
    assert _idx(_ev(long_leg_share=got["pa"].share)).value == 0.0


def test_twin_e_unmeasured_absent_and_unknown_are_never_a_number():
    from adaptive_apex.prospecting.long_leg import patch_long_leg
    rows = [
        # calibrated present line without legs: UNMEASURED
        _row("SCREEN-C-1", "C", "p=0.01 (...) edge present at level 0.050: x; "
                                "on-off 5.00 bps/day (reported, not the verdict)"),
        # absent screens and non-screen trials do not count
        _row("SCREEN-C-2", "C", "edge absent: on -3.0 vs off 4.0 bps/day, dev only"),
        _row("PILOT-C-1", "C", "edge present: on -3.0 vs off -9.0 bps/day"),
        # an instrument outside the universe is left out
        _row("SCREEN-Z-1", "Z", "edge present: on -3.0 vs off -9.0 bps/day"),
    ]
    got = patch_long_leg(rows, {"C": "pc"}.get)
    assert set(got) == {"pc"}
    assert got["pc"].share is None and got["pc"].present == 1
    assert "UNMEASURED" in got["pc"].basis


def test_twin_e_the_newest_resolution_of_a_trial_wins():
    from adaptive_apex.prospecting.long_leg import patch_long_leg
    rows = [
        _row("SCREEN-D-1", "D", "edge present: on 10.0 vs off 5.0 bps/day"),
        _row("SCREEN-D-1", "D", "edge present: on -1.0 vs off -9.0 bps/day"),
    ]
    assert patch_long_leg(rows, lambda i: "pd")["pd"].share == 0.0


def test_leg_share_against_flat_not_the_mean():
    """The decomposition (note section 1): long leg = on over FLAT."""
    from adaptive_apex.prospecting.long_leg import leg_share, pooled_share, LongLegMisuse
    assert leg_share(0.0, -5.0) == 0.0          # on <= 0: short-leg-only
    assert leg_share(12.0, 4.0) == 1.0          # off >= 0: nothing short
    assert leg_share(30.0, -10.0) == pytest.approx(0.75)
    with pytest.raises(LongLegMisuse):
        pooled_share([])


def test_plant_f_the_producer_feeds_every_patch_the_index_builds():
    """PLANT: on HEAD `run_prospecting` built every PatchEvidence without a
    long-leg share, so the fold above would reach no index value. Read from
    the source by AST, the PatchEvidence call itself."""
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts" / "run_prospecting.py"
           ).read_text(encoding="utf-8")
    calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "PatchEvidence"]
    assert calls, "run_prospecting builds no PatchEvidence"
    for c in calls:
        assert "long_leg_share" in {k.arg for k in c.keywords}
    assert "patch_long_leg(" in src
