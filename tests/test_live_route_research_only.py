r"""`G26 CP-FX-VENUE` — RESEARCH-ONLY, signed by Hussain 2026-10-01.

**THE DISPOSITION.** CHFSGD.FOREX and MXNZAR.FOREX are research-only: strategies
keep running on them and keep producing paper evidence, and nothing may ever be
promoted to live money on them.

**THE GAP THE DISPOSITION EXPOSED, and it is the reason this file exists.**
`t2_promotion_gate`'s criteria were (a) parity streak, (b) trade count, (c)
containment, (d) the CI gate. **Not one asked whether the instrument could be
traded at all**, so a strategy on an instrument with no live route could satisfy
every criterion and promote to live money. The gate now carries (e).

**WHY A SEPARATE DECLARATION FROM `GROUP_B_RESEARCH_ONLY`.** That tuple exists and
holds ICP/SUI/RENDER/DOGE on the same shape — but its ground is ARCH-06 §8's
Sharia determination and it is keyed on crypto assets. These two are fx pairs held
back by a VENUE fact. One tuple answering both questions would leave a reader
unable to tell which reason applied to which row.

**WHAT WAS MEASURED** (addendum 471, authenticated gateway, 2026-10-01): MXN.ZAR,
MXNZAR, ZAR.MXN, CHF.SGD, CHFSGD and SGD.CHF all return "No contracts found",
while all four USD legs and CHF.ZAR exist. **WHY SYNTHETIC IS NOT A ROUTE:** the
legs are cheap (MXN.ZAR synthetic spread 2.436 bps, tighter than its registered
6.00) but a synthetic round trip is four orders at a USD 2.00 minimum each — about
USD 16,000 a trade to be sane, against a GBP 1,000 total pilot ceiling.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.live_route import (
    NO_LIVE_ROUTE, is_research_only, live_route_absent_reason,
)
from adaptive_apex.testing.promotion_judge import t2_promotion_gate


# ------------------------------------------------------------ the declaration

@pytest.mark.parametrize("spelling", [
    "MXNZAR.FOREX", "MXNZAR", "MXN.ZAR", "mxnzar.forex",
    "CHFSGD.FOREX", "CHFSGD", "CHF.SGD", "chfsgd",
])
def test_every_spelling_a_caller_might_hold_resolves(spelling):
    """Callers hold the suffixed and unsuffixed forms in different stores, and a
    marking that missed one would let the instrument through under its other
    name."""
    assert is_research_only(spelling) is True
    assert live_route_absent_reason(spelling)


def test_CHFZAR_is_NOT_research_only_because_it_DOES_exist():
    """The discriminating case. CHF.ZAR has conid 208558349, quotes realtime and
    was measured at 1.3082 bps the same day — a blanket fx marking would have
    barred a tradeable instrument."""
    assert is_research_only("CHFZAR.FOREX") is False
    assert live_route_absent_reason("CHFZAR.FOREX") is None


def test_an_unknown_instrument_reads_NONE_and_that_is_not_a_PRESENCE():
    """`None` means no RECORDED absence. The declaration cannot vouch for an
    instrument nobody enumerated, and its docstring says so."""
    assert live_route_absent_reason("SOMETHING-NEVER-CHECKED") is None
    from adaptive_apex.execution import live_route
    assert "not a verified presence" in live_route.live_route_absent_reason.__doc__


def test_each_reason_names_the_MEASUREMENT_and_the_DISPOSITION():
    """A bare set would bar an instrument without saying on what ground."""
    for inst, reason in NO_LIVE_ROUTE.items():
        assert "No contracts found" in reason, inst
        assert "addendum 471" in reason, inst
        assert "RESEARCH-ONLY" in reason, inst
        assert "2026-10-01" in reason, inst


def test_the_reason_explains_why_SYNTHETIC_is_not_a_route():
    """The spread is not the obstacle and the record must not imply it is — the
    legs are TIGHTER than the registered figures. The fee floor is the obstacle."""
    for reason in NO_LIVE_ROUTE.values():
        assert "synthetic" in reason.lower()
        assert "USD 2.00" in reason
        assert "GBP 1,000" in reason


# ------------------------------------------------------- the gate criterion

def _passing_gate(**over):
    kw = dict(parity_streak_unbroken=True, paper_trade_count=5,
              expected_trade_range=(1, 10), paper_shortfall_mean_bps=0.0,
              cost_dial_bps=100.0, pooled_shortfalls_bps=[0.0] * 40)
    kw.update(over)
    return t2_promotion_gate(**kw)


def test_a_research_only_instrument_CANNOT_pass_the_gate():
    """**The disposition, made mechanical.** Everything else is satisfied."""
    clean = _passing_gate()
    assert clean.conditions["e_live_route_exists"] is True

    barred = _passing_gate(
        live_route_absent_reason=live_route_absent_reason("MXNZAR.FOREX"))
    assert barred.conditions["e_live_route_exists"] is False
    assert barred.passed is False
    assert "NO LIVE ROUTE" in barred.reason
    assert "No contracts found" in barred.reason


def test_the_criterion_is_NAMED_on_every_result_and_not_only_on_failure():
    """A criterion that appears only when it fires cannot be audited for having
    been asked."""
    assert "e_live_route_exists" in _passing_gate().conditions


def test_the_gate_is_UNCHANGED_for_every_existing_caller():
    """Additive: the parameter defaults to None, so nothing that passed before
    may start failing. This is what licensed adding a criterion to a live gate
    rather than deferring it."""
    assert _passing_gate().passed is True


def test_the_runner_actually_passes_the_lookup():
    """**The silent-pass risk, pinned structurally.** The parameter defaults to
    `None`, so a runner that forgets it gets a pass on criterion (e) while
    looking compliant. A behavioural test on the gate cannot see that; only the
    call site can."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1]
           / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "from adaptive_apex.execution.live_route import" in src
    assert "live_route_absent_reason=live_route_absent_reason(" in src


def test_paper_is_UNAFFECTED_which_is_the_point_of_research_only():
    """Research-only bars PROMOTION, not participation. The eight paper
    strategies on these two crosses keep running — striking them would have cost
    8 of 15, and the book produces 8 fills in total."""
    barred = _passing_gate(
        live_route_absent_reason=live_route_absent_reason("CHFSGD.FOREX"))
    # Every other criterion still evaluated and still met: the strategy is being
    # measured, not excluded.
    for k, v in barred.conditions.items():
        if k != "e_live_route_exists":
            assert v is True, k
