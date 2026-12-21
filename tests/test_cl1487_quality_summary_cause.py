"""CL-1487 (F02, session A14): the execution-quality summary names the cause of 'no pattern'.

Before the fix, `ExecutionQualityVerdict.summary` appended "fewer than 3 executions, so no pattern is
claimed" to EVERY diverged, not-consistent verdict. That includes ten executions with one improved,
three consistently improved executions, and a monitor built with its own `min_for_pattern`. The note goes
onto the EFFECTIVE_SPREAD_DIVERGENCE event the E2-4 harness records, so a reader was told to wait for
more fills when the count was already met.

The worlds are those measured in research/R-F02-1-rulings-1163-1271.md section 1.4 (w7, w4, w8). They
are built in-process and nothing is written. The RED plants fail on HEAD; the GREEN twins run the same
path on a verdict whose cause really is a short sample, or that really is consistent.
"""
from adaptive_apex.runtime.execution_quality import (
    Execution, ExecutionQualityMonitor, MIN_EXECUTIONS_FOR_PATTERN, Quote)

MID = 100.0
QUOTE = Quote(bid=99.9, ask=100.1)          # 20.00bp quoted width


def _fill(i, divergence_bps, symbol="BTC-USD"):
    """A buy whose effective spread is the quoted 20bp plus `divergence_bps`."""
    effective = QUOTE.spread_bps + divergence_bps
    price = MID * (1.0 + effective / 20_000.0)
    return Execution(order_id=f"o{i}", symbol=symbol, venue="kraken", side="buy",
                     price=price, quantity=1.0, quote=QUOTE)


def _verdict(divergences, *, min_for_pattern=MIN_EXECUTIONS_FOR_PATTERN, symbol="BTC-USD"):
    mon = ExecutionQualityMonitor(min_for_pattern=min_for_pattern)
    for i, d in enumerate(divergences):
        mon.observe(_fill(i, d, symbol))
    return mon.check(symbol)


# ---- RED plants: the wrong cause was printed on HEAD ---------------------------------------------

def test_red_w7_mixed_sign_over_ten_is_not_called_a_short_sample():
    v = _verdict([7.0] * 9 + [-2.0])                        # w7: nine worse, one improved
    assert v.diverged and v.worse_than_quoted and not v.consistent
    s = v.summary()
    assert "fewer than" not in s, s
    assert v.no_pattern_reason == "mixed"
    assert "9 of 10" in s, s


def test_red_w8_consistent_improvement_is_not_called_a_short_sample():
    v = _verdict([-15.0, -15.0, -15.0])                     # w8: three fills each 15bp improved
    assert v.diverged and not v.worse_than_quoted and not v.consistent
    s = v.summary()
    assert "fewer than" not in s, s
    assert v.no_pattern_reason == "improvement"
    assert "price improvement, not the E2-4 stressor" in s, s


def test_red_w4_three_with_one_improved_names_the_mix():
    v = _verdict([12.0, 12.0, -1.0], symbol="ISUS")          # w4: count met, one improved
    assert v.diverged and not v.consistent
    assert v.no_pattern_reason == "mixed"
    assert "fewer than" not in v.summary()


def test_red_the_monitors_own_minimum_is_the_one_named():
    v = _verdict([6.0] * 4, min_for_pattern=5)              # four worse, monitor wants five
    assert v.no_pattern_reason == "too_few"
    assert v.min_for_pattern == 5
    assert "fewer than 5 executions" in v.summary()


# ---- GREEN twins: same path, the cause really is what the old note said ---------------------------

def test_green_two_worse_is_still_a_short_sample_in_the_old_words():
    v = _verdict([8.0, 8.0])                                # the section 32 shape: n=2
    assert v.no_pattern_reason == "too_few"
    assert (f"fewer than {MIN_EXECUTIONS_FOR_PATTERN} executions, so no pattern is claimed"
            in v.summary())


def test_green_three_worse_is_consistent_and_carries_no_note():
    v = _verdict([6.0, 6.0, 6.0])
    assert v.consistent and v.no_pattern_reason is None
    s = v.summary()
    assert "WORSE than quoted" in s and "pattern" not in s, s


def test_green_within_the_alarm_carries_no_pattern_note():
    v = _verdict([1.0, -1.0, 0.5])
    assert not v.diverged and v.no_pattern_reason is None
    assert "pattern" not in v.summary()
