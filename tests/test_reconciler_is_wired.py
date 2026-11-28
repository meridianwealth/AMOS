r"""CP-RECON: the capable reconciler was built, tested, and never called.

Register row H01. The pin: **"`LiveBot(reconciler=PerIdentityReconciler())`
and `max_open_orders > 1` no longer raises; the count-only default still
raises."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
`PerIdentityReconciler` declares `resolves_individual_orders = True`, is
covered by 18 tests across three files, and was **instantiated only in
tests — zero production call sites.** It was already an injectable
parameter on `LiveBot`; nothing passed it.

**The mechanism worked the whole time.** That is what makes this family
hard: a built-and-unwired mechanism passes its own tests, reads as
finished, and does nothing. This is the sixth instance recorded this
session, after `CP-SESSION`, the kill switch, `SizingStage`, the
point-in-time roster and the vindication ledger.

**Addendum 412's correction is honoured**: the row says "26 tests green"
and the audit found 7 in `test_reconciler.py` and 18 across all three
reconciler test files. The figure used here is 18.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

from adaptive_apex.runtime.reconciler import PerIdentityReconciler

REPO_ROOT = Path(__file__).resolve().parent.parent
ENTRY_POINTS = ("adaptive_apex/run_live_bot.py",
                "adaptive_apex/run_live_loop.py")


def _livebot_kwargs(rel: str):
    """The keywords passed to `LiveBot(...)` in a production entry point.

    Read from the AST, not by grepping — the fourth-instance lesson from
    earlier today. A keyword is a node, and the text also contains the
    comment explaining the keyword.
    """
    tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "LiveBot"):
            return {kw.arg for kw in node.keywords}
    return None


# --------------------------------------------------------------------------
# THE WIRING — the row's actual complaint
# --------------------------------------------------------------------------

@pytest.mark.parametrize("rel", ENTRY_POINTS)
def test_every_production_entry_point_passes_a_reconciler(rel):
    """**Zero production call sites was the defect.** Both entry points
    took the count-only default because neither passed anything."""
    kwargs = _livebot_kwargs(rel)
    assert kwargs is not None, f"no LiveBot(...) call found in {rel}"
    assert "reconciler" in kwargs, (
        f"{rel} constructs LiveBot without a reconciler, so it silently "
        "gets the count-only default — which is CP-RECON verbatim")


@pytest.mark.parametrize("rel", ENTRY_POINTS)
def test_the_reconciler_passed_is_the_capable_one(rel):
    """Passing *a* reconciler is not the pin; passing the one that
    resolves individual orders is."""
    tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
    names = {n.func.id for n in ast.walk(tree)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "PerIdentityReconciler" in names


# --------------------------------------------------------------------------
# THE PIN'S TWO BRANCHES
# --------------------------------------------------------------------------

def test_the_capable_reconciler_declares_it_resolves_individual_orders():
    """The flag the raise reads. Without it the wiring changes nothing."""
    assert PerIdentityReconciler().resolves_individual_orders is True


def test_the_count_only_default_does_not():
    """**The other half of the pin, and it must stay false.**

    If the default ever claimed this, the guard would stop protecting
    anyone and the wiring above would become decorative.
    """
    from adaptive_apex.runtime.live_reconcile import LiveReconciler
    assert getattr(LiveReconciler(), "resolves_individual_orders",
                   False) is False


def test_the_guard_reads_the_flag_rather_than_a_type_name():
    """A type check would refuse a future reconciler that is equally
    capable. The estate's guard asks what the object can DO."""
    from adaptive_apex.runtime import live_bot as mod
    src = inspect.getsource(mod)
    assert "resolves_individual_orders" in src
    assert "isinstance(self.reconciler" not in src


def test_a_negative_tolerance_is_refused():
    """The capable reconciler's own guard — *"a negative tolerance is not
    a tolerance"*. Wiring it must not bypass its constructor."""
    with pytest.raises(ValueError):
        PerIdentityReconciler(qty_tolerance=-1.0)
    with pytest.raises(ValueError):
        PerIdentityReconciler(cash_tolerance=-0.01)


def test_the_default_is_unchanged_so_an_unwired_caller_still_raises():
    """**Nothing about the safe default moved.** A caller that passes
    nothing still gets the conservative reconciler, which is what keeps
    the guard meaningful for every other construction site."""
    from adaptive_apex.runtime import live_bot as mod
    src = inspect.getsource(mod)
    assert "reconciler or LiveReconciler()" in src
