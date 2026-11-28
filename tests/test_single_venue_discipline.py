"""Single-venue discipline: an unregistered venue must stop the run.

Open item #31. `run_paper_bot.py` hardcoded `venue="coinbase"` in two places
while the Milestone 4 cost registry has only ever held a Kraken schedule. Nine
decision records were produced against that unregistered venue, priced at 26bps
round trip by `execution/fees.py`'s pre-M4 table — a second cost source, which
is R-002 itself. Those records are left in `artifacts/paper/` on purpose: they
are evidence of what happened. These tests stop it happening again.
"""
import ast
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex import run_paper_bot
from adaptive_apex.execution.cost_registry import CostScheduleAbsent

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGE = REPO_ROOT / "adaptive_apex"


def test_unregistered_venue_raises_rather_than_resolving():
    """The whole point: no default, no nearest match, no silent fallback."""
    instrument = run_paper_bot.build_instrument("coinbase")
    with pytest.raises(CostScheduleAbsent) as excinfo:
        run_paper_bot.require_cost_schedule(instrument, date(2026, 6, 1))
    assert "coinbase" in str(excinfo.value)
    assert "No default is applied" in str(excinfo.value)


def test_registered_venue_passes_preflight():
    instrument = run_paper_bot.build_instrument("kraken")
    run_paper_bot.require_cost_schedule(instrument, date(2026, 6, 1))


def test_smoke_test_events_carry_the_requested_venue():
    """Both former hardcode sites now take the venue from one argument."""
    instrument = run_paper_bot.build_instrument("kraken")
    events = run_paper_bot.build_test_events("kraken")
    assert instrument.venue == "kraken"
    assert {event["venue"] for event in events} == {"kraken"}


def test_smoke_test_events_postdate_the_kraken_schedule():
    """April-2026 fixtures predated the 2026-05-31 schedule and never resolved."""
    events = run_paper_bot.build_test_events(run_paper_bot.SMOKE_TEST_VENUE)
    assert all(run_paper_bot.event_date(e) >= date(2026, 5, 31) for e in events)


def _string_literals(path):
    """Every str constant in the module except docstrings.

    Prose is not a hardcode: this file and `fees.py` both discuss Coinbase at
    length in their docstrings, and explaining a defect must not register as
    committing it. A string literal in executable code is a different thing.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)) and ast.get_docstring(node):
            first = node.body[0]
            docstrings.add(id(first.value))
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docstrings]


def test_no_module_hardcodes_coinbase():
    offenders = [
        path.relative_to(REPO_ROOT).as_posix()
        for path in PACKAGE.rglob("*.py")
        if any("coinbase" in value.lower() for value in _string_literals(path))
    ]
    assert offenders == [], f"coinbase reintroduced in: {offenders}"


def test_the_pre_m4_fee_table_is_unreachable_from_the_package():
    """T2 guards cost_model.py; this guards every module in the package."""
    offenders = []
    for path in PACKAGE.rglob("*.py"):
        if path.name == "fees.py":
            continue
        code = "\n".join(
            line for line in path.read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")
        )
        if "from adaptive_apex.execution.fees" in code or "FeeEngine(" in code:
            offenders.append(path.relative_to(REPO_ROOT).as_posix())
    assert offenders == [], f"pre-M4 fee table reachable from: {offenders}"
