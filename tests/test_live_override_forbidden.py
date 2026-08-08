"""Live override stays forbidden — Option B, ruled 2026-08-07.

The joint disposition of #56 and #57 permitted **one** thing: the registry may
express a phase-conditioned schedule, on the same terms as any other — dated,
measured, single-source, reading no live value at decision time.

It re-affirmed as forbidden the thing that looks adjacent and is not: **an
observation changing the cost used for the decision being made now.**
`spread_monitor.py`'s `KNOWN_GAPS` called that a governance act before the
ruling existed:

> *"Feeding an observed spread back into the resolved cost would mean overriding
> a registered schedule with an observation, which is a governance act: the
> registry's whole discipline is that a cost figure comes from a dated, measured
> schedule and never from a live reading."*

**These tests make the forbidden half enforceable instead of merely written.**
A permission and a prohibition issued in the same breath are easy to conflate
later, and the prohibition is the half with no natural advocate.
"""
import ast
import pathlib

import pytest

PACKAGE = pathlib.Path(
    __import__("adaptive_apex").__file__).resolve().parent

#: The modules that PRODUCE a resolved cost. If either ever reads a live
#: observation, the single-source discipline is broken at its origin — which is
#: R-002 exactly, and R-002 is the defect this whole programme exists to close.
COST_RESOLUTION_PATH = ("execution/cost_registry.py", "execution/cost_model.py")

#: Modules that carry OBSERVATIONS. Legitimate everywhere except the cost path.
OBSERVATION_MODULES = ("intraday_spread_profile", "spread_monitor",
                       "execution_quality")


def _imported_names(path: pathlib.Path) -> set:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{a.name}" for a in node.names)
    return names


@pytest.mark.parametrize("relative", COST_RESOLUTION_PATH)
def test_the_cost_path_imports_no_observation_module(relative):
    """**The load-bearing guard of Option B's forbidden half.**

    A cost figure comes from a dated, measured schedule and never from a live
    reading. The cleanest way for that to stop being true is an import.
    """
    path = PACKAGE / relative
    assert path.is_file(), f"{relative} moved — update this guard deliberately"
    imported = _imported_names(path)
    offending = sorted(name for name in imported
                       if any(obs in name for obs in OBSERVATION_MODULES))
    assert not offending, (
        f"{relative} imports {offending}. Option B permits a phase-conditioned "
        "SCHEDULE, dated and measured; it forbids an observation reaching the "
        "cost used for the decision being made now. If this is a deliberate "
        "change, it needs a ruling, not a passing test.")


def test_the_shipped_profile_registry_is_still_empty():
    """Option B permits the structure. It registered no profile, and there is
    no matched-venue data to register."""
    from adaptive_apex.execution.intraday_spread_profile import (
        build_default_profile_registry)
    assert build_default_profile_registry().profiles == ()


def test_no_profile_is_pricing_eligible_for_a_traded_pair():
    from adaptive_apex.execution.intraday_spread_profile import (
        build_default_profile_registry)
    reg = build_default_profile_registry()
    for instrument, venue in (("BTC-USD", "kraken"), ("ISUS", "ibkr")):
        assert reg.pricing_eligible_for(instrument, venue) is False


def test_the_venue_guard_still_refuses_a_cross_venue_profile():
    """The other half of why no observation reaches a price: a profile observed
    at one venue may not speak for another, whatever Option B permits."""
    import datetime as dt

    from adaptive_apex.execution.intraday_spread_profile import (
        IntradayProfileMisuse, IntradaySpreadProfile, PhaseBasis, summarise)

    profile = IntradaySpreadProfile(
        instrument_id="BTC-USD", source_venue="kraken",
        basis=PhaseBasis.UTC_HOUR,
        observed_from=dt.date(2026, 8, 1), observed_to=dt.date(2026, 8, 2),
        buckets={"09": summarise("09", [1.0, 2.0])})
    with pytest.raises(IntradayProfileMisuse):
        profile.spread_for("09", execution_venue="ibkr")


def test_the_monitor_still_declines_to_supply_a_cost():
    """`SpreadMonitor` reports a divergence and refuses anything further. Option
    B did not change that, and its KNOWN_GAPS says why."""
    from adaptive_apex.runtime import spread_monitor

    assert not hasattr(spread_monitor.SpreadMonitor, "resolved_cost")
    assert not hasattr(spread_monitor.SpreadMonitor, "override_cost")
    gaps = " ".join(spread_monitor.KNOWN_GAPS)
    assert "governance act" in gaps
