"""§46's minimums, applied — and the waivers they produce when unmet.

**THE FAILURE MODE THIS FILE IS WRITTEN AGAINST.** A shortlist function is
almost all collection logic, and a collection assertion that never meets a
violating member has not been exercised. Worse, the natural test — "a good set
passes" — is satisfied by a function that returns True unconditionally. So
every requirement below is checked in BOTH directions: a set that meets it and
a set constructed to fail it, asserting the waiver fires and carries a stated
consequence.

**ON THE §46 TENSION.** `test_the_stress_filter_can_lower_effective_count`
pins the conflict measured on 2026-08-20 — filtering for a 30% drawdown
removes the diversifiers, so rho-bar rises and effective count falls. It is
pinned as a PROPERTY of the two clauses rather than as a specific number, so
it stays true of any data exhibiting it, and it exists so the conflict cannot
be quietly resolved by a later edit without a ruling.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.compliance.shortlist import (
    CLUSTER_LINKAGE,
    MIN_EFFECTIVE_INSTRUMENTS,
    MIN_REGIME_WINDOWS,
    SEVERE_DRAWDOWN,
    ShortlistMisuse,
    cluster_count,
    effective_count,
    evaluate,
    max_drawdown,
    mean_pairwise_correlation,
    volatility_ratio,
)



def _dated(seq, start=0):
    """Returns keyed by a sequential date ordinal.

    The module requires dated keys so that two venues with different trading
    calendars cannot be aligned by position. Tests build them explicitly.
    """
    return {start + i: float(v) for i, v in enumerate(seq)}


def _walk(rets, start=100.0):
    p = [start]
    for r in rets:
        p.append(p[-1] * (1.0 + r))
    return p


def _crash(n=3000, at=0.5, depth=0.45):
    """A series with one severe drawdown, deterministic."""
    rets = []
    k = int(n * at)
    for i in range(n):
        if k <= i < k + 50:
            rets.append(-(1 - (1 - depth) ** (1 / 50)))
        else:
            rets.append(0.0004)
    return rets


def _mild(n=3000):
    return [0.0003 for _ in range(n)]


# --------------------------------------------------------------- primitives

def test_max_drawdown_measures_peak_to_trough():
    assert max_drawdown([100, 50]) == pytest.approx(0.5)
    assert max_drawdown([100, 120, 60]) == pytest.approx(0.5)
    # CONTROL: a monotonically rising series has no drawdown, so the function
    # is shown to track the data rather than always returning something.
    assert max_drawdown([100, 110, 120]) == pytest.approx(0.0)


def test_max_drawdown_refuses_a_single_point():
    """Returning 0.0 would report 'no stress observed' for 'not measured'."""
    with pytest.raises(ShortlistMisuse, match="two observations"):
        max_drawdown([100.0])


def test_rho_bar_is_undefined_for_fewer_than_two_instruments():
    """§46 requires rho-bar REPORTED; 0.0 would claim perfect independence
    for a set containing no pairs."""
    with pytest.raises(ShortlistMisuse, match="undefined"):
        mean_pairwise_correlation({"A": _dated([0.01, 0.02, -0.01])})


def test_rho_bar_recovers_known_correlations():
    # Length must clear MIN_OVERLAP — a pair sharing fewer dated observations
    # than that is deliberately not reported at all.
    a = [0.01, -0.02, 0.03, -0.01, 0.02, 0.005, -0.03] * 20
    identical = mean_pairwise_correlation({"A": _dated(a), "B": _dated(a)})
    assert identical == pytest.approx(1.0, abs=1e-9)
    inverted = mean_pairwise_correlation({"A": _dated(a), "B": _dated([-x for x in a])})
    assert inverted == pytest.approx(-1.0, abs=1e-9)


def test_a_pair_with_too_little_overlap_is_not_reported():
    """A handful of shared observations must not produce a confident number.

    CONTROL: the same two series extended past MIN_OVERLAP do report, so the
    refusal is about overlap and not about these series.
    """
    short = [0.01, -0.02, 0.03, -0.01] * 5           # 20 < MIN_OVERLAP
    with pytest.raises(ShortlistMisuse, match="fewer than"):
        mean_pairwise_correlation({"A": _dated(short), "B": _dated(short)})
    long = short * 5                                  # 100 >= MIN_OVERLAP
    assert mean_pairwise_correlation(
        {"A": _dated(long), "B": _dated(long)}) == pytest.approx(1.0, abs=1e-9)


def test_series_are_aligned_on_dates_not_by_position():
    """THE BUG THIS INTERFACE EXISTS TO PREVENT.

    Found 2026-08-20 by running the real screened universe: the first build
    truncated both series to a common length and zipped them, which pairs
    different calendar days whenever two venues keep different trading
    calendars or the instruments have different inception dates. It reported
    rho-bar 0.449 where the date-aligned figure was 0.619 — an error in the
    direction that FLATTERS breadth, so a set would pass §46 that should not.

    Here B is A shifted by an offset. Aligned on dates the shared span is
    perfectly correlated; aligned by position it would not be.
    """
    # One value per DATE, so the same date always carries the same number.
    # A and B cover overlapping but offset date windows — the shape two
    # instruments with different inception dates actually have.
    vals = [0.01, -0.02, 0.03, -0.01, 0.015, -0.005, 0.02] * 30
    A = {k: vals[k] for k in range(0, 140)}
    B = {k: vals[k] for k in range(40, 180)}
    shared = sorted(set(A) & set(B))
    assert len(shared) >= 60, "fixture must clear MIN_OVERLAP to be meaningful"

    # Date-aligned: every shared date compares a value against itself.
    assert mean_pairwise_correlation({"A": A, "B": B}) == pytest.approx(1.0, abs=1e-9)

    # CONTROL — what the discarded positional implementation would have done:
    # equal-length series zipped from the end, pairing date k against k+40.
    a_pos = [A[k] for k in sorted(A)]
    b_pos = [B[k] for k in sorted(B)]
    n = min(len(a_pos), len(b_pos))
    a_pos, b_pos = a_pos[-n:], b_pos[-n:]
    ma, mb = sum(a_pos) / n, sum(b_pos) / n
    va = sum((x - ma) ** 2 for x in a_pos)
    vb = sum((x - mb) ** 2 for x in b_pos)
    cov = sum((x - ma) * (y - mb) for x, y in zip(a_pos, b_pos))
    positional = cov / math.sqrt(va * vb)
    assert positional < 0.9, (
        "the positional reading must differ from the date-aligned one, or "
        "this fixture does not exercise the bug it was written for")


def test_a_bare_sequence_is_refused_because_it_can_only_align_by_position():
    with pytest.raises(ShortlistMisuse, match="mapping of date"):
        mean_pairwise_correlation({"A": [0.01] * 100, "B": [0.02] * 100})


def test_a_zero_variance_series_is_not_reported_as_a_correlation():
    """A flat series has no correlation with anything; reporting one would
    be inventing a number for 'not measurable'."""
    with pytest.raises(ShortlistMisuse, match="no usable pairs"):
        mean_pairwise_correlation({"A": _dated([0.0] * 100), "B": _dated([0.0] * 100)})


def test_effective_count_is_18s_formula_and_converges_to_one_over_rho():
    assert effective_count(5, 0.693) == pytest.approx(5 / (1 + 4 * 0.693))
    # §18: "converges to 1/rho-bar" — the property, not a pinned literal.
    assert effective_count(100_000, 0.5) == pytest.approx(1 / 0.5, abs=1e-3)
    # CONTROL: at rho-bar 0 effective equals nominal, so the formula is shown
    # to be doing work rather than always deflating.
    assert effective_count(7, 0.0) == pytest.approx(7.0)


def test_adding_correlated_instruments_buys_almost_nothing():
    """§43's clause as an executable property, which is the finding that
    made the ETF universe unusable: 7 → 17 instruments moved effective
    count by less than a tenth at the measured rho-bar."""
    seven = effective_count(7, 0.528)
    seventeen = effective_count(17, 0.528)
    assert seventeen - seven < 0.25
    assert seventeen < 1 / 0.528          # the cap is never exceeded


# ------------------------------------------------------------ misuse guards

def test_an_empty_candidate_set_is_refused():
    """It meets no requirement and reports no waiver — the vacuous shape."""
    with pytest.raises(ShortlistMisuse, match="no candidates"):
        evaluate(candidates=[], prices={}, returns={}, holding_period_days=5)


def test_a_candidate_without_series_is_refused_not_dropped():
    p, r = _walk(_crash()), _crash()
    with pytest.raises(ShortlistMisuse, match="no series"):
        evaluate(candidates=["A", "B"], prices={"A": p}, returns={"A": _dated(r)},
                 holding_period_days=5)


# -------------------------------------------------------- §46 requirements

def test_the_stress_requirement_fires_both_ways():
    mild = {"A": _mild(), "B": _mild()}
    v = evaluate(candidates=["A", "B"],
                 prices={k: _walk(x) for k, x in mild.items()},
                 returns={k: _dated(x) for k, x in mild.items()}, holding_period_days=5)
    stress = next(r for r in v.requirements if r.name == "severe_stress_episode")
    assert stress.is_waiver
    assert stress.consequence.strip()          # §46 demands a stated consequence

    hard = {"A": _crash(), "B": _crash(at=0.6)}
    v2 = evaluate(candidates=["A", "B"],
                  prices={k: _walk(x) for k, x in hard.items()},
                  returns={k: _dated(x) for k, x in hard.items()}, holding_period_days=5)
    assert next(r for r in v2.requirements
                if r.name == "severe_stress_episode").met


def test_every_requirement_carries_a_consequence_whether_met_or_not():
    """Writing the consequence only on failure means it gets written under
    pressure to justify proceeding."""
    d = {"A": _crash(), "B": _crash(at=0.6)}
    v = evaluate(candidates=["A", "B"], prices={k: _walk(x) for k, x in d.items()},
                 returns={k: _dated(x) for k, x in d.items()}, holding_period_days=5)
    assert v.requirements
    for r in v.requirements:
        assert r.consequence.strip(), f"{r.name} has no stated consequence"
        assert r.source.strip(), f"{r.name} does not cite its source"


def test_effective_count_waiver_fires_on_a_correlated_set():
    """Two near-identical instruments give ~1 effective stream — the share
    class problem, which is why the catalogue does not collapse them by name."""
    base = _crash()
    d = {"A": base, "B": [x * 1.0000001 for x in base]}
    v = evaluate(candidates=["A", "B"], prices={k: _walk(x) for k, x in d.items()},
                 returns={k: _dated(x) for k, x in d.items()}, holding_period_days=5)
    assert v.rho_bar == pytest.approx(1.0, abs=1e-6)
    assert v.effective_count < MIN_EFFECTIVE_INSTRUMENTS
    eff = next(r for r in v.requirements if r.name == "effective_instrument_count")
    assert eff.is_waiver
    assert "breadth is exhausted" in eff.consequence


def test_a_single_survivor_reports_rho_bar_undefined_rather_than_zero():
    d = {"A": _crash(), "B": _mild()}
    v = evaluate(candidates=["A", "B"], prices={k: _walk(x) for k, x in d.items()},
                 returns={k: _dated(x) for k, x in d.items()}, holding_period_days=5)
    assert v.symbols == ("A",)                 # only A had a 30% episode
    assert v.rho_bar is None                   # not 0.0
    assert next(r for r in v.requirements
                if r.name == "effective_instrument_count").is_waiver


def test_regime_window_requirement_tracks_the_holding_period():
    d = {"A": _crash(), "B": _crash(at=0.6)}
    px = {k: _walk(x) for k, x in d.items()}
    short = evaluate(candidates=["A", "B"], prices=px, returns={k: _dated(x) for k, x in d.items()},
                     holding_period_days=5)
    long = evaluate(candidates=["A", "B"], prices=px, returns={k: _dated(x) for k, x in d.items()},
                    holding_period_days=90)
    s = next(r for r in short.requirements if r.name == "regime_windows")
    l = next(r for r in long.requirements if r.name == "regime_windows")
    # Same data, longer holding period → fewer windows. The requirement is
    # shown to depend on its input rather than on the series alone.
    assert s.met and l.is_waiver


def test_the_stress_filter_can_lower_effective_count():
    """THE §46 TENSION, PINNED AS A PROPERTY.

    Measured 2026-08-20 on the screened Islamic ETF universe: rho-bar 0.528
    across 17 unfiltered → 0.693 across the 5 that survived §46's stress
    filter, taking effective count from 1.80 down to 1.32. The mechanism is
    that diversifiers do not crash with equities, so the filter removes them.

    Reproduced here on constructed data so the property is testable: a
    diversifying instrument with no severe drawdown is excluded, and the
    remaining set is more correlated than the set that included it.
    """
    # Both crash at the SAME point and differ only in depth — that is what
    # makes equity streams correlated, and an earlier version of this test
    # staggered them, which made the survivors NEGATIVELY correlated and hid
    # the property entirely.
    crash_a, crash_b = _crash(depth=0.45), _crash(depth=0.38)
    diversifier = [(-1.0) ** i * 0.002 for i in range(len(crash_a))]
    everything = {"A": crash_a, "B": crash_b, "D": diversifier}

    rho_all = mean_pairwise_correlation({k: _dated(v) for k, v in everything.items()})
    rho_survivors = mean_pairwise_correlation({"A": _dated(crash_a), "B": _dated(crash_b)})
    assert rho_survivors > rho_all, "the filter must be seen to raise rho-bar"

    v = evaluate(candidates=["A", "B", "D"],
                 prices={k: _walk(x) for k, x in everything.items()},
                 returns={k: _dated(x) for k, x in everything.items()}, holding_period_days=5)
    assert "D" not in v.symbols, "the diversifier is removed by the stress filter"
    assert effective_count(3, rho_all) > effective_count(2, rho_survivors)


def test_unmeasurable_rho_bar_is_a_waiver_not_a_crash_and_not_a_zero():
    """THREE OUTCOMES, AND THIS TEST EXISTS BECAUSE THE BUILD HAD TWO.

    Written 2026-08-20 after `evaluate()` raised on a degenerate return series
    instead of reporting. §46 asks for rho-bar REPORTED; an exception reports
    nothing, and a caller assessing ten candidate sets would lose the other
    nine to one flat series. Reporting 0.0 would be worse still — it claims
    perfect independence, which is the most favourable possible answer.

    So: the primitive still RAISES (a correlation that cannot be computed must
    never be returned as a number), and `evaluate()` converts that into a
    stated waiver.
    """
    flat = {"A": _dated([0.0] * 3000), "B": _dated([0.0] * 3000)}
    prices = {"A": _walk(_crash()), "B": _walk(_crash(at=0.6))}   # both crash
    v = evaluate(candidates=["A", "B"], prices=prices, returns=flat,
                 holding_period_days=5)
    eff = next(r for r in v.requirements if r.name == "effective_instrument_count")
    assert eff.is_waiver
    assert "NOT MEASURABLE" in eff.measured
    assert v.rho_bar is None and v.effective_count is None
    # CONTROL: the primitive itself must still refuse, so the waiver above is
    # a deliberate conversion at the boundary and not a weakened primitive.
    with pytest.raises(ShortlistMisuse):
        mean_pairwise_correlation(flat)


def test_the_verdict_is_not_a_boolean_and_summary_names_every_waiver():
    """§46: 'never passed over silently'. A caller wanting a boolean has to
    walk the requirements, which is the point."""
    d = {"A": _mild(), "B": _mild()}
    v = evaluate(candidates=["A", "B"], prices={k: _walk(x) for k, x in d.items()},
                 returns={k: _dated(x) for k, x in d.items()}, holding_period_days=5)
    assert not v.all_met and v.waivers
    text = v.summary()
    for r in v.waivers:
        assert r.name in text and "consequence" in text


def test_thresholds_are_the_ratified_ones():
    """A drifted constant would silently change what §46 means here."""
    assert SEVERE_DRAWDOWN == 0.30
    assert MIN_EFFECTIVE_INSTRUMENTS == 2.0
    assert MIN_REGIME_WINDOWS == 20


# ══════════════ the two measurements built 2026-08-20 to close C2-2 and C2-3
#
# Both are checked as PROPERTIES rather than against recorded numbers. A
# pinned figure would pass for a function that returned that figure always,
# which is this file's own stated failure mode one level down.


def _bloc(seed, n=200, jitter=0.0):
    import math
    return {i: math.sin(i * seed) + jitter * i for i in range(n)}


def test_the_bloc_count_sees_a_structure_rho_bar_cannot():
    """**THE WHOLE REASON `cluster_count` EXISTS.** Two universes, the same
    number of names, DIFFERENT independent structure — and the property
    asserted is that rho-bar fails to separate them while the bloc count
    does. This is C2-2's finding stated as a test: 'a single correlation
    figure hides a two-bloc universe'.
    """
    two_bloc = {"A": _bloc(0.7), "B": _bloc(0.7, jitter=1e-9),
                "C": _bloc(0.31), "D": _bloc(0.31, jitter=1e-9)}
    four_free = {k: _bloc(s) for k, s in
                 zip("WXYZ", (0.7, 0.31, 1.1, 1.9))}

    assert cluster_count(two_bloc) == 2, "two tight pairs read as one universe"
    assert cluster_count(four_free) == 4, "independent names were merged"

    # The mean does NOT order these the way the structure does — which is the
    # point. Asserted as "cannot be relied on to separate them", not as a
    # specific pair of numbers.
    spread = abs(mean_pairwise_correlation(two_bloc)
                 - mean_pairwise_correlation(four_free))
    assert spread < 0.5, (
        "rho-bar happens to separate these two structures widely, so this "
        "fixture no longer demonstrates what it was built to demonstrate")


def test_a_perfect_hedge_counts_as_one_bloc_not_two():
    """C2-3's subject: a diversifier that is really the same stream with a
    sign flipped. Linkage is on ABSOLUTE correlation, so an anti-correlated
    pair is one bloc — treating it as two is how a hedge that stopped
    hedging stays invisible."""
    a = _bloc(0.7)
    inverse = {k: -v for k, v in a.items()}
    assert cluster_count({"A": a, "B": inverse}) == 1
    assert mean_pairwise_correlation({"A": a, "B": inverse}) < -0.9


def test_the_volatility_ratio_spans_its_stated_range():
    """C2-3's own definition, checked at both ends: 'near the 1/sqrt(n) floor
    the book really is n positions; near 1.0 it is one position wearing n
    names.'"""
    import math

    identical = {"A": _bloc(0.7), "B": _bloc(0.7, jitter=1e-12)}
    assert volatility_ratio(identical) > 0.99, "duplicates did not read as one"

    free = {k: _bloc(s) for k, s in zip("WXYZ", (0.7, 0.31, 1.1, 1.9))}
    r = volatility_ratio(free)
    assert 1 / math.sqrt(4) - 0.05 <= r < 0.85, (
        f"four near-independent names gave {r:.3f}, outside the band the "
        "specification describes")


def test_neither_measurement_reports_a_number_it_could_not_take():
    """§46's posture throughout this module: unmeasurable is NOT a value.
    Reporting 1.0 for a book of one, or a bloc count for an empty universe,
    would state a measured concentration where none was measured."""
    with pytest.raises(ShortlistMisuse):
        volatility_ratio({"A": _bloc(0.7)})
    with pytest.raises(ShortlistMisuse):
        cluster_count({})
    with pytest.raises(ShortlistMisuse, match="mapping"):
        cluster_count({"A": [1.0] * 200, "B": [2.0] * 200})


def test_the_linkage_threshold_is_the_stated_one_and_is_its_own_constant():
    """A drifted threshold would silently change what a bloc means. Pinned
    ALONGSIDE the assertion that it is not the signal-correlation alarm: the
    two share a value today and are different quantities, and importing one
    for the other would make a coincidence load-bearing."""
    import adaptive_apex.compliance.shortlist as sl

    assert CLUSTER_LINKAGE == 0.70
    # ~~assert CLUSTER_LINKAGE is not SIGNAL_CORR_ALARM or True~~ — struck
    # before it was ever committed. `X or True` is a tautology, the third one
    # found on 2026-08-20 and the only one written that day rather than
    # inherited. The check that does the work is below: the two constants must
    # remain SEPARATELY DEFINED, which is a fact about the module and not
    # about their values.
    assert "SIGNAL_CORR_ALARM" not in dir(sl), (
        "the risk-side linkage now imports the evidence-side alarm; C2-3's "
        "specification is explicit that these are different measurements and "
        "that treating them as one number loses whichever was needed")
