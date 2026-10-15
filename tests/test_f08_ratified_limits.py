"""R-F08-2's two limits, ruled with the GATE under ledger addendum 715.

(i) earlier looks are weighted by EFFECTIVE BREADTH — at the tail the level
reads, bounded by Slepian's inequality at the visible grid's least
correlated pair; (ii) a refusal the instrument's buy-and-hold explains is
RECORDED as DRIFT-REFUSED and decides nothing. The re-open reading
(own-grid KC4 pass rate above 0.22) is `own_grid_pass_rate`. The gate is
`scripts/mc_f08_ratified_limits.py`. Each test pins one claim.
"""

from __future__ import annotations

import math
import pathlib
import random

import pytest

pytest.importorskip("numpy")

from adaptive_apex.research import cross_rule_door as X  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]


def _series(n, mean, seed, sd=0.01):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def _corr_grid(k, n, rho, seed):
    rng = random.Random(seed)
    f = [rng.gauss(0, 1) for _ in range(n)]
    return {f"g{j}": [0.01 * (math.sqrt(rho) * f[t] + math.sqrt(1 - rho) * rng.gauss(0, 1))
                      for t in range(n)] for j in range(k)}


# ------------------------------------------------ (i) effective breadth
def test_independent_looks_count_at_face_value():
    total, effs = X.effective_looks(0.05, 10, [(6, 0.0)])
    assert effs[0] == pytest.approx(6.0, abs=0.06)      # Sidak ~ Bonferroni


def test_correlated_looks_count_fewer_but_never_below_one_or_above_k():
    _, (e30,) = X.effective_looks(0.05, 10, [(30, 0.85)])
    assert 1.0 <= e30 < 30
    assert e30 == pytest.approx(6.31, abs=0.05)         # measured, the gate's I1 world
    _, (e1,) = X.effective_looks(0.05, 10, [(1, 0.99)])
    assert e1 == pytest.approx(1.0)


def test_the_shares_sum_to_exactly_alpha():
    """The fixed point: each block's share is P(any crosses) at the per-look
    level, and the whole family's union bound is alpha."""
    alpha, fixed = 0.05, 9
    total, effs = X.effective_looks(alpha, fixed, [(30, 0.85), (6, 0.4)])
    a = alpha / total
    q = X._N.inv_cdf(1 - a)
    shares = fixed * a + sum(X.p_any_crosses(k, r, q) for k, r in ((30, 0.85), (6, 0.4)))
    assert shares == pytest.approx(alpha, rel=1e-6)


def test_more_correlation_never_counts_more_looks():
    effs = [X.effective_looks(0.05, 10, [(20, r)])[1][0] for r in (0.0, 0.3, 0.6, 0.9)]
    assert effs == sorted(effs, reverse=True)


def test_the_tail_count_is_not_the_participation_ratio():
    """PR (R-F24-1's breadth statistic) under-counts at the tail: 30 looks at
    rho 0.85 are 1.4 by PR and about 6.3 at the level. The gate's PR plant is
    RED on the family-wise rate."""
    k, rho = 30, 0.85
    pr = k / (1 + (k - 1) * rho * rho)
    _, (e,) = X.effective_looks(0.05, 10, [(k, rho)])
    assert pr < 1.5 and e > 4 * pr


def test_rho_floor_is_the_least_correlated_pair_at_its_lower_bound():
    g = _corr_grid(5, 750, 0.8, 1)
    r = X.rho_floor(g)
    assert 0.6 < r < 0.8
    assert X.rho_floor({"a": [0.0] * 50, "b": _series(50, 0, 2)}) is None   # constant
    assert X.rho_floor({"a": _series(50, 0, 3)}) is None                    # one series
    assert X.rho_floor(_corr_grid(4, 750, 0.0, 4)) == 0.0                   # clamped


def test_prior_looks_by_family_raise_the_level_against_a_raw_count():
    dev = _series(300, 0.0, 11)
    grid = _corr_grid(5, 300, 0.85, 12)
    raw = X.evaluate(candidate="c", candidate_dev=dev, own_grid_dev={"g": grid["g0"]},
                     rules=X.RulePool({}, prior_looks=30),
                     alpha=0.05, block_length=5.0, resamples=200, seed=7)
    eff = X.evaluate(candidate="c", candidate_dev=dev, own_grid_dev={"g": grid["g0"]},
                     rules=X.RulePool({}, prior_looks=30,
                                      prior_by_family=(("fam", 30),),
                                      prior_grids={"fam": grid}),
                     alpha=0.05, block_length=5.0, resamples=200, seed=7)
    assert raw.level == pytest.approx(0.05 * 2 / 32)
    assert eff.level > raw.level
    rec = eff.as_record()
    assert rec["prior_breadth"][0]["family"] == "fam"
    assert rec["prior_breadth"][0]["effective"] < 30
    assert rec["unseen_raw"] == 30 and rec["unseen_effective"] < 30


def test_a_family_without_a_grid_counts_its_looks_raw_and_says_so():
    v = X.evaluate(candidate="c", candidate_dev=_series(300, 0.0, 21),
                   own_grid_dev={"g": _series(300, 0.0, 22)},
                   rules=X.RulePool({}, prior_looks=6, prior_by_family=(("fam", 6),)),
                   alpha=0.05, block_length=5.0, resamples=200, seed=7)
    assert v.level == pytest.approx(0.05 * 2 / 8)
    assert "counted raw" in v.as_record()["prior_breadth"][0]["note"]


def test_a_split_above_the_total_is_misuse():
    with pytest.raises(X.CrossRuleMisuse):
        X.evaluate(candidate="c", candidate_dev=_series(100, 0, 1),
                   own_grid_dev={"g": _series(100, 0, 2)},
                   rules=X.RulePool({}, prior_looks=2, prior_by_family=(("f", 3),)),
                   alpha=0.05, block_length=5.0, resamples=100, seed=7)


# ------------------------------------------------ (ii) DRIFT-REFUSED
def test_a_long_only_rule_on_a_drifting_instrument_is_explained_by_drift():
    bh = _series(500, 0.001, 31)
    rng = random.Random(32)
    pos = [1.0 if rng.random() < 0.8 else 0.0 for _ in bh]
    cand = [p * r for p, r in zip(pos, bh)]
    d = X.drift_explanation(cand, bh)
    assert d["state"] == "MEASURED" and d["explains"]
    assert d["drift_share"] >= X.DRIFT_SHARE_MIN


def test_a_timing_edge_on_a_flat_instrument_is_not_drift():
    rng = random.Random(41)
    bh = [rng.gauss(0.0, 0.01) for _ in range(500)]
    bh = [r - sum(bh) / len(bh) for r in bh]             # mean exactly zero
    cand = [abs(r) * 0.6 + rng.gauss(0, 0.004) for r in bh]
    assert not X.drift_explanation(cand, bh)["explains"]


def test_drift_is_unmeasured_when_misaligned_never_refused_by_default():
    assert X.drift_explanation([0.1, 0.2, 0.3], [0.1, 0.2])["state"] == X.UNMEASURED


def test_the_class_is_recorded_on_a_refusal_and_decides_nothing():
    bh = _series(300, 0.0005, 51)
    cand = [0.9 * r for r in bh]
    grid = {f"g{j}": [0.9 * r + random.Random(60 + j).gauss(0, 0.001) for r in bh]
            for j in range(3)}
    # other rules that carry the same drift and a stronger edge on top, so the
    # candidate's own mean is not the pool's maximum: a sure refusal
    rules = X.RulePool({f"o|{j}": [r + 0.004 + random.Random(70 + j).gauss(0, 0.002)
                                   for r in bh] for j in range(6)}, prior_looks=40)
    kw = dict(candidate="c", candidate_dev=cand, own_grid_dev=grid, rules=rules,
              alpha=0.05, block_length=5.0, resamples=200, seed=7)
    with_bh = X.evaluate(**kw, buy_and_hold_dev=bh)
    without = X.evaluate(**kw)
    assert with_bh.state == without.state == X.FAILED
    assert with_bh.p_candidate == without.p_candidate
    assert with_bh.refusal_class == X.DRIFT_REFUSED
    assert without.refusal_class == X.UNMEASURED
    assert X.apply(with_bh, True)[0] is False
    assert "[DRIFT-REFUSED]" in X.apply(with_bh, True)[1]


def test_a_pass_carries_no_refusal_class():
    v = X.evaluate(candidate="c", candidate_dev=_series(400, 0.004, 81),
                   own_grid_dev={"g": _series(400, 0.0, 82)},
                   rules=X.RulePool({"o|x": _series(400, 0.0, 83)}),
                   alpha=0.05, block_length=5.0, resamples=200, seed=7,
                   buy_and_hold_dev=_series(400, 0.0, 84))
    assert v.state == X.PASSED and v.refusal_class is None


# ------------------------------------------------ the re-open reading
def test_own_grid_pass_rate_reopens_above_022_only():
    rows = [{"kc4_pass": True}] * 22 + [{"kc4_pass": False}] * 78 + [{}]
    r = X.own_grid_pass_rate(rows)
    assert r["rate"] == pytest.approx(0.22) and not r["reopens"] and r["skipped"] == 1
    r = X.own_grid_pass_rate([{"kc4_pass": True}] * 23 + [{"kc4_pass": False}] * 77)
    assert r["reopens"]
    assert X.REOPEN_OWN_GRID_PASS_RATE == 0.22


# ------------------------------------------------ the live wiring (static)
def _src():
    return (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def test_the_judge_passes_grids_and_buy_and_hold_to_the_door():
    src = _src()
    i = src.index("def judge_survivor(")
    body = src[i:src.index("\ndef ", i + 10)]
    seg = body[body.index("_xr = _xrd.evaluate("):body.index("except Exception as exc", body.index("_xr = _xrd.evaluate("))]
    assert "prior_by_family=" in seg and "prior_grids=_xgrids" in seg
    assert "buy_and_hold_dev=_bh_dev" in seg
    assert "_xgrids = {family: {**pool_rets, sid: dev}}" in body


def test_the_pool_builder_splits_prior_looks_by_family_after_the_aux_registration():
    src = _src()
    i = src.index("def cross_rule_pool(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "prior_by_family=tuple(by_fam)" in body and "prior_grids=grids" in body
    assert body.index('rs.register_aux(f"vol.{sym}"') < body.index("fs.scoped_grid(")
