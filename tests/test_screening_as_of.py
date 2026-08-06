"""Open item #48 — the eligibility registry's lower date bound, and the
backtest escape hatch that had to be built alongside it.

Two things are under test and they pull in opposite directions, which is the
point.

**The floor.** `EligibilityRegistry.resolve` enforced `expires_on` and never
`assessed_on`, so a screening performed in May 2026 answered `CONDITIONAL,
may_open_new=True` for a decision dated 2017 — silently, with no exclusion
recorded. The expiry worked; the floor did not exist. It now raises, matching
`CostScheduleAbsent`: no default, no nearest match, no silent answer.

**The hatch.** That floor immediately barred every backtest whose bars predate
the screening record — S023's 2015-2026 ISUS run being the live case. Ruled by
Hussain 2026-08-06: a backtest is not a decision, so screening resolves once at
the run date, threaded as `RuntimePipeline(screening_as_of=...)`, **and every
result produced under it carries the date so the gap cannot go unreported.**

The tests below are mostly about the hatch not becoming a hole.
"""

from __future__ import annotations

from datetime import date

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    EligibilityAbsent,
    EligibilityNotYetAssessed,
    build_default_registry,
)
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.scenarios.apex_harness import _instrument, _market_event


# ----------------------------------------------------------------- the floor

def test_a_lookup_before_the_assessment_date_raises():
    """The defect itself, pinned. BTC-USD/kraken is assessed 2026-05-31."""
    reg = build_default_registry()
    with pytest.raises(EligibilityNotYetAssessed) as exc:
        reg.resolve(asset_id="BTC-USD", venue="kraken", as_of=date(2017, 1, 1))

    msg = str(exc.value)
    assert "2026-05-31" in msg, "the message must name the assessment date"
    assert "does not apply backwards" in msg
    # The same discipline the cost registry states in its own message.
    assert "no nearest match" in msg


def test_the_upper_bound_still_works_and_is_not_a_raise():
    """Expiry and pre-assessment are different events and must stay different.

    An expired record still answers — it says `may_open_new=False` with the
    expiry recorded as a reason, because the registry HAS assessed the
    question and the answer went stale. A pre-assessment lookup cannot answer
    at all, because there was nothing to go stale.
    """
    reg = build_default_registry()
    ans = reg.resolve(asset_id="BTC-USD", venue="kraken", as_of=date(2030, 1, 1))
    assert ans.may_open_new is False
    assert any("expired" in r for r in ans.reasons)


def test_not_yet_assessed_is_caught_by_anything_watching_for_absence():
    """Callers already written to fail closed on an absent record must fail
    closed on this too, without being rewritten. That is why it subclasses
    `EligibilityAbsent` rather than standing alone."""
    reg = build_default_registry()
    with pytest.raises(EligibilityAbsent):
        reg.resolve(asset_id="BTC-USD", venue="kraken", as_of=date(2017, 1, 1))


# ------------------------------------------------------------------ the hatch

def _event(ts: str) -> dict:
    return _market_event(ts=ts)


def test_a_live_pipeline_has_no_screening_override():
    """The default is the safe one. A pipeline nobody configured specially
    resolves screening at the decision's own date, which is what makes the
    floor mean anything on a live path."""
    assert RuntimePipeline().screening_as_of is None


def test_without_the_override_a_historical_bar_is_refused():
    """The floor reaching the pipeline, not just the registry."""
    with pytest.raises(EligibilityAbsent):
        RuntimePipeline().process_market_event(
            instrument=_instrument(),
            market_event=_event("2017-01-01T00:00:00Z"))


def test_with_the_override_the_same_bar_gets_past_compliance():
    """The hatch working, on the same input that the test above refuses.

    It does not complete — it dies at the cost registry, which has its own
    lower bound and keeps it (see `test_the_override_does_not_reach_cost`).
    What matters here is WHICH control stops it: the eligibility floor is no
    longer the one raising, so screening genuinely resolved at the run date.

    A real backtest supplies a cost model spanning its window
    (`build_backtest_cost_model`), which is why S023 runs end to end and this
    two-line pipeline does not.
    """
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    p = RuntimePipeline(screening_as_of=date(2026, 8, 6))
    with pytest.raises(CostScheduleAbsent):
        p.process_market_event(
            instrument=_instrument(),
            market_event=_event("2017-01-01T00:00:00Z"))


def test_every_result_under_the_override_carries_the_disclosure():
    """**The load-bearing test in this file.**

    The ruling made the disclosure mandatory: a backtest must not be able to
    report returns without also reporting that its eligibility was never
    verified for the simulated period. A comment cannot enforce that and a log
    line can be dropped, so it rides on the result object itself.

    Deliberately checked on a bar where the override changed **nothing** — a
    date the record covers anyway. The field must record that the override was
    IN EFFECT, not merely that it altered an answer. A disclosure that appears
    only when it happened to matter is one a reader cannot rely on, because
    its absence would mean two different things.
    """
    p = RuntimePipeline(screening_as_of=date(2026, 8, 6))
    result = p.process_market_event(
        instrument=_instrument(), market_event=_event("2026-08-01T00:00:00Z"))
    assert result.screening_as_of == "2026-08-06"
    assert result.stage == "COMPLETE", (
        "this bar should resolve normally — if it does not, the test is no "
        "longer checking what it claims to"
    )


def test_a_result_without_the_override_carries_no_disclosure():
    """The negative control. If `screening_as_of` were set on every result,
    the field would be decoration rather than a signal — present on live
    decisions it says nothing about."""
    p = RuntimePipeline()
    result = p.process_market_event(
        instrument=_instrument(), market_event=_event("2026-08-01T00:00:00Z"))
    assert result.screening_as_of is None


def test_the_override_does_not_reach_cost():
    """Cost must still resolve at the BAR date.

    The two dates answer different questions, and collapsing them would make a
    backtest price 2017 trades at 2026 fees while calling itself a historical
    simulation. Verified by the exception: with screening overridden, the 2017
    bar gets past compliance and dies at the cost registry instead — which is
    the bitemporal cost rule still doing its job.
    """
    from adaptive_apex.execution.cost_registry import CostScheduleAbsent

    p = RuntimePipeline(screening_as_of=date(2026, 8, 6))
    with pytest.raises(CostScheduleAbsent):
        p.process_market_event(
            instrument=_instrument(),
            market_event=_event("2017-01-01T00:00:00Z"))


def test_the_s023_backtest_sets_a_fixed_screening_date_not_a_clock_read():
    """A run date read off the wall clock would make the backtest
    non-reproducible — the determinism rule, and the reason this constant is
    a literal that must be bumped deliberately."""
    import ast
    import pathlib

    src = pathlib.Path("scripts/s023_backtest.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    assigns = [n for n in ast.walk(tree)
               if isinstance(n, ast.Assign)
               and any(getattr(t, "id", None) == "SCREENING_AS_OF"
                       for t in n.targets)]
    assert len(assigns) == 1, "SCREENING_AS_OF should be assigned exactly once"
    call = assigns[0].value
    assert isinstance(call, ast.Call) and call.func.id == "date"
    assert all(isinstance(a, ast.Constant) for a in call.args), (
        "SCREENING_AS_OF must be a literal date, never date.today() or a "
        "value derived from one"
    )
    assert "screening_as_of=SCREENING_AS_OF" in src, (
        "the constant exists but is not passed to the pipeline"
    )
