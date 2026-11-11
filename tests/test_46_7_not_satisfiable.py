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
import io
import tokenize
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

    *Scope repaired 2026-11-11 under §46.3 (CL-630, RULED by Hussain "a",
    ledger note under addendum 1125, 12534f59):* the scan reads CODE, not `#`
    comments (docstrings, identifiers and string literals are still read),
    and the modules in `WILSON_EXEMPT` are exempt from the Wilson leg only
    while they import nothing from the detection side (`DETECTION_SIDE`).
    The def-name leg has no exemption. Stated cost: a module naming Wilson
    only in a `#` comment is not flagged. Stated limit: an exempt module that
    computed a §46.7 figure from a file it reads, without importing the
    detection side, would pass; the exemption is per module and named, so
    that would be a visible edit to a CL-630-cited module.

    **This test should start failing once the four remaining §46.7 parameters
    are registered, and should then be retired deliberately** rather than
    weakened. Same convention as `test_the_shipped_registry_is_empty`.
    """
    offenders = _offenders(_package_sources())
    assert offenders == [], (
        "a §46.7 precision or recall figure now exists in the package: "
        f"{offenders}. §46.7 is not satisfiable by this detector (ledger "
        "addendum 41) and no point estimate may be cited as partial evidence.")


#: Modules whose Wilson interval is NOT a §46.7 figure: it bounds an AI model's
#: pass rate on a role's qualification cases, not the system's predictions
#: against a ground-truth set. SHRINK-ONLY: each entry cites its fault, a fix
#: deletes it, and `test_the_wilson_exemption_only_shrinks` refuses an addition.
WILSON_EXEMPT = {
    "adaptive_apex/governance/agent_roles.py": "CL-630",
    "adaptive_apex/governance/role_cases.py": "CL-630",
}
_WILSON_EXEMPT_AS_RULED = frozenset({
    "adaptive_apex/governance/agent_roles.py",
    "adaptive_apex/governance/role_cases.py",
})
#: The system's detection side. An exempt module importing any of these,
#: top-level, local or relative, loses its exemption.
DETECTION_SIDE = ("adaptive_apex.alpha", "adaptive_apex.scenarios", "adaptive_apex.research",
                  "adaptive_apex.testing", "adaptive_apex.strategy", "adaptive_apex.strategy_testing",
                  "adaptive_apex.prospecting")


def _package_sources():
    return {p.relative_to(REPO_ROOT).as_posix(): p.read_text(encoding="utf-8")
            for p in PACKAGE.rglob("*.py")}


def _code_text(source):
    """The source without its `#` comments (rule 2). Docstrings and every
    other string literal stay, because they are tokens, not comments."""
    return " ".join(tok.string for tok in tokenize.generate_tokens(io.StringIO(source).readline)
                    if tok.type != tokenize.COMMENT)


def _imported_modules(rel, tree):
    """Every module `rel` imports, top-level or local, relative ones resolved."""
    package = rel[:-3].replace("/", ".").split(".")[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package[:len(package) - (node.level - 1)]
                stem = ".".join(base + ([node.module] if node.module else []))
                if node.module:
                    yield stem
                else:
                    for alias in node.names:
                        yield f"{stem}.{alias.name}"
            elif node.module:
                yield node.module


def _offenders(sources):
    offenders = []
    for rel, source in sorted(sources.items()):
        tree = ast.parse(source)
        if "wilson" in _code_text(source).lower():
            if rel not in WILSON_EXEMPT:
                offenders.append(f"{rel}: mentions Wilson")
            else:
                reached = sorted({m for m in _imported_modules(rel, tree)
                                  if any(m == d or m.startswith(d + ".") for d in DETECTION_SIDE)})
                if reached:
                    offenders.append(f"{rel}: exempt under {WILSON_EXEMPT[rel]} but imports {reached}")
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name.lower()
                if "precision" in name or "recall" in name:
                    offenders.append(f"{rel}: def {node.name}")
    return offenders


def test_the_wilson_exemption_only_shrinks():
    """Rule 3: the list is the ruled two or fewer, never more."""
    assert set(WILSON_EXEMPT) <= _WILSON_EXEMPT_AS_RULED
    assert all(v == "CL-630" for v in WILSON_EXEMPT.values())


_EXEMPT = "adaptive_apex/governance/role_cases.py"


def test_plant_p1_a_new_module_naming_wilson_in_a_docstring_reads_red():
    planted = {"adaptive_apex/alpha/planted.py": 'def f():\n    """the Wilson lower bound"""\n'}
    assert _offenders(planted) == ["adaptive_apex/alpha/planted.py: mentions Wilson"]


def test_plant_p2_an_exempt_module_importing_the_detection_side_reads_red():
    real = _package_sources()[_EXEMPT]
    planted = {_EXEMPT: "from adaptive_apex.alpha.breadth_thrust_sizing import thrusts\n" + real}
    assert _offenders(planted) == [
        f"{_EXEMPT}: exempt under CL-630 but imports ['adaptive_apex.alpha.breadth_thrust_sizing']"]


def test_plant_p2b_a_local_import_of_the_detection_side_reads_red():
    real = _package_sources()[_EXEMPT]
    planted = {_EXEMPT: real + "\n\ndef _planted():\n    import adaptive_apex.scenarios\n"}
    assert _offenders(planted) == [f"{_EXEMPT}: exempt under CL-630 but imports ['adaptive_apex.scenarios']"]


def test_plant_p2c_a_relative_import_of_the_detection_side_reads_red():
    real = _package_sources()[_EXEMPT]
    planted = {_EXEMPT: real + "\n\ndef _planted():\n    from ..research import judge\n"}
    assert _offenders(planted) == [f"{_EXEMPT}: exempt under CL-630 but imports ['adaptive_apex.research']"]


def test_plant_p3_an_exempt_module_defining_a_precision_function_reads_red():
    real = _package_sources()[_EXEMPT]
    planted = {_EXEMPT: real + "\n\ndef detector_precision():\n    return 0.0\n"}
    assert _offenders(planted) == [f"{_EXEMPT}: def detector_precision"]


def test_twin_p4_the_exempt_modules_and_a_comment_only_mention_read_green():
    """The twin of every plant above: the two exempt modules as they stand,
    and a non-exempt module naming Wilson only in a `#` comment (rule 2;
    CL-630's own fault-class line in health/benchmark.py is that case)."""
    sources = _package_sources()
    twin = {rel: sources[rel] for rel in WILSON_EXEMPT}
    twin["adaptive_apex/alpha/planted.py"] = "# the role registry's Wilson bound\nX = 1\n"
    assert _offenders(twin) == []
