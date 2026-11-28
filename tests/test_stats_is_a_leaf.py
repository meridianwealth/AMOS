"""`adaptive_apex.stats` must import nothing from `adaptive_apex`.

**THE GAP THIS CLOSES (2026-08-27).** `compliance/shortlist.py` had become the
estate's shared correlation library by accident: five modules across
`research/` and `runtime/` imported date alignment and a Pearson coefficient
from a COMPLIANCE module. Nothing there was wrong — the direction was.

Moving the arithmetic to `stats/` only helps while `stats/` stays a LEAF. The
moment it imports back into the estate it becomes another mid-layer, and a
mid-layer that everything depends on is exactly what was just unwound. A cycle
would be worse still: it turns a layering problem into a debugging one.

**WHAT THIS DOES THAT A CONVENTION WOULD NOT.** A docstring saying "keep this
dependency-free" is advice, and advice is followed until someone needs one
import. This fails on that import, in the commit that adds it, naming the line.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

STATS = Path(__file__).resolve().parents[1] / "adaptive_apex" / "stats"


def _modules():
    return sorted(STATS.rglob("*.py"))


def test_the_package_exists_and_has_modules():
    """A vacuously-passing leaf test would be worse than no test: it would
    report a guarantee about a package that had quietly been emptied."""
    modules = _modules()
    assert modules, f"no python modules found under {STATS}"
    assert any(m.name != "__init__.py" for m in modules), (
        "stats/ holds only __init__.py — the primitives it exists for are "
        "somewhere else, and this test is guarding nothing")


@pytest.mark.parametrize("module", _modules(), ids=lambda p: p.name)
def test_no_module_imports_from_adaptive_apex(module):
    tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("adaptive_apex"):
                    offenders.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            # `level > 0` is a relative import, which inside this package is
            # still an intra-package edge and therefore fine.
            if node.level == 0 and (node.module or "").startswith("adaptive_apex"):
                offenders.append((node.lineno, node.module))
    assert not offenders, (
        f"{module.name} imports from adaptive_apex at {offenders}. `stats/` is "
        "a leaf: it holds arithmetic that carries no section number, no ruling "
        "and no threshold, and it must be importable by every layer without "
        "creating a cycle. If the primitive genuinely needs estate context, it "
        "does not belong here — put it beside the thing that gives it meaning.")


def test_nothing_in_stats_carries_a_section_number_or_a_ruling_id():
    """The other half of the boundary, and the one a leaf check cannot see.

    A constant citing §46 or an R-CL id would be an architecture opinion, and
    an architecture opinion in a package the whole estate imports is how a
    threshold chosen for one question silently becomes the default for
    another. `MIN_OVERLAP` and `CLUSTER_LINKAGE` stayed in `shortlist` for
    exactly this reason.
    """
    import re
    pattern = re.compile(r"§\s*\d+|R-[A-Z]{2,4}-\d+")
    offenders = {}
    for module in _modules():
        hits = pattern.findall(module.read_text(encoding="utf-8"))
        if hits:
            offenders[module.name] = sorted(set(hits))
    assert not offenders, (
        f"stats/ cites architecture sections or rulings: {offenders}. That is "
        "a domain opinion, and it belongs beside the domain, not in the leaf "
        "every layer imports.")
