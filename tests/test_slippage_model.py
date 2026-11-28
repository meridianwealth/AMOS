"""Slippage estimation, divergence detection, and model revision.

**THE FAILURE MODE THIS FILE IS WRITTEN AGAINST.** A model is almost all
arithmetic, and arithmetic tests pass against a function that ignores its
inputs. So every coefficient is checked by VARYING it and asserting the output
moves in the right direction — a model that returned a constant would fail
every test below, which is the point.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.slippage_model import (
    DIVERGENCE_ALARM_BPS,
    MIN_FILLS_FOR_DIVERGENCE,
    REGIME_MULTIPLIERS,
    SLIPPAGE_DIVERGENCE,
    TAIL_FILL,
    TAIL_MULTIPLE,
    SlippageLedger,
    SlippageMisuse,
    SlippageModel,
)


def _imports_of(module) -> set:
    """Every module this one actually imports, from its AST.

    Deliberately not a substring search: a module that DOCUMENTS the boundary
    between itself and another names that other, and prose is not coupling.
    """
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(module))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def _model(**kw):
    base = dict(base_bps=10.0, size_coefficient_bps=4.0,
                reference_size_gbp=1000.0)
    base.update(kw)
    return SlippageModel(**base)


# ------------------------------------------------------------ the estimate

def test_slippage_grows_with_size_but_sub_linearly():
    """The square-root law as an ORDERING assumption: doubling an order must
    increase slippage, and by LESS than double."""
    m = _model()
    small = m.estimate(order_size_gbp=1000.0).point_bps
    double = m.estimate(order_size_gbp=2000.0).point_bps
    quad = m.estimate(order_size_gbp=4000.0).point_bps
    assert small < double < quad, "the model is not size-aware"
    assert double < 2 * small, "impact grew linearly or worse"


def test_a_size_blind_model_is_expressible_and_distinguishable():
    """The negative control on the test above: a zero coefficient gives ONE
    figure at every size, which is exactly what D1-4 exists to catch."""
    flat = _model(size_coefficient_bps=0.0)
    figures = {flat.estimate(order_size_gbp=s).point_bps
               for s in (100.0, 1000.0, 50_000.0)}
    assert len(figures) == 1


def test_regime_changes_the_estimate_in_the_stated_direction():
    """A volatile market must slip worse than a calm one. The multipliers are
    uncalibrated, so the ORDERING is what is asserted, not the numbers."""
    m = _model()
    calm = m.estimate(order_size_gbp=1000.0, regime="LOW_VOLATILITY_RANGE")
    wild = m.estimate(order_size_gbp=1000.0, regime="HIGH_VOLATILITY")
    assert calm.point_bps < wild.point_bps
    assert calm.regime == "LOW_VOLATILITY_RANGE"


def test_an_unknown_regime_is_neutral_but_says_so():
    """Neutral is not the same claim as "calm". The regime is carried through
    so a reader can see that NO adjustment was applied."""
    m = _model()
    plain = m.estimate(order_size_gbp=1000.0)
    unknown = m.estimate(order_size_gbp=1000.0, regime="NOT_A_REGIME")
    assert unknown.point_bps == plain.point_bps
    assert unknown.regime == "NOT_A_REGIME"
    assert plain.regime is None


def test_the_estimate_carries_a_dispersion_and_a_tail():
    """**THE HALF NO ORACLE ASKS FOR.** The point estimate is what you plan
    with; the dispersion is what ends you."""
    e = _model(dispersion_ratio=0.5).estimate(order_size_gbp=1000.0)
    assert e.dispersion_bps == pytest.approx(e.point_bps * 0.5)
    assert e.tail_bps > e.point_bps
    assert e.tail_bps == pytest.approx(e.point_bps + e.dispersion_bps)


def test_every_estimate_is_stamped_with_the_model_version():
    e = _model(version="v3").estimate(order_size_gbp=1000.0)
    assert e.model_version == "v3"


def test_negative_coefficients_and_sizes_are_refused():
    with pytest.raises(SlippageMisuse, match="negative"):
        _model(base_bps=-1.0)
    with pytest.raises(SlippageMisuse, match="positive"):
        _model(reference_size_gbp=0.0)
    with pytest.raises(SlippageMisuse, match="negative order size"):
        _model().estimate(order_size_gbp=-1.0)


# ------------------------------------------------------ divergence and revision

def test_no_fills_means_no_gap_not_a_gap_of_zero():
    """An unmeasured gap reported as 0.0 would claim the model is exactly
    right — the flattering direction."""
    assert SlippageLedger(_model()).mean_gap_bps() is None


def test_a_sustained_gap_diverges_and_REVISES_the_model():
    """**The half that distinguishes this from an alarm.** D1-1's Class 2 limb
    forbids costing later orders at a version already known to be wrong, so
    the model must actually move."""
    led = SlippageLedger(_model())
    assert led.model.version == "v1"
    last = None
    for _ in range(MIN_FILLS_FOR_DIVERGENCE):
        last = led.observe_fill(modelled_bps=10.0, realised_bps=20.0)
    assert SLIPPAGE_DIVERGENCE in last.events
    assert last.revised_to == "v2" and led.model.version == "v2"
    # And the revision moved the model TOWARD the observation.
    assert led.model.base_bps > 10.0


def test_a_revision_does_not_rewrite_estimates_already_stamped():
    """A model that revised retroactively would re-explain decisions with
    information they did not have."""
    led = SlippageLedger(_model())
    before = led.model.estimate(order_size_gbp=1000.0)
    for _ in range(MIN_FILLS_FOR_DIVERGENCE):
        led.observe_fill(modelled_bps=10.0, realised_bps=20.0)
    assert before.model_version == "v1", "an existing estimate was mutated"
    assert led.model.estimate(order_size_gbp=1000.0).model_version == "v2"


def test_a_small_gap_never_diverges():
    led = SlippageLedger(_model())
    last = None
    for _ in range(10):
        last = led.observe_fill(modelled_bps=10.0, realised_bps=11.0)
    assert SLIPPAGE_DIVERGENCE not in last.events
    assert led.model.version == "v1"


def test_one_bad_fill_is_a_tail_and_does_not_move_the_model():
    """**The distinction the whole module turns on.** A single outlier is a
    TAIL; a run is a DIVERGENCE. Revising on one fill is the opposite of
    robustness."""
    led = SlippageLedger(_model())
    v = led.observe_fill(modelled_bps=10.0, realised_bps=100.0)
    assert TAIL_FILL in v.events
    assert SLIPPAGE_DIVERGENCE not in v.events
    assert led.model.version == "v1", "one fill revised the model"
    assert led.tail_fills() == (100.0,)


def test_a_fill_just_inside_the_tail_multiple_is_not_a_tail():
    led = SlippageLedger(_model())
    v = led.observe_fill(modelled_bps=10.0,
                         realised_bps=10.0 * TAIL_MULTIPLE)
    assert TAIL_FILL not in v.events, "the boundary is exclusive"
    v2 = led.observe_fill(modelled_bps=10.0,
                          realised_bps=10.0 * TAIL_MULTIPLE + 0.1)
    assert TAIL_FILL in v2.events


def test_the_run_resets_after_a_revision_so_it_cannot_revise_repeatedly():
    """The gaps that justified a revision were measured against the OLD
    model. Keeping them would revise again on the next fill, and again, on
    the same observations."""
    led = SlippageLedger(_model())
    for _ in range(MIN_FILLS_FOR_DIVERGENCE):
        led.observe_fill(modelled_bps=10.0, realised_bps=20.0)
    assert led.model.version == "v2" and led.fills == 0
    nxt = led.observe_fill(modelled_bps=20.0, realised_bps=20.0)
    assert SLIPPAGE_DIVERGENCE not in nxt.events
    assert led.model.version == "v2"


def test_divergence_needs_a_run_not_a_single_observation():
    led = SlippageLedger(_model(), min_fills=3)
    first = led.observe_fill(modelled_bps=10.0, realised_bps=30.0)
    assert SLIPPAGE_DIVERGENCE not in first.events
    led.observe_fill(modelled_bps=10.0, realised_bps=30.0)
    third = led.observe_fill(modelled_bps=10.0, realised_bps=30.0)
    assert SLIPPAGE_DIVERGENCE in third.events


def test_divergence_fires_in_both_directions():
    """A model that is too PESSIMISTIC is also wrong, and refusing trades on
    an inflated cost is a real loss. `abs()` is asserted, not assumed."""
    led = SlippageLedger(_model(base_bps=30.0))
    last = None
    for _ in range(MIN_FILLS_FOR_DIVERGENCE):
        last = led.observe_fill(modelled_bps=30.0, realised_bps=5.0)
    assert SLIPPAGE_DIVERGENCE in last.events
    assert led.model.base_bps < 30.0, "the revision did not move downward"


def test_a_revision_cannot_drive_the_model_negative():
    led = SlippageLedger(_model(base_bps=2.0))
    for _ in range(MIN_FILLS_FOR_DIVERGENCE):
        led.observe_fill(modelled_bps=2.0, realised_bps=0.0)
    assert led.model.base_bps >= 0.0


def test_a_version_that_cannot_be_succeeded_is_refused():
    """A revision that guessed a version would break the stamp that makes
    revisions visible."""
    with pytest.raises(SlippageMisuse, match="successor"):
        SlippageModel(base_bps=1.0, version="experimental").revise(
            mean_gap_bps=10.0)


# ----------------------------------------------------------------- boundaries

def test_this_module_is_not_the_cost_registry():
    """Fees and slippage are measured APART. A single "cost" number that
    improved could be a fee cut or a calmer market, and the response to those
    is opposite."""
    from adaptive_apex.runtime import slippage_model

    # Checked against the module's actual IMPORTS, not its prose. An earlier
    # draft grepped the source and failed on the docstring that EXPLAINS the
    # boundary — a test that forbids naming the thing you are distinguishing
    # yourself from punishes the documentation and catches no coupling.
    assert not _imports_of(slippage_model) & {
        "adaptive_apex.execution.cost_registry",
        "adaptive_apex.execution.cost_model",
    }


def test_this_module_reads_no_clock_and_holds_no_orders():
    import inspect

    from adaptive_apex.runtime import slippage_model

    src = inspect.getsource(slippage_model)
    for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
        assert forbidden not in src, f"{forbidden} in a decision path"
    a = SlippageLedger(_model())
    b = SlippageLedger(_model())
    for _ in range(4):
        assert (a.observe_fill(modelled_bps=10.0, realised_bps=25.0)
                == b.observe_fill(modelled_bps=10.0, realised_bps=25.0))


def test_the_constants_are_the_stated_ones_and_are_not_imported_from_the_check():
    """**R3's boundary, asserted.** The scenario family carries its own
    `DIVERGENCE_ALARM_BPS`. They agree today and are SEPARATE constants — a
    shared one would make the check unfalsifiable by construction."""
    import inspect

    from adaptive_apex.runtime import slippage_model

    assert DIVERGENCE_ALARM_BPS == 5.0
    assert TAIL_MULTIPLE == 3.0
    assert MIN_FILLS_FOR_DIVERGENCE == 3
    assert set(REGIME_MULTIPLIERS) >= {"HIGH_VOLATILITY", "LOW_VOLATILITY_RANGE"}
    assert not any(m.startswith("adaptive_apex.scenarios")
                   for m in _imports_of(slippage_model)), (
        "the build imports the check it is measured by — R3 forbids scoping "
        "a build to its own check, and a shared constant makes the check "
        "unfalsifiable by construction")
