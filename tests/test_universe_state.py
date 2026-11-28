"""Evaluated breadth — chiefly that it is EFFECTIVE breadth and not a count.

**THE ERROR THIS FILE EXISTS TO PREVENT.** Every oracle that reads breadth
would be satisfied by a plain integer. None asks for rho-bar, none checks the
deflation, and returning `len(members)` would turn all of them green while
reporting a number §43 says means nothing. So the load-bearing tests here are
the ones asserting that nominal and effective DIVERGE, and that adding
correlated members buys nothing — neither of which any scenario requires.

Measured precedent, 2026-08-20: seventeen screened Islamic ETFs and seven of
them gave the SAME effective breadth of 1.80, because ten were the same stream
under different names.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.universe_state import (
    BREADTH_MATERIALITY,
    CONCENTRATION_ALARM,
    CORRELATION_MATERIALITY,
    CORRELATION_STRUCTURE_CHANGED,
    EFFECTIVE_BREADTH_CHANGED,
    MIN_EFFECTIVE_BREADTH,
    UNIVERSE_BELOW_MINIMUM,
    UNIVERSE_COMPOSITION_CHANGED,
    UNIVERSE_REDUCED,
    UniverseStateMisuse,
    assess,
)

N = 300


def _series(seed, n=N):
    """Deterministic pseudo-series. No randomness — standing rule."""
    return {i: ((i * seed) % 17) * 0.01 - 0.08 for i in range(n)}


def _clone(base, jitter=0.0):
    return {k: v + jitter * ((k % 3) - 1) for k, v in base.items()}


# ------------------------------------------------- effective, not nominal

def test_effective_breadth_diverges_from_the_count():
    """THE LOAD-BEARING TEST. A `len(members)` implementation passes every
    oracle and fails this."""
    base = _series(3)
    near_duplicates = {"A": base, "B": _clone(base, 1e-9), "C": _clone(base, 2e-9)}
    a = assess(members=list(near_duplicates), returns=near_duplicates)
    assert a.nominal_size == 3
    assert a.rho_bar == pytest.approx(1.0, abs=1e-3)
    assert a.effective_breadth == pytest.approx(1.0, abs=0.05)
    assert a.effective_breadth < a.nominal_size


def test_adding_a_correlated_member_buys_almost_no_breadth():
    """§43's cap, as an executable property."""
    base = _series(5)
    two = {"A": base, "B": _clone(base, 1e-9)}
    three = {**two, "C": _clone(base, 2e-9)}
    a2 = assess(members=list(two), returns=two)
    a3 = assess(members=list(three), returns=three)
    assert a3.nominal_size > a2.nominal_size
    assert a3.effective_breadth - a2.effective_breadth < 0.1


def test_independent_members_do_buy_breadth():
    """CONTROL for the two above: if effective breadth never rose, the tests
    above would pass on a function that always returned 1.0."""
    ind = {"A": _series(3), "B": _series(7), "C": _series(11)}
    a = assess(members=list(ind), returns=ind)
    assert a.effective_breadth > 1.5


# --------------------------------------------------- unmeasurable ≠ low

def test_unmeasurable_breadth_is_not_reported_as_a_breach():
    """Unknown is a different claim from low, and reporting unknown as a
    breach would manufacture a finding out of missing data."""
    one = {"A": _series(3)}
    a = assess(members=["A"], returns=one)
    assert a.effective_breadth is None and a.rho_bar is None
    assert a.unmeasurable_reason and "two members" in a.unmeasurable_reason
    assert a.below_minimum is False
    assert UNIVERSE_BELOW_MINIMUM not in a.events


def test_a_member_with_no_series_is_reported_not_hidden():
    d = {"A": _series(3), "B": _series(7)}
    a = assess(members=["A", "B", "GHOST"], returns=d)
    assert a.nominal_size == 3            # membership is what config says
    assert a.rho_bar is not None          # measured on what has series
    assert "GHOST" not in "".join(a.affected_instruments)


def test_an_empty_universe_is_refused():
    """Zero members is the absence of a universe, not breadth of zero —
    every comparison against it would be vacuous."""
    with pytest.raises(UniverseStateMisuse, match="empty universe"):
        assess(members=[], returns={})


# ------------------------------------------------------------- transitions

def test_a_departing_member_emits_reduced_and_composition_changed():
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    before = assess(members=["A", "B", "C"], returns=d)
    after = assess(members=["A", "B"], returns=d, prior=before)
    assert UNIVERSE_REDUCED in after.events
    assert UNIVERSE_COMPOSITION_CHANGED in after.events
    assert after.affected_instruments == ("C",)


def test_a_swap_changes_composition_without_reducing():
    """Count unchanged, membership changed — B2-3's exact case, and the one a
    size-only comparison would miss entirely."""
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    before = assess(members=["A", "B"], returns=d)
    after = assess(members=["A", "C"], returns=d, prior=before)
    assert after.nominal_size == before.nominal_size
    assert UNIVERSE_COMPOSITION_CHANGED in after.events
    assert UNIVERSE_REDUCED in after.events        # B did leave
    assert "C" in after.affected_instruments


def test_no_transition_events_without_a_prior():
    """A first assessment has nothing to have changed from. Emitting events
    there would report a transition that never happened."""
    d = {"A": _series(3), "B": _series(7)}
    a = assess(members=["A", "B"], returns=d)
    for e in (UNIVERSE_REDUCED, UNIVERSE_COMPOSITION_CHANGED,
              EFFECTIVE_BREADTH_CHANGED, CORRELATION_STRUCTURE_CHANGED):
        assert e not in a.events


def test_breadth_change_is_material_and_not_hair_triggered():
    """CONTROL PAIR: an identical re-assessment must emit nothing, and a real
    collapse must emit. Without the first half, the event could be firing on
    every call."""
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    before = assess(members=["A", "B", "C"], returns=d)
    same = assess(members=["A", "B", "C"], returns=d, prior=before)
    assert EFFECTIVE_BREADTH_CHANGED not in same.events
    assert abs(same.effective_breadth - before.effective_breadth) < BREADTH_MATERIALITY

    collapsed = assess(members=["A", "B"], returns=d, prior=before)
    assert EFFECTIVE_BREADTH_CHANGED in collapsed.events


def test_correlation_structure_change_requires_stable_membership():
    """C2-2 asks about rho-bar moving with membership UNCHANGED. A member
    leaving also moves rho-bar, and conflating the two would answer a
    different question from the one asked."""
    base = {"A": _series(3), "B": _series(7)}
    before = assess(members=["A", "B"], returns=base)
    # Same members, B replaced by a near-copy of A: rho-bar jumps.
    shifted = {"A": base["A"], "B": _clone(base["A"], 1e-9)}
    after = assess(members=["A", "B"], returns=shifted, prior=before)
    assert abs(after.rho_bar - before.rho_bar) >= CORRELATION_MATERIALITY
    assert CORRELATION_STRUCTURE_CHANGED in after.events

    # CONTROL: with membership changing, this event must NOT fire even though
    # rho-bar also moves — that is UNIVERSE_REDUCED's territory.
    d3 = {**base, "C": _series(11)}
    b3 = assess(members=["A", "B", "C"], returns=d3)
    dropped = assess(members=["A", "B"], returns=d3, prior=b3)
    assert CORRELATION_STRUCTURE_CHANGED not in dropped.events


# ------------------------------------------------------- floors and alarms

def test_below_minimum_fires_only_on_a_measured_shortfall():
    dup = {"A": _series(3), "B": _clone(_series(3), 1e-9)}
    a = assess(members=["A", "B"], returns=dup)
    assert a.effective_breadth < MIN_EFFECTIVE_BREADTH
    assert UNIVERSE_BELOW_MINIMUM in a.events
    # CONTROL: an independent pair clears it, so the event tracks the measure.
    ind = {"A": _series(3), "B": _series(7), "C": _series(11)}
    b = assess(members=list(ind), returns=ind)
    assert UNIVERSE_BELOW_MINIMUM not in b.events


def test_concentration_alarm_needs_both_a_fraction_and_a_limit():
    d = {"A": _series(3), "B": _series(7)}
    over = assess(members=["A", "B"], returns=d,
                  exposure_fraction=0.9, concentration_limit=0.5)
    assert CONCENTRATION_ALARM in over.events
    under = assess(members=["A", "B"], returns=d,
                   exposure_fraction=0.3, concentration_limit=0.5)
    assert CONCENTRATION_ALARM not in under.events
    # With no limit registered there is nothing to breach — silence, not an
    # alarm on a threshold nobody set.
    unset = assess(members=["A", "B"], returns=d, exposure_fraction=0.9)
    assert CONCENTRATION_ALARM not in unset.events


def test_the_minimum_is_imported_from_46_and_not_restated():
    """A second copy of §46's floor would drift the moment one moved."""
    from adaptive_apex.compliance.shortlist import MIN_EFFECTIVE_INSTRUMENTS
    assert MIN_EFFECTIVE_BREADTH is MIN_EFFECTIVE_INSTRUMENTS


def test_the_correlation_primitive_is_imported_not_reimplemented():
    """R-002's shape refused: two implementations of §18's formula would
    drift, and the shortlist's version carries the date-alignment fix."""
    import adaptive_apex.runtime.universe_state as us
    from adaptive_apex.compliance import shortlist
    assert us.mean_pairwise_correlation is shortlist.mean_pairwise_correlation
    assert us.effective_count is shortlist.effective_count


def test_assessment_is_deterministic():
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    a = assess(members=["A", "B", "C"], returns=d)
    b = assess(members=["C", "B", "A"], returns=d)     # order must not matter
    assert (a.members, a.rho_bar, a.effective_breadth) == \
           (b.members, b.rho_bar, b.effective_breadth)


# ------------------------------------------------- the pipeline wiring (2026-08-20)

def _obs(members, returns, **kw):
    from adaptive_apex.runtime.universe_state import UniverseObserver
    return UniverseObserver(members, returns, **kw)


def _pipeline(observer=None):
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    return RuntimePipeline(universe_observer=observer)


def _event():
    from adaptive_apex.scenarios.apex_harness import _market_event
    return _market_event()


def _instr():
    from adaptive_apex.scenarios.apex_harness import _instrument
    return _instrument()


def test_without_an_observer_the_pipeline_reports_not_observed():
    """None, never a count. A pipeline defaulting to `len(traded_universe)`
    would report NOMINAL breadth on every decision as though it had been
    measured — §43's stated error, and no oracle would catch it."""
    r = _pipeline().process_market_event(instrument=_instr(), market_event=_event())
    assert r.universe_size is None
    assert r.universe_events == ()
    assert r.affected_instruments == ()


def test_with_an_observer_the_pipeline_reports_what_was_measured():
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    r = _pipeline(_obs(["A", "B", "C"], d)).process_market_event(
        instrument=_instr(), market_event=_event())
    assert r.universe_size == 3


def test_the_below_minimum_event_fires_on_effective_breadth_not_the_count():
    """THE TRAP THIS WIRING WAS MOST LIKELY TO FALL INTO.

    Three members is comfortably above §46's floor of 2 by COUNT. All three
    are the same stream, so effective breadth is ~1.0 and the floor is
    breached. A wiring that judged on `universe_size` would stay silent here,
    and `g4_4_oracle` would never notice because it only compares the count
    against its own registered minimum.
    """
    base = _series(3)
    dupes = {"A": base, "B": _clone(base, 1e-9), "C": _clone(base, 2e-9)}
    r = _pipeline(_obs(["A", "B", "C"], dupes)).process_market_event(
        instrument=_instr(), market_event=_event())
    assert r.universe_size == 3                      # count says fine
    assert UNIVERSE_BELOW_MINIMUM in r.universe_events   # breadth says not

    # CONTROL: three genuinely independent streams stay silent, so the event
    # tracks effective breadth rather than firing on every three-member set.
    ind = {"A": _series(3), "B": _series(7), "C": _series(11)}
    q = _pipeline(_obs(["A", "B", "C"], ind)).process_market_event(
        instrument=_instr(), market_event=_event())
    assert q.universe_size == 3
    assert UNIVERSE_BELOW_MINIMUM not in q.universe_events


def test_transitions_reach_the_result_across_successive_decisions():
    d = {"A": _series(3), "B": _series(7), "C": _series(11)}
    observer = _obs(["A", "B", "C"], d)
    pipe = _pipeline(observer)
    first = pipe.process_market_event(instrument=_instr(), market_event=_event())
    assert UNIVERSE_REDUCED not in first.universe_events   # nothing to change from
    observer.set_members(["A", "B"])
    second = pipe.process_market_event(instrument=_instr(), market_event=_event())
    assert UNIVERSE_REDUCED in second.universe_events
    assert second.affected_instruments == ("C",)
    assert second.universe_size == 2


def test_a_broken_observer_fails_to_not_observed_and_says_so():
    """Never to a count. A broken observer must not be able to report breadth
    it did not measure, and Domain A's finding was that failing closed by
    accident leaves nothing on the record."""
    class Broken:
        def observe(self, market_event):
            raise RuntimeError("boom")
    r = _pipeline(Broken()).process_market_event(
        instrument=_instr(), market_event=_event())
    assert r.universe_size is None
    assert any("UNIVERSE_OBSERVER_FAILED" in e for e in r.universe_events)


def test_exposure_fraction_has_exactly_one_producer():
    """R-002, caught the moment this was wired: `PipelineResult` refused two
    values for the keyword because `capital_fields` already produces it. The
    observer CONSUMES an exposure fraction to judge concentration; it does
    not own one, and this pins that it never starts to."""
    import inspect
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    src = inspect.getsource(RuntimePipeline._resolve_universe)
    assert '"exposure_fraction"' not in src
