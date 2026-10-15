"""CL-219 (F08): KC4's bar, counted across the RULES tried on one instrument.

The door is `adaptive_apex/research/cross_rule_door.py` over
`hansen_spa.spa_candidate_test`; the design it implements (D2) was chosen by
the pre-registered `scripts/mc_cl219_design.py` (two rounds, two seeds); the
shipped module is gated end to end by `scripts/mc_cl219_cross_rule_kc4.py`.
Each test pins one claim the module makes about itself.
"""

from __future__ import annotations

import pathlib
import random
import re

import pytest

pytest.importorskip("numpy")

from adaptive_apex.research import cross_rule_door as X  # noqa: E402
from adaptive_apex.research import hansen_spa as HS  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]


def _series(n, mean, seed, sd=0.01):
    rng = random.Random(seed)
    return [rng.gauss(mean, sd) for _ in range(n)]


def _judge_body():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    return src, src[i:src.index("\ndef ", i + 10)]


# ------------------------------------------------ one bootstrap, two readers
@pytest.mark.parametrize("m,n,seed", [(3, 120, 1), (6, 200, 2), (4, 250, 3)])
def test_p_global_is_spa_tests_p_consistent(m, n, seed):
    """The docstring's pin: `p_global` EQUALS `spa_test`'s `p_consistent` on
    the same pool, draws and seed. If they disagree the new function is wrong."""
    cand = _series(n, 0.0008, seed)
    pool = {f"m{j}": _series(n, 0.0004 * (j % 3), seed * 10 + j) for j in range(m)}
    a = HS.spa_test(candidate="c", candidate_returns=cand, pool_returns=pool,
                    block_length=5.0, resamples=200, seed=seed)
    b = HS.spa_candidate_test(candidate="c", candidate_returns=cand,
                              pool_returns=pool, block_length=5.0,
                              resamples=200, seed=seed)
    assert b.p_global == pytest.approx(a.p_consistent, abs=1e-12)


def test_the_candidates_p_is_never_below_the_global_p():
    """Step-SPA's first step: its rejections are a subset of the global test's."""
    for s in range(6):
        cand = _series(200, 0.0005 * (s % 3), 100 + s)
        pool = {f"m{j}": _series(200, 0.0012 if j == 0 else 0.0, 200 + s * 7 + j)
                for j in range(4)}
        r = HS.spa_candidate_test(candidate="c", candidate_returns=cand,
                                  pool_returns=pool, block_length=5.0,
                                  resamples=200, seed=s)
        assert r.p_candidate >= r.p_global


def test_a_null_rule_does_not_ride_another_rules_edge():
    """D1's measured failure, held here: another rule's strong edge makes the
    GLOBAL p small; the null candidate's own p stays large and the door FAILS."""
    n = 400
    cand = _series(n, 0.0, 11)
    edge = {"other|edge": [(f"d{i}", r) for i, r in enumerate(_series(n, 0.004, 12))]}
    v = X.evaluate(candidate="c", candidate_dev=cand,
                   own_grid_dev={"g1": _series(n, 0.0, 13)},
                   rules=X.RulePool({k: [r for _, r in s] for k, s in edge.items()}),
                   alpha=0.05, block_length=5.0, resamples=300, seed=7)
    assert v.p_global <= 0.05 < v.p_candidate
    assert v.state == X.FAILED
    assert X.apply(v, True) == (False, X.apply(v, True)[1]) and X.apply(v, True)[1]


def test_a_real_edge_on_the_candidate_passes():
    n = 500
    v = X.evaluate(candidate="c", candidate_dev=_series(n, 0.005, 21),
                   own_grid_dev={"g": _series(n, 0.0, 22)},
                   rules=X.RulePool({"other|x": _series(n, 0.0, 23)}),
                   alpha=0.05, block_length=5.0, resamples=300, seed=7)
    assert v.state == X.PASSED and X.apply(v, True) == (True, "")


def test_the_candidate_may_not_sit_in_its_own_pool():
    with pytest.raises(HS.SPAMisuse):
        HS.spa_candidate_test(candidate="c", candidate_returns=[0.0] * 50,
                              pool_returns={"c": [0.0] * 50}, block_length=5.0,
                              resamples=100, seed=1)


# ------------------------------------------------ what the door counts
def test_unseen_looks_split_the_level_by_weighted_bonferroni():
    assert X.split_level(0.05, 10, 0) == pytest.approx(0.05)
    assert X.split_level(0.05, 10, 10) == pytest.approx(0.025)
    with pytest.raises(X.CrossRuleMisuse):
        X.split_level(1.5, 3, 0)


def test_prior_looks_alone_consult_the_door_at_a_lower_level():
    """CL-11 (4): the library's earlier looks count even when no other rule is
    admitted; the level falls, the method is unchanged."""
    v = X.evaluate(candidate="c", candidate_dev=_series(300, 0.0, 31),
                   own_grid_dev={"g": _series(300, 0.0, 32)},
                   rules=X.RulePool({}, prior_looks=6),
                   alpha=0.05, block_length=5.0, resamples=200, seed=7)
    assert v.state in (X.PASSED, X.FAILED)
    assert v.level == pytest.approx(0.05 * 2 / 8)
    assert v.prior_looks == 6


def test_nothing_across_rules_leaves_r_kill_4s_door_alone():
    """Break test 2026-10-14: with no other rule, unseen look or earlier look,
    the door must not re-cut KC4 — it is NOT CONSULTED and moves nothing."""
    v = X.evaluate(candidate="c", candidate_dev=_series(300, 0.0, 41),
                   own_grid_dev={"g": _series(300, 0.002, 42)},
                   rules=X.RulePool({}), alpha=0.05, block_length=5.0,
                   resamples=200, seed=7)
    assert v.state == X.NOT_CONSULTED and not v.gates
    assert X.apply(v, True) == (True, "")


def test_an_unseen_rule_is_named_and_counted_never_dropped():
    v = X.evaluate(candidate="c", candidate_dev=_series(300, 0.0, 51),
                   own_grid_dev={"g": _series(300, 0.0, 52)},
                   rules=X.RulePool({}, unseen=(("fam|a=1", "no candidate"),)),
                   alpha=0.05, block_length=5.0, resamples=200, seed=7)
    assert v.rules_unseen == (("fam|a=1", "no candidate"),)
    assert v.level == pytest.approx(0.05 * 2 / 3)


# ------------------------------------------------ the door lowers, never raises
def test_apply_only_lowers_final():
    fail = X.CrossRuleVerdict(X.FAILED, 0.4, 0.01, 0.05, 0.05, 3, (), (), 0,
                              None, X.POLICY_GATE, "r")
    cant = X.CrossRuleVerdict(X.CANNOT_EVALUATE, None, None, None, 0.05, 0, (),
                              (), 0, None, X.POLICY_GATE, "r")
    rec = X.CrossRuleVerdict(X.FAILED, 0.4, 0.01, 0.05, 0.05, 3, (), (), 0,
                             None, X.POLICY_RECORD, "r")
    assert X.apply(fail, False) == (False, "")
    assert X.apply(fail, True)[0] is False
    assert X.apply(cant, True)[0] is False          # a bar not computed is not cleared
    assert X.apply(rec, True) == (True, "")          # RECORD reverts in one word


def test_the_policy_is_gate_and_ratified():
    """R-F08-2 RATIFIED by Hussain 2026-10-15 (addendum 715), as a stated cost
    choice with two limits; renamed from the provisional pin by this build."""
    assert X.CROSS_RULE_POLICY == X.POLICY_GATE
    src = (REPO / "adaptive_apex" / "research" / "cross_rule_door.py").read_text(
        encoding="utf-8")
    assert "R-F08-2" in src and "RATIFIED" in src and "addendum 715" in src
    assert "PROVISIONAL" not in src


def test_determinism_one_seed_one_verdict():
    kw = dict(candidate="c", candidate_dev=_series(250, 0.001, 61),
              own_grid_dev={"g": _series(250, 0.0, 62)},
              rules=X.RulePool({"o|x": _series(250, 0.0, 63)}), alpha=0.05,
              block_length=5.0, resamples=200, seed=9)
    assert X.evaluate(**kw).as_record() == X.evaluate(**kw).as_record()


# ------------------------------------------------ the live wiring (static)
def test_the_judge_refuses_a_pool_the_loop_could_not_build():
    """Break test 2026-10-14: a raised pool reached the judge as None and was
    waved through. The loop now hands on PoolUnavailable and the judge maps it
    to CANNOT_EVALUATE, which refuses under GATE."""
    src, body = _judge_body()
    assert "isinstance(cross_rule, _xrd.PoolUnavailable)" in body
    i = src.index("def run_cell_pipeline(")
    pipe = src[i:src.index("\ndef ", i + 10)]
    seg = pipe[pipe.index("_xr_pool = cross_rule_pool("):]
    seg = seg[:seg.index("final, row = judge_survivor(")]
    assert "PoolUnavailable(" in seg and "_xr_pool = None" not in seg
    assert "cross_rule=_xr_pool" in pipe


def test_the_cross_rule_line_reads_only_the_door_and_final():
    _, body = _judge_body()
    lines = [ln.strip() for ln in body.splitlines() if "_xrd.apply(" in ln]
    assert lines == ["final, _xr_note = _xrd.apply(_xr, final)"]
    for token in ("_sel", "selection_overfit", "pbo", "g2"):
        assert token not in lines[0]
    assert '"kc4_cross_rule": _xr.as_record()' in body
    # and it sits AFTER the ruled guard, BEFORE CL-140's clamp
    assert (body.index('final = state == "PASSED" and kc4')
            < body.index(lines[0]) < body.index("hdx.clamp("))


def test_the_pool_is_the_planned_set_never_the_survivors():
    """Round 2's finding: a pool of only the rules that reached the judge
    breached KC4's rate. The pool builder walks the plan's EFFECTS, not the
    pass's judged or done set."""
    src, _ = _judge_body()
    i = src.index("def cross_rule_pool(")
    body = src[i:src.index("\ndef ", i + 10)]
    assert "for _eff, fam in EFFECTS:" in body
    for token in ("done", "pool_ids", "judged"):
        assert not re.search(rf"\b{token}\b", body.split('"""', 2)[2]), token
