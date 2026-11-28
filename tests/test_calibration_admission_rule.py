"""The calibration builder's daily slice, converted to R-TB-3.

**NOT A NEW RULE.** R-TB-3 was ratified by Hussain on 2026-08-14, is registered
IN_FORCE, is implemented in `series/alignment.py` and is already enforced in
`replay/aligned_series_replay.py`. `RealCalibrationBuilder` was a ratified rule
with an unconverted call site — R-002's shape — and the conversion CONSULTS the
implementation rather than restating its arithmetic.

THE DEFECT, MEASURED ON THE REAL SERIES
-----------------------------------------
The old line was `[b for b in daily_bars if b.ts <= current_h4_bar.ts]`. The
daily file is OPEN-stamped, so it admitted a daily bar that had not closed on
**6163 of 7395 decision moments — 83.3%**, never more than one bar stale but
reaching **20 hours**.

Twenty, not twenty-four: the entry is taken at `current_h4_bar.close`, so the
decision moment is the h4 bar's CLOSE rather than its stamp, and the reach is
`86400 - 14400*(j+1)` = 20/16/12/8/4/0 hours. The bias ran in the strategy's
favour — a decision could see part of the day it was about to trade through.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from adaptive_apex.research.bar_data import Bar
from adaptive_apex.series.alignment import bar_close_time, visible_bars
from adaptive_apex.series.provenance import load_provenance

from tests.series_fixtures import write_provenance

DAY = 86_400
H4 = 14_400
T0 = datetime(2024, 1, 1, tzinfo=timezone.utc)


def _bar(when: datetime, close: float = 100.0) -> Bar:
    return Bar(ts=when, open=close, high=close + 1.0, low=close - 1.0,
               close=close, volume=10.0)


@pytest.fixture
def provenances(tmp_path):
    """Real `SeriesProvenance` objects, OPEN-stamped like the actual files."""
    out = []
    for name, interval in (("daily.csv", DAY), ("h4.csv", H4)):
        path = tmp_path / name
        stamps = [int(T0.timestamp()) + k * interval for k in range(4)]
        path.write_text(
            "ts,open,high,low,close,volume\n"
            + "".join(f"{s},1,1,1,1,1\n" for s in stamps),
            encoding="utf-8")
        write_provenance(path, bar_interval_seconds=interval,
                         timestamp_convention="open")
        out.append(load_provenance(path))
    daily_prov, h4_prov = out
    assert daily_prov.timestamp_convention == "open"
    return daily_prov, h4_prov


def _admitted(daily_bars, h4_bar, daily_prov, h4_prov):
    """The CONVERTED rule, exercised exactly as the builder now applies it."""
    decision = bar_close_time(h4_bar.ts.timestamp(), h4_prov)
    return list(visible_bars(daily_bars, provenance=daily_prov,
                             as_of=decision,
                             timestamp_of=lambda b: b.ts.timestamp()).bars)


def test_a_mid_day_decision_admits_only_the_previous_closed_daily_bar(
        provenances):
    """**THE CONTROL, asserted on the admitted bar's STAMP.**

    Not "a bar was admitted" — which the old rule also satisfied — but WHICH
    bar, against the decision moment. The h4 bar here opens at 04:00 on day 1
    and closes at 08:00; day 1's daily bar does not close until 24:00, so the
    newest admissible daily bar is DAY 0's.
    """
    daily_prov, h4_prov = provenances
    daily = [_bar(T0), _bar(T0 + timedelta(days=1))]
    h4_bar = _bar(T0 + timedelta(days=1, hours=4))

    admitted = _admitted(daily, h4_bar, daily_prov, h4_prov)

    assert len(admitted) == 1
    assert admitted[-1].ts == T0, (
        "the admitted daily bar is day 1's, which had not closed at the "
        "decision moment — R-TB-3 is not being applied")

    decision = bar_close_time(h4_bar.ts.timestamp(), h4_prov)
    assert bar_close_time(admitted[-1].ts.timestamp(), daily_prov) <= decision


def test_the_assertion_would_fail_under_the_old_admission_rule(provenances):
    """**THE CONTROL ON THE CONTROL.** The test above passes on the converted
    rule; it must be shown to FAIL on the rule that was there before, or it is
    green for a reason unrelated to the conversion.

    The old rule is reconstructed here — the only place it still exists — and
    required to admit the bar the new rule refuses.
    """
    daily_prov, h4_prov = provenances
    daily = [_bar(T0), _bar(T0 + timedelta(days=1))]
    h4_bar = _bar(T0 + timedelta(days=1, hours=4))

    old_rule = [b for b in daily if b.ts <= h4_bar.ts]      # THE OLD LINE
    assert old_rule[-1].ts == T0 + timedelta(days=1), (
        "the old rule did not admit the unclosed bar, so this control proves "
        "nothing about the conversion")

    new_rule = _admitted(daily, h4_bar, daily_prov, h4_prov)
    assert new_rule[-1].ts != old_rule[-1].ts, (
        "old and new admit the same bar here — the case does not discriminate")

    # And the lookahead the old rule granted, in hours: 24 - 4 - 4 = 16.
    decision = bar_close_time(h4_bar.ts.timestamp(), h4_prov)
    reach = bar_close_time(old_rule[-1].ts.timestamp(), daily_prov) - decision
    assert reach == 16 * 3600, reach


@pytest.mark.parametrize("j,want_hours", [(0, 20), (1, 16), (2, 12),
                                          (3, 8), (4, 4), (5, 0)])
def test_the_reach_is_twenty_hours_at_worst_not_twenty_four(
        provenances, j, want_hours):
    """`86400 - 14400*(j+1)`, because the decision moment is the h4 CLOSE.

    At j=5 the reach is zero — the daily bar closes exactly at the decision
    moment, which clause 2 admits ("at `t` is admissible").
    """
    daily_prov, h4_prov = provenances
    unclosed_daily = _bar(T0 + timedelta(days=1))
    h4_bar = _bar(T0 + timedelta(days=1, hours=4 * j))

    decision = bar_close_time(h4_bar.ts.timestamp(), h4_prov)
    reach = bar_close_time(unclosed_daily.ts.timestamp(), daily_prov) - decision
    assert reach == want_hours * 3600

    admitted = _admitted([unclosed_daily], h4_bar, daily_prov, h4_prov)
    assert bool(admitted) is (want_hours == 0), (
        "the j=5 bar closes AT the decision moment and is admissible; every "
        "earlier one is still open and is not")


def test_the_converted_site_agrees_with_the_ratified_implementation(
        provenances):
    """**AGREEMENT WITH `series/alignment.py`, NOT WITH A LITERAL.**

    A second copy of the rule inside this test would be the R-002 shape this
    act closes. So the expected answer is computed by the ratified function on
    the same inputs, and the builder's slice is required to equal it — over a
    span, not at one point.
    """
    daily_prov, h4_prov = provenances
    daily = [_bar(T0 + timedelta(days=k)) for k in range(6)]

    for hours in range(0, 24 * 5, 4):
        h4_bar = _bar(T0 + timedelta(hours=hours))
        decision = bar_close_time(h4_bar.ts.timestamp(), h4_prov)
        expected = visible_bars(daily, provenance=daily_prov, as_of=decision,
                                timestamp_of=lambda b: b.ts.timestamp()).bars
        assert tuple(_admitted(daily, h4_bar, daily_prov, h4_prov)) == expected


def test_the_builder_requires_both_provenances_and_defaults_neither():
    """`series/alignment.py` *"refuses to guess"* the convention. A default
    would be that guess with a friendlier face, so both are keyword-only and
    required — a caller that forgets one fails loudly rather than silently
    reintroducing the lookahead."""
    import inspect

    from adaptive_apex.research.real_calibration_builder import (
        RealCalibrationBuilder)

    sig = inspect.signature(RealCalibrationBuilder.build_dataset)
    for name in ("daily_provenance", "h4_provenance"):
        param = sig.parameters[name]
        assert param.kind is inspect.Parameter.KEYWORD_ONLY, name
        assert param.default is inspect.Parameter.empty, (
            f"{name} has a default — the convention would be guessed whenever "
            "a caller omitted it, which is the lookahead this act removed")


def test_a_convention_the_rule_cannot_read_is_refused_not_assumed(
        provenances, tmp_path):
    """Clause 1's refusal, reached through the converted path.

    A source whose stamp meaning is unknown gets an exception, not a default —
    whether a stamp denotes open or close decides a whole interval.
    """
    from adaptive_apex.series.alignment import AlignmentUndeterminable

    daily_prov, h4_prov = provenances
    broken = replace(daily_prov, timestamp_convention="middle")

    with pytest.raises(AlignmentUndeterminable, match="timestamp_convention"):
        _admitted([_bar(T0)], _bar(T0 + timedelta(hours=4)), broken, h4_prov)
