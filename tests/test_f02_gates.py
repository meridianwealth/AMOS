"""F02 `GATES-THAT-CANNOT-FAIL` — the four ruled builds and the two engineering repairs.

CL-01 (addendum 621): g2 RANKS and gates nothing — stamped on every record.
CL-02 (addendum 622): `drawdown_envelope` RETIRED (seven doors), still
    computed, and its re-raise registered as R-CL-31 (PENDING_TRIGGER).
CL-03 (addendum 623): the stale share at 0.25, in SHADOW.
CL-128: a "never" MinTRL FAILS on its own branch; the persisted pair is the
    one the decision-path reader needs.
Plus the latent `haircut_sharpe` raise the cluster's gate found.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.research import robustness_gate as rg


def _gate(**overrides):
    base = dict(observations=1000, min_track_record=300.0, plateau_passed=True,
                median_lag_bars=0.0, median_hold_bars=10.0,
                resampled_p95_drawdown=0.10, drawdown_limit=0.25,
                cost_sr_per_year=0.05, family_cost_ceiling=0.13,
                kc1_pass=True, kc1_ratio=1.5, kc2_pass=True, kc2_ratio=0.8,
                kc3_pass=True)
    base.update(overrides)
    return rg.assemble(**base)


# ───────────────────────────────────────────── CL-02: seven doors, one retired
def test_gate_one_has_the_seven_ruled_doors_in_order():
    assert tuple(d.name for d in _gate().doors) == rg.GATE_ONE_DOORS
    assert len(rg.GATE_ONE_DOORS) == 7
    assert "drawdown_envelope" not in rg.GATE_ONE_DOORS
    assert "drawdown_envelope" in rg.RETIRED_DOORS


@pytest.mark.parametrize("p95,limit", [(0.9, 0.1), (None, None), (0.1, None)])
def test_the_retired_door_cannot_move_the_gate(p95, limit):
    """Whatever the drawdown reads — would-fail, unavailable — gate 1 passes."""
    v = _gate(resampled_p95_drawdown=p95, drawdown_limit=limit)
    assert v.state is rg.DoorState.PASSED


def test_the_retired_door_is_still_computed_and_says_it_is_retired():
    v = _gate(resampled_p95_drawdown=0.30, drawdown_limit=0.25)
    (d,) = v.retired_doors
    assert d.state is rg.DoorState.FAILED          # what it WOULD have read
    assert d.value == 0.30 and d.threshold == 0.25
    assert "retired by addendum 622" in d.reason and "R-CL-31" in d.reason
    rec = rg.door_records(v.retired_doors)["drawdown_envelope"]
    assert rec["branch"].startswith("retired_")


def test_f28_bad_luck_dial_still_reads_the_retired_record():
    """R-CL-12's fifth dial would go dark if the record were deleted."""
    from adaptive_apex.research import creation_feedback as cf
    v = _gate(resampled_p95_drawdown=0.17)
    block = cf.f28_block(capture_per_trip_bps=None,
                         g1_doors=tuple(v.doors) + tuple(v.retired_doors))
    assert block["bad_luck_dial_drawdown"] == 0.17


def test_the_reraise_is_registered_as_a_pending_trigger_and_is_not_due():
    from adaptive_apex.governance import ruling_register as rr
    q = rr.by_id("R-CL-31")
    assert q is not None and q.status is rr.RulingStatus.PENDING_TRIGGER
    assert not q.binds
    assert "bought up when we set the real limit" in q.text
    assert rr.drawdown_reraise_due() == ()


def test_the_reraise_fires_on_a_ruled_loss_limit_and_not_on_a_config_figure():
    """PROOF THE TRIGGER BITES — constructed, never registered."""
    from adaptive_apex.governance import ruling_register as rr
    limit = rr.Ruling(ruling_id="R-LOSS-1", ratified_on="2026-10-08",
                      ratified_by="(constructed in a test)",
                      text="The book never accepts a loss beyond X% of capital.",
                      basis="planted")
    assert rr.drawdown_reraise_due(rr.RULINGS + (limit,)) == ("R-LOSS-1",)
    # an unratified QUESTION in the family does not fire it
    question = rr.Ruling(ruling_id="R-LOSS-2", ratified_on="2026-10-08",
                         ratified_by="x", status=rr.RulingStatus.PENDING_TRIGGER,
                         trigger_condition="planted",
                         text="OPEN QUESTION: what is the book's loss limit?")
    assert rr.drawdown_reraise_due(rr.RULINGS + (question,)) == ()


def test_the_dossier_does_not_require_a_retired_door():
    """l_emitter's ROBUST group read 0 on every post-retirement pass."""
    from adaptive_apex.reporting import l_emitter as le
    import inspect
    src = inspect.getsource(le)
    assert "RETIRED_DOORS" in src


# ───────────────────────────────────────────── CL-03: stale share in shadow
def _lag(stale, regime):
    from adaptive_apex.research.regime_lag import LagMeasurement
    return LagMeasurement(lags=(0,), unresolved=0, transitions=1,
                          median_lag=0.0, mean_lag=0.0, worst_lag=0,
                          stale_bars=stale, regime_bars=regime)


@pytest.mark.parametrize("stale,regime,expect", [
    (24, 100, False), (25, 100, False), (26, 100, True), (0, 0, None)])
def test_the_shadow_reads_the_ruled_bound_and_gates_nothing(stale, regime, expect):
    from adaptive_apex.research.regime_lag import (
        STALE_SHARE_BOUND, stale_share_shadow)
    rec = stale_share_shadow(_lag(stale, regime))
    assert STALE_SHARE_BOUND == 0.25
    assert rec["gates"] is False
    assert rec["would_reject"] is expect


def test_an_unmeasured_cell_is_none_not_a_pass():
    from adaptive_apex.research.regime_lag import stale_share_shadow
    rec = stale_share_shadow(None)
    assert rec["value"] is None and rec["would_reject"] is None


def test_the_median_door_is_untouched_by_the_shadow():
    """Addendum 623: 'the median test stays as it is' until a later ruling."""
    v = _gate(median_lag_bars=0.0, median_hold_bars=10.0)
    (lag,) = [d for d in v.doors if d.name == "regime_lag"]
    assert lag.branch == "median_lag" and lag.state is rg.DoorState.PASSED


def test_the_loop_measures_the_shadow_on_the_dev_window_and_never_raises():
    import scripts.loop_background as lb
    series = [(f"2020-01-{i:04d}", 100.0 + (i % 37) - (i % 11)) for i in range(600)]
    rec = lb.stale_share_shadow_for("X.US", "1d", series)
    assert rec["gates"] is False and "dev window" in rec["basis"]
    bad = lb.stale_share_shadow_for("Y.US", "1d", [])
    assert bad["gates"] is False and bad["value"] is None


# ───────────────────────────────────────────── CL-128: the "never" branch
def test_a_never_mintrl_fails_on_its_own_branch():
    v = _gate(min_track_record=math.inf, mintrl_reason="holdout Sharpe <= 0")
    (d,) = [x for x in v.doors if x.name == "sample_sufficiency"]
    assert d.state is rg.DoorState.FAILED and d.branch == "never"
    assert "not a sample-length one" in d.reason
    assert v.state is rg.DoorState.FAILED          # no verdict moved


def test_the_never_record_keeps_the_pair_the_retry_gate_reads():
    """THE REFUTED REPAIR, pinned: a numeric (Sharpe, 0) pair would hand
    holdout_discipline a requirement of ZERO and open an immediate retry."""
    from adaptive_apex.research import holdout_discipline as hd
    v = _gate(min_track_record=math.inf)
    rec = rg.door_records(v.doors)["sample_sufficiency"]
    assert rec["threshold"] is None and rec["value"] == 1000.0
    assert hd._required_from(rec) == math.inf
    assert hd._required_from(dict(rec, threshold=0.0)) == 0.0   # the hazard


def test_the_attribution_reads_the_declared_branch():
    from adaptive_apex.research import sufficiency_attribution as sa
    v = _gate(min_track_record=math.inf)
    row = {"strategy_id": "S", "interval": "1d",
           "g1_doors": {d.name: d.state.value for d in v.doors},
           "g1_door_values": rg.door_records(v.doors)}
    assert sa.read_row(row).reading == sa.NEVER
    # the BRANCH alone carries it — the legacy substring is not needed
    row["g1_door_values"]["sample_sufficiency"]["reason"] = "reworded"
    assert sa.read_row(row).reading == sa.NEVER


# ───────────────────────────────────────────── CL-01: the ranking stamp
def _score(mu=0.001):
    import random
    from adaptive_apex.research.creation_score import compute
    rng = random.Random(7)
    return compute([rng.gauss(mu, 0.01) for _ in range(500)],
                   effective_trials=12, trial_sr_variance=0.002)


def test_g2_is_stamped_a_ranking_score_that_gates_nothing():
    g2 = _score()
    assert "RANKING" in g2.role and "addendum 621" in g2.role
    s = g2.stamp()
    assert s["gates"] is False and "N >= 30" in s["reopens_when"]


def test_the_judge_passes_whatever_the_score_reads():
    from adaptive_apex.research.judge import G4Record, G5Annotation, judge, g3_predicted_retention
    g1 = _gate()
    g3 = g3_predicted_retention(in_sample_score=1.0, out_of_sample_score=0.5)
    g4 = G4Record(correlation_to_book=None, book_size=0, trivially_passed=True)
    for mu in (-0.002, 0.0, 0.003):
        j = judge(g1=g1, g2=_score(mu), g3=g3, g4=g4,
                  g5=G5Annotation(edge_class="ts_momentum", historical_fade_rate=None))
        assert j.state is rg.DoorState.PASSED
        assert "RANKING score and gated nothing" in j.reason


def test_the_dsr_summary_no_longer_reads_as_a_verdict():
    from adaptive_apex.research.deflated_sharpe import deflate
    r = deflate(sharpe=0.1, observations=500, skewness=0.0, kurtosis=0.0,
                trials=10, trial_sr_variance=0.002, kurtosis_is_excess=True)
    assert "SIGNIFICANT" not in r.summary()
    assert "not a verdict" in r.summary()


# ───────────────────────────────────────────── the latent raise the gate found
@pytest.mark.parametrize("sr,t,n", [(0.42, 400, 10), (0.06, 30000, 20),
                                    (0.3, 30000, 5)])
def test_a_very_strong_holdout_no_longer_raises_out_of_the_score(sr, t, n):
    from adaptive_apex.research.creation_score import haircut_sharpe
    hsr, frac = haircut_sharpe(sharpe=sr, observations=t, trials=n)
    assert 0 < hsr <= sr and 0.0 <= frac < 1.0


def test_the_haircut_is_unchanged_wherever_it_used_to_answer():
    """A strict no-op on every input the old line answered."""
    from adaptive_apex.research.creation_score import haircut_sharpe
    from adaptive_apex.research.deflated_sharpe import _norm_cdf, _norm_ppf
    for sr, t, n in [(0.05, 400, 10), (0.2, 400, 10), (0.3, 400, 10),
                     (-0.2, 900, 3), (0.01, 5000, 40)]:
        scale = math.sqrt(t - 1)
        p_adj = min(2.0 * (1.0 - _norm_cdf(abs(sr) * scale)) * n, 1.0)
        old = 0.0 if p_adj >= 1.0 else _norm_ppf(1.0 - p_adj / 2.0) / scale
        assert haircut_sharpe(sharpe=sr, observations=t, trials=n)[0] == \
            math.copysign(old, sr)
