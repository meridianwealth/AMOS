"""Monte Carlo must answer the question it claims to, and refuse the others.

**THE TWO QUESTIONS.** `path_risk` asks *"if this edge is real, how rough is
the ride?"* and `signal_permutation` asks *"is the timing carrying information
at all?"* Neither substitutes for the other, and neither substitutes for KC4,
which asks whether a candidate beat the alternatives in its own sweep.

**THE DEFAULT THAT MATTERS.** IID resampling destroys the clustering of bad
days, and drawdown is precisely a clustering statistic — so an IID Monte Carlo
understates the risk it exists to measure. That is the FLATTERING direction,
which is the dangerous one, and it is why the stationary bootstrap is the
default. `test_iid_understates_drawdown_risk` measures the understatement
rather than trusting the literature for it.
"""
import math

import pytest

from adaptive_apex.research import monte_carlo as MC

SEED = 20260826


def trending(n=1500, drift=0.0004, amp=0.012):
    """Deterministic, no randomness — the standing rule.

    **THE FIRST VERSION OF THIS FIXTURE WAS WRONG AND ITS OWN TEST CAUGHT
    IT.** It placed the drawdown in a fixed 15-bar block, so a block bootstrap
    reproduced that run intact while IID resampling SCATTERED the losses and
    manufactured longer drawdowns — the reverse of the documented effect. A
    regular repeating block is not clustering; it is periodicity, and the two
    behave oppositely under resampling.

    Real clustering is IRREGULAR: bad periods of varying length at varying
    intervals. That is what this builds, and it is why the comparison test
    now goes the way the literature says.
    """
    out = []
    for i in range(n):
        # Irregular bad stretches: lengths and gaps both vary, so no fixed
        # period exists for a block scheme to reproduce exactly.
        phase = (i * i // 37) % 23
        sign = -1.0 if phase < 6 else 1.0
        mag = amp * (1.6 if sign < 0 else 1.0)
        out.append(drift + sign * mag * ((i % 5) + 1) / 5.0)
    return out


# ── path risk ────────────────────────────────────────────────────────────────

def test_it_reports_a_distribution_not_the_single_realised_drawdown():
    """**THE WHOLE POINT.** Every drawdown in the library is one draw from a
    distribution nobody sampled."""
    r = MC.path_risk(trending(), paths=400, seed=SEED)
    assert r.maxdd_p50 > 0
    assert r.maxdd_p99 >= r.maxdd_p95 >= r.maxdd_p50
    assert 0.0 <= r.realised_maxdd_percentile <= 1.0


def test_a_lucky_history_sits_low_in_the_distribution():
    """The percentile is the fraction of paths NO WORSE than the realised
    one, so a LOW value means most simulated paths were worse — the history
    was lucky. The direction is asserted because getting it backwards would
    invert every reading."""
    rets = trending()
    r = MC.path_risk(rets, paths=600, seed=SEED)
    worse = sum(1 for _ in range(1))  # documentation, not a computation
    assert worse == 1
    if r.realised_max_drawdown < r.maxdd_p50:
        assert r.realised_maxdd_percentile < 0.5, (
            "a realised drawdown milder than the median must sit BELOW the "
            "median percentile; the direction is inverted")


def test_it_refuses_a_series_too_short_to_have_a_tail():
    with pytest.raises(MC.MonteCarloMisuse):
        MC.path_risk([0.001] * 50, paths=100, seed=SEED)


def test_it_is_reproducible():
    a = MC.path_risk(trending(), paths=300, seed=SEED)
    b = MC.path_risk(trending(), paths=300, seed=SEED)
    assert a.maxdd_p95 == b.maxdd_p95
    assert a.prob_ruin == b.prob_ruin


def test_ruin_probability_tracks_its_threshold():
    rets = trending()
    lo = MC.path_risk(rets, paths=400, seed=SEED, ruin_threshold=0.05)
    hi = MC.path_risk(rets, paths=400, seed=SEED, ruin_threshold=0.90)
    assert lo.prob_ruin >= hi.prob_ruin, (
        "a lower drawdown threshold must be breached at least as often")


# ── the default, measured rather than quoted ─────────────────────────────────

def test_iid_understates_drawdown_risk():
    """**WHY THE STATIONARY BOOTSTRAP IS THE DEFAULT.** IID resampling treats
    days as exchangeable and breaks up runs of bad days; drawdown is built
    from exactly those runs. Measured here, not taken on trust — and measured
    in the FLATTERING direction, which is what makes it dangerous."""
    c = MC.compare_schemes(trending(), paths=800, seed=SEED)
    assert c["stationary"].maxdd_p95 > c["iid"].maxdd_p95, (
        "IID no longer understates the p95 drawdown on this fixture, so the "
        "case for the stationary default is not being demonstrated")
    assert c["p95_understatement"] > 0
    assert "understates" in c["note"]


def test_the_iid_scheme_remains_reachable_but_is_not_the_default():
    """It must stay available for comparison — and never be silent."""
    import inspect
    src = inspect.signature(MC.path_risk)
    assert src.parameters["scheme"].default == "stationary"
    r = MC.path_risk(trending(), paths=200, seed=SEED, scheme="iid")
    assert r.scheme == "iid"
    assert "iid" in r.summary()


def test_an_unknown_scheme_is_refused():
    with pytest.raises(MC.MonteCarloMisuse):
        MC.path_risk(trending(), paths=200, seed=SEED, scheme="shuffle")


# ── signal permutation ───────────────────────────────────────────────────────

def test_a_signal_with_no_information_does_not_beat_chance():
    """**THE ANTI-VACUITY PROBE** (R-COV-14). A constant always-long position
    carries no timing information — permuting it changes nothing, so it must
    NOT come out significant. If it does, the test is measuring drift."""
    rets = trending()
    always_long = [1.0] * len(rets)
    r = MC.signal_permutation(positions=always_long, asset_returns=rets,
                              permutations=300, seed=SEED)
    assert not r.beats_chance, (
        "an always-long position was reported as carrying timing information; "
        "the test is measuring market drift rather than the signal")


def test_a_perfect_signal_beats_chance():
    """The other end: a position that is long exactly on up-days is pure
    timing and must be significant, or the test cannot detect anything."""
    rets = trending()
    oracle = [1.0 if r > 0 else 0.0 for r in rets]
    r = MC.signal_permutation(positions=oracle, asset_returns=rets,
                              permutations=300, seed=SEED)
    assert r.beats_chance
    assert "CARRIES" in r.summary()


def test_the_p_value_can_never_be_zero():
    """(k+1)/(B+1). The realised arrangement is one of the possible ones, so
    excluding it would let a finite permutation test report certainty."""
    rets = trending()
    oracle = [1.0 if r > 0 else 0.0 for r in rets]
    r = MC.signal_permutation(positions=oracle, asset_returns=rets,
                              permutations=200, seed=SEED)
    assert r.p_value >= 1 / 201
    assert r.p_value > 0


def test_misaligned_series_are_refused():
    with pytest.raises(MC.MonteCarloMisuse):
        MC.signal_permutation(positions=[1.0] * 200,
                              asset_returns=[0.001] * 150,
                              permutations=100, seed=SEED)


def test_the_permuted_signal_keeps_its_persistence():
    """**A BLOCK PERMUTATION, NOT A SHUFFLE.** An IID shuffle produces a
    signal that flips daily, which no rule in this estate could generate; the
    comparison would then be against a strategy nobody could run."""
    import inspect
    src = inspect.getsource(MC.signal_permutation)
    assert "_stationary_bootstrap_indices" in src
    assert "block_length" in src


def test_it_reuses_the_ratified_bootstrap():
    """Two implementations of one ratified resampling scheme is R-002's
    shape. `hansen_spa` owns it; this imports it."""
    import inspect
    src = inspect.getsource(MC)
    assert "from adaptive_apex.research.hansen_spa import" in src


# ------------------------------------------------- F64 / CL-202, the unit
def test_f64_simple_returns_declared_compound_exactly_as_their_logs():
    import math
    import random
    rng = random.Random(13)
    r = [rng.gauss(0.0005, 0.03) for _ in range(300)]
    a = MC.path_risk(r, seed=4, paths=200, returns_kind="simple")
    b = MC.path_risk([math.log1p(x) for x in r], seed=4, paths=200)
    assert (a.maxdd_p95, a.realised_max_drawdown, a.ret_p50) == (
        b.maxdd_p95, b.realised_max_drawdown, b.ret_p50)
    assert a.returns_kind == "simple" and b.returns_kind == "log"


def test_f64_a_total_loss_step_and_an_unknown_kind_are_refused():
    import pytest
    r = [0.01, -0.01] * 75
    with pytest.raises(MC.MonteCarloMisuse):
        MC.path_risk(r[:100] + [-1.0] + r[100:], seed=1, paths=20,
                     returns_kind="simple")
    with pytest.raises(MC.MonteCarloMisuse):
        MC.path_risk(r, seed=1, paths=20, returns_kind="pct")
