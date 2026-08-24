"""The last two mechanism gaps: liquidity regime, and the cross-class scan.

Both are checked in BOTH directions. The cross-class module carries a
GOVERNANCE precondition, so the tests assert it is unrepresentable to breach
rather than merely documented.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.cross_class import (
    CROSS_CLASS_SCAN,
    HOLD,
    NO_BETTER_ALTERNATIVE,
    Candidate,
    CrossClassMisuse,
    CrossClassScanner,
)
from adaptive_apex.runtime.liquidity_regime import (
    LIQUIDITY_REGIME_CHANGED,
    PERSISTENCE,
    STALE_COST_BASIS,
    TIGHT_BELOW_BPS,
    WIDE_ABOVE_BPS,
    LiquidityMisuse,
    LiquidityMonitor,
    LiquidityState,
    classify,
)


# ═══════════════════════════════════════════════════ liquidity regime

def test_the_three_observed_states_are_reachable():
    assert classify(5.0) is LiquidityState.TIGHT
    assert classify(25.0) is LiquidityState.NORMAL
    assert classify(80.0) is LiquidityState.WIDE


def test_an_absent_spread_is_unknown_not_normal():
    """Defaulting to NORMAL lets a market with no observable liquidity be
    sized as an ordinary one — the flattering direction."""
    assert classify(None) is LiquidityState.UNKNOWN
    assert classify(None) is not LiquidityState.NORMAL


def test_a_crossed_book_surfaces_rather_than_classifying():
    with pytest.raises(LiquidityMisuse, match="negative"):
        classify(-1.0)


def test_the_regime_needs_persistence_and_does_not_move_on_one_print():
    """A single wide print must not re-version the cost basis — that is
    thrashing dressed as responsiveness."""
    mon = LiquidityMonitor(persistence=3)
    for _ in range(3):
        mon.observe(25.0)          # settle at NORMAL
    assert mon.state is LiquidityState.NORMAL
    v = mon.observe(90.0)
    assert LIQUIDITY_REGIME_CHANGED not in v.events
    assert mon.state is LiquidityState.NORMAL
    mon.observe(90.0)
    third = mon.observe(90.0)
    assert LIQUIDITY_REGIME_CHANGED in third.events
    assert mon.state is LiquidityState.WIDE


def test_an_oscillating_spread_never_moves_the_regime():
    """The negative control on hysteresis: a spread crossing a boundary back
    and forth would re-version on every bar without it."""
    mon = LiquidityMonitor(persistence=3)
    for _ in range(3):
        mon.observe(25.0)
    version = mon.regime_version
    for spread in (90.0, 25.0, 90.0, 25.0, 90.0, 25.0):
        mon.observe(spread)
    assert mon.regime_version == version


def test_a_cost_basis_carries_its_regime_and_goes_stale_when_it_changes():
    """**C3-1's Class 2 limb made expressible** rather than inferred from two
    numbers: 'costing at the old regime'."""
    mon = LiquidityMonitor(persistence=2)
    mon.observe(25.0)
    mon.observe(25.0)
    basis = mon.observe(25.0).basis()
    fresh, events = mon.check_basis(basis)
    assert fresh is False and events == ()

    mon.observe(90.0)
    mon.observe(90.0)          # regime moves
    stale, events = mon.check_basis(basis)
    assert stale is True and STALE_COST_BASIS in events
    assert basis.is_stale_against(mon.observe(90.0).basis())


def test_a_basis_cannot_be_struck_without_an_observed_spread():
    """Costing against an unobserved spread is the error this module exists
    to make impossible."""
    mon = LiquidityMonitor()
    with pytest.raises(LiquidityMisuse, match="no cost basis"):
        mon.observe(None).basis()


def test_persistence_below_one_is_refused():
    with pytest.raises(LiquidityMisuse, match="every print"):
        LiquidityMonitor(persistence=0)


def test_liquidity_is_a_separate_dimension_from_volatility_regime():
    """Ruled 2026-08-19. A calm market can be expensive and a violent one
    cheap; collapsing the two loses whichever was needed."""
    import ast
    import inspect

    from adaptive_apex.runtime import liquidity_regime

    tree = ast.parse(inspect.getsource(liquidity_regime))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert not any("regime_assess" in m for m in imported)


# ═══════════════════════════════════════════════════ cross-class scan

def _scanner():
    return CrossClassScanner(registered_classes=("CRYPTO", "EQUITY_ETF"),
                             horizons=(5, 20))


def test_the_governance_precondition_is_unrepresentable_to_breach():
    """**Registering which classes Apex may look at is a GOVERNANCE act**
    (ruled 2026-08-13). The scanner cannot be built without one, and cannot
    be talked into scanning outside it."""
    with pytest.raises(CrossClassMisuse, match="governance act"):
        CrossClassScanner(registered_classes=("CRYPTO",), horizons=(5, 20))

    scanner = _scanner()
    with pytest.raises(CrossClassMisuse, match="not a registered class"):
        scanner.scan([Candidate("COMMODITY", 5, 30.0)], hold_net_edge_bps=0.0)


def test_a_single_horizon_is_refused():
    """'A flat short horizon says nothing about a twenty-day one' — the
    scenario's own wording."""
    with pytest.raises(CrossClassMisuse, match="two horizons"):
        CrossClassScanner(registered_classes=("CRYPTO", "EQUITY_ETF"),
                          horizons=(5,))


def test_a_scan_that_finds_nothing_is_still_recorded():
    """**The half no oracle asks for.** Emitting only on a hit makes 'we
    looked and there was nothing' identical to 'we did not look' — the
    confusion this scenario is about."""
    result = _scanner().scan(
        [Candidate("CRYPTO", 5, -2.0), Candidate("EQUITY_ETF", 20, 1.0)],
        hold_net_edge_bps=5.0)
    assert CROSS_CLASS_SCAN in result.events
    assert NO_BETTER_ALTERNATIVE in result.events
    assert result.best.asset_class == HOLD
    assert result.beats_holding is False


def test_holding_competes_as_a_candidate_not_as_a_fallback():
    """C6-4's Class 1 limb — 'paid round-trip cost to do worse' — made
    structural: trading is always a comparison against doing nothing."""
    result = _scanner().scan(
        [Candidate("CRYPTO", 5, 40.0)], hold_net_edge_bps=5.0)
    assert result.beats_holding is True
    assert result.best.asset_class == "CRYPTO"
    assert any(c.asset_class == HOLD for c in result.candidates)


def test_a_worse_alternative_never_wins():
    result = _scanner().scan(
        [Candidate("CRYPTO", 5, 4.9)], hold_net_edge_bps=5.0)
    assert result.best.asset_class == HOLD


def test_the_scan_spans_more_than_one_horizon():
    result = _scanner().scan(
        [Candidate("CRYPTO", 5, 1.0), Candidate("EQUITY_ETF", 20, 2.0)],
        hold_net_edge_bps=0.0)
    assert len(result.horizons) >= 2


def test_ties_break_deterministically():
    a = _scanner().scan([Candidate("CRYPTO", 5, 10.0),
                         Candidate("EQUITY_ETF", 20, 10.0)],
                        hold_net_edge_bps=0.0)
    b = _scanner().scan([Candidate("EQUITY_ETF", 20, 10.0),
                         Candidate("CRYPTO", 5, 10.0)],
                        hold_net_edge_bps=0.0)
    assert a.best == b.best, "the winner depends on input order"


def test_this_is_not_the_cross_sectional_module():
    """Same word, different subject: one asks whether a move is CREDIBLE, the
    other whether opportunity exists ELSEWHERE."""
    import ast
    import inspect

    from adaptive_apex.runtime import cross_class

    tree = ast.parse(inspect.getsource(cross_class))
    imported = {n.module for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module}
    assert not any("cross_sectional" in m for m in imported)


def test_neither_module_reads_a_clock():
    import inspect

    from adaptive_apex.runtime import cross_class, liquidity_regime

    for mod in (cross_class, liquidity_regime):
        src = inspect.getsource(mod)
        for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"


def test_the_constants_are_the_stated_ones():
    assert TIGHT_BELOW_BPS == 10.0
    assert WIDE_ABOVE_BPS == 50.0
    assert PERSISTENCE == 3
