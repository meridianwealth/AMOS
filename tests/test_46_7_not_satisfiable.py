"""§46.7 cannot be satisfied by the S023 breadth thrust — ruled 2026-08-09.

The prohibition here has no natural advocate. Nobody is inconvenienced by "no
point estimate may be cited as partial evidence" until the moment they want a
number, which is exactly when a written note gets read generously. Same
reasoning as `test_live_override_forbidden.py` (addendum 36).

Everything below is COMPUTED from the real series, not asserted, so if the ICC
inputs or the counting rule are ever revised the finding is re-derived and
speaks for itself instead of standing on a transcribed number.
"""
import ast
from pathlib import Path

import pytest

from adaptive_apex.alpha.breadth_thrust_sizing import (
    FLOOR, ICC_DEFAULT_HORIZON, ICC_MAX, ICC_MIN, REGISTERED_POINT,
    classify, effective_n, load_series, size_grid, thrusts, universe_needed)

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGE = REPO_ROOT / "adaptive_apex"


@pytest.fixture(scope="module")
def series():
    return load_series(root=REPO_ROOT)


@pytest.fixture(scope="module")
def grid(series):
    return size_grid(*series)


# ------------------------------------------- the registered point is not usable

def test_the_registered_point_fires_twelve_times(series):
    """The number every other figure here rests on. Addendum 37's grid, exact."""
    ema, dates = series
    assert len(thrusts(ema, dates, *REGISTERED_POINT)) == 12


def test_the_registered_point_cannot_reach_the_floor_at_any_universe_size(series):
    """§46.7's floor is EFFECTIVE (ruled 2026-08-09). At D=12 the ceiling is
    events/ICC, and it sits below 300 at every measured ICC — so no universe
    of any size reaches it. This is what closes §46.7, NOT the precision
    interval, which at the best measured ICC would have cleared on its own."""
    ema, dates = series
    events = len(thrusts(ema, dates, *REGISTERED_POINT))
    for icc in (ICC_MIN, ICC_DEFAULT_HORIZON, ICC_MAX):
        assert events / icc < FLOOR, (
            f"ceiling {events / icc:.1f} at ICC {icc} now reaches the "
            f"{FLOOR} floor — the finding has changed and addendum 41 needs "
            "revisiting")
        assert universe_needed(events, icc) is None
    assert classify(events) == "UNREACHABLE"


def test_the_effective_count_at_a_realistic_universe(series):
    """25 instruments — the universe the nominal reading would have used to
    make 12 x 25 = 300. Deflated, it is nowhere near."""
    ema, dates = series
    events = len(thrusts(ema, dates, *REGISTERED_POINT))
    assert round(effective_n(events, 25, ICC_MIN), 1) == 93.5
    assert round(effective_n(events, 25, ICC_MAX), 1) == 23.8


# --------------------------------------------------------- the closing argument

def test_every_grid_point_is_dead_contingent_or_no_longer_a_thrust(grid):
    """**The test this file exists for.**

    Every operating point is either unreachable at every measured ICC, or
    contingent on two parameters nobody has chosen, or sits at the midline
    where it has stopped being a breadth thrust. There is no fourth category,
    and that is why §46.7 is closed rather than merely blocked.
    """
    counts = {}
    for *_, cls in grid:
        counts[cls] = counts.get(cls, 0) + 1
    assert counts == {"UNREACHABLE": 4, "CONTINGENT": 32, "REACHABLE": 9}


def test_every_reachable_point_sits_at_the_midline(grid):
    """The degeneracy claim, computed rather than quoted from addendum 37.

    A 'thrust' from just below 0.50 to just above it is not a breadth thrust.
    If a point above 0.50 ever becomes REACHABLE this fails, and it should —
    that would be a genuinely new finding.
    """
    reachable = {lower for lower, _u, _w, _e, cls in grid
                 if cls == "REACHABLE"}
    assert reachable == {0.50}


def test_contingency_depends_on_parameters_nobody_has_registered(grid):
    """CONTINGENT is not 'nearly there'. It means the answer is decided by the
    labelling rule and horizon, which are blank brackets — so making one work
    is selecting the operating point after observing results, which §46.7
    forbids in terms and §46.11 names as rationalisation."""
    contingent = [r for r in grid if r[4] == "CONTINGENT"]
    assert contingent, "the category must be populated or the test is vacuous"
    for lower, upper, window, events, _cls in contingent:
        assert universe_needed(events, ICC_MIN) is not None
        assert universe_needed(events, ICC_MAX) is None


# ------------------------------------ no §46.7 figure may exist to be cited

def test_no_module_computes_a_precision_or_recall_figure():
    """§46.7: "no point estimate may be cited as partial evidence toward them."

    A figure that does not exist cannot be cited. This scans for a Wilson
    interval anywhere in the package and for any callable named for precision
    or recall — the two shapes such a figure would arrive in.

    **This test should start failing once the four remaining §46.7 parameters
    are registered, and should then be retired deliberately** rather than
    weakened. Same convention as `test_the_shipped_registry_is_empty`.
    """
    offenders = []
    for path in PACKAGE.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        rel = path.relative_to(REPO_ROOT).as_posix()
        if "wilson" in source.lower():
            offenders.append(f"{rel}: mentions Wilson")
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name.lower()
                if "precision" in name or "recall" in name:
                    offenders.append(f"{rel}: def {node.name}")
    assert offenders == [], (
        "a §46.7 precision or recall figure now exists in the package: "
        f"{offenders}. §46.7 is not satisfiable by this detector (ledger "
        "addendum 41) and no point estimate may be cited as partial evidence.")
