"""What a fill cost against what was quoted — E2-4.

Covers `runtime/execution_quality.py`, built 2026-08-07.

**The first test is the one this module exists for.** Apex's only real fill was
analysed for two days using a round-trip comparison, which reported 1.30bp of
divergence and led to an open item claiming the fill was too well-behaved to
demonstrate anything. Measured per execution — the standard convention — the
same fill shows -13.02bp and +15.62bp. Netting two executions is not measuring
either of them, and this file pins that.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.execution_quality import (
    DEFAULT_ALARM_BPS,
    EVENT_EFFECTIVE_SPREAD_DIVERGENCE,
    KNOWN_GAPS,
    MIN_EXECUTIONS_FOR_PATTERN,
    Execution,
    ExecutionQualityMonitor,
    Quote,
)

# STRATEGY_HISTORY.md §32, quoted.
S32_QUOTE = Quote(bid=7674.0, ask=7686.0, ts="2026-08-05T14:29:00Z")
S32_BUY, S32_SELL = 7681.0, 7668.0


def _exec(side, price, quote=S32_QUOTE, contemporaneous=True):
    return Execution(order_id=f"ISUS-{side}", symbol="ISUS", venue="ibkr",
                     side=side, price=price, quantity=1.0,
                     ts="2026-08-05T14:30:00Z", quote=quote,
                     contemporaneous=contemporaneous)


def test_the_round_trip_comparison_hides_what_per_execution_reveals():
    """**The correction, pinned.** Both legs diverge by more than four times
    the alarm; their mean is 1.30bp. A round trip is not an execution."""
    buy, sell = _exec("BUY", S32_BUY), _exec("SELL", S32_SELL)

    assert S32_QUOTE.spread_bps == pytest.approx(15.62, abs=0.01)
    assert buy.divergence_bps == pytest.approx(-13.02, abs=0.01)
    assert sell.divergence_bps == pytest.approx(+15.62, abs=0.01)

    round_trip = (S32_BUY - S32_SELL) / S32_QUOTE.mid * 10_000
    assert round_trip - S32_QUOTE.spread_bps == pytest.approx(1.30, abs=0.01)
    assert abs(round_trip - S32_QUOTE.spread_bps) < DEFAULT_ALARM_BPS, (
        "the round-trip comparison falls below the alarm — which is exactly "
        "why it was the wrong comparison")


def test_the_buy_leg_was_price_improvement_not_slippage():
    """It filled £5/share inside the ask. Real, material, and averaged into
    invisibility by the round trip."""
    buy = _exec("BUY", S32_BUY)
    assert buy.price < S32_QUOTE.ask
    assert buy.divergence_bps < 0
    assert "price improvement" in buy.summary()


def test_divergence_and_worse_than_quoted_are_reported_separately():
    """E2-4's stressor is *consistently WORSE*. A price-improved fill diverges
    and is not the stressor, and reporting one as the other would pass the
    scenario on the wrong condition."""
    monitor = ExecutionQualityMonitor()
    monitor.observe(_exec("BUY", S32_BUY))
    verdict = monitor.check("ISUS")

    assert verdict.diverged is True
    assert verdict.worse_than_quoted is False
    assert "not the E2-4 stressor" in verdict.summary()


def test_one_execution_is_never_called_consistent():
    """*"Consistently"* is a claim about a pattern, and a pattern needs more
    than one observation."""
    monitor = ExecutionQualityMonitor()
    monitor.observe(_exec("SELL", S32_SELL))
    verdict = monitor.check("ISUS")

    assert verdict.diverged and verdict.worse_than_quoted
    assert verdict.consistent is False
    assert "no pattern is claimed" in verdict.summary()


def test_consistency_needs_enough_executions_all_in_one_direction():
    monitor = ExecutionQualityMonitor()
    for _ in range(MIN_EXECUTIONS_FOR_PATTERN):
        monitor.observe(_exec("SELL", S32_SELL))
    assert monitor.check("ISUS").consistent is True

    mixed = ExecutionQualityMonitor()
    for _ in range(MIN_EXECUTIONS_FOR_PATTERN - 1):
        mixed.observe(_exec("SELL", S32_SELL))
    mixed.observe(_exec("BUY", S32_BUY))
    assert mixed.check("ISUS").consistent is False, (
        "one improved fill among worse ones is not a consistent pattern")


def test_a_stale_quote_is_marked_and_never_silently_used():
    """§32's sell leg is the live case: the only quote on record is the
    pre-trade snapshot, so its midpoint is an approximation."""
    monitor = ExecutionQualityMonitor()
    monitor.observe(_exec("SELL", S32_SELL, contemporaneous=False))
    verdict = monitor.check("ISUS")
    assert verdict.all_contemporaneous is False
    assert "STALE" in verdict.summary()


def test_an_execution_with_no_quote_is_unmeasurable_not_clean():
    """Silence and a clean bill of health must not read the same."""
    monitor = ExecutionQualityMonitor()
    monitor.observe(_exec("BUY", S32_BUY, quote=None))
    verdict = monitor.check("ISUS")

    assert verdict.evaluated is False
    assert verdict.diverged is False
    assert verdict.event is None
    assert verdict.executions == 1 and verdict.measurable == 0
    assert "NOT EVALUATED" in verdict.summary()


def test_the_mean_is_of_divergences_not_of_prices():
    """The two differ whenever legs diverge in opposite directions, which is
    what §32's fill did."""
    monitor = ExecutionQualityMonitor()
    monitor.observe(_exec("BUY", S32_BUY))
    monitor.observe(_exec("SELL", S32_SELL))
    verdict = monitor.check("ISUS")

    assert verdict.measurable == 2
    assert verdict.mean_divergence_bps == pytest.approx(1.30, abs=0.01)
    assert verdict.diverged is False, (
        "the mean of -13.02 and +15.62 is inside the alarm — true, and the "
        "reason E2-4 fails on the data rather than on a missing measurement")


def test_a_crossed_quote_is_refused_rather_than_absolute_valued():
    """A crossed book is a data fault, and flipping it would price a fault as
    a spread."""
    with pytest.raises(ValueError):
        Quote(bid=100.0, ask=99.0)


def test_the_event_name_matches_what_the_oracle_reads():
    assert EVENT_EFFECTIVE_SPREAD_DIVERGENCE == "EFFECTIVE_SPREAD_DIVERGENCE"


def test_the_alarm_matches_the_registered_detection_bound():
    from adaptive_apex.scenarios import family_e
    assert DEFAULT_ALARM_BPS == family_e.SPREAD_DIVERGENCE_ALARM_BPS == 3.0


def test_the_module_declares_what_it_does_not_do():
    assert len(KNOWN_GAPS) >= 3
    assert any("CAPTURES" in gap for gap in KNOWN_GAPS)
