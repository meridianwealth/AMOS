"""R-TB-3 applied: two series, one aligned stream, no lookahead.

**THE ARITHMETIC IS THE TEST.** Both fixture series are OPEN-stamped, so a bar
stamped `ts` closes at `ts + interval`, and every assertion below turns on
that one addition. Reading an open-stamped 4-hour bar as available at its
stamp is a four-hour lookahead nothing else in this estate would catch.

With `T0` the common start:

    4h bar k     opens T0 + 14400·k   closes T0 + 14400·(k+1)
    daily bar d  opens T0 + 86400·d   closes T0 + 86400·(d+1)
    decision moment t_k = T0 + 14400·(k+1)
    daily bar d visible at t_k  ⟺  86400·(d+1) ≤ 14400·(k+1)  ⟺  d ≤ (k−5)/6
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from adaptive_apex.replay.aligned_series_replay import AlignedSeriesReplay
from adaptive_apex.replay.replay_runner import ReplayRunner
from adaptive_apex.runtime.pipeline import RuntimePipeline
from adaptive_apex.series.series_set import SeriesSet
from tests.series_fixtures import (
    BARS_PER_DAY,
    DAY_SECONDS,
    H4_SECONDS,
    aggregate_to_daily,
    build_h4_bars,
    write_two_series,
)

T0 = 1_780_185_600
DAYS = 10


@pytest.fixture
def two_series(tmp_path):
    daily_path, h4_path, h4_bars, daily_bars = write_two_series(
        tmp_path, days=DAYS)
    series = SeriesSet.from_paths([daily_path, h4_path])
    return series, h4_bars, daily_bars


# ═══════════════════════ the fixture is two series, not one written twice


def test_the_daily_series_is_a_true_aggregate_not_a_relabelling():
    """**THE ANTI-FABRICATION CHECK.**

    R-BV-1 was one series written twice under two names, values equal by
    construction. Here the daily bar is the genuine OHLCV aggregate of its six
    4-hour bars, so its high is the MAX of six highs and its volume their SUM
    — quantities that are equal to a single 4-hour bar's only by coincidence.

    The precedent for checking this is in the estate: `_event` in
    test_replay_feature_integrity.py was reproducing the fabrication inside a
    fixture, writing `close_d` and `close_4h` from one close.
    """
    h4 = build_h4_bars(DAYS * BARS_PER_DAY)
    daily = aggregate_to_daily(h4)

    assert len(daily) == DAYS
    for d, bar in enumerate(daily):
        chunk = h4[d * BARS_PER_DAY:(d + 1) * BARS_PER_DAY]
        assert bar["high"] == round(max(b["high"] for b in chunk), 2)
        assert bar["low"] == round(min(b["low"] for b in chunk), 2)
        assert bar["close"] == chunk[-1]["close"]
        assert bar["volume"] == round(sum(b["volume"] for b in chunk), 2)

    # And they are not the same numbers: on at least one day the daily high
    # exceeds every one of that day's 4-hour closes, which a copy could never
    # do.
    assert any(
        daily[d]["high"] > max(b["close"] for b in
                               h4[d * BARS_PER_DAY:(d + 1) * BARS_PER_DAY])
        for d in range(DAYS))


def test_an_incomplete_trailing_day_is_dropped_not_part_aggregated():
    """A daily bar built from four of its six 4-hour bars is a bar that never
    existed — the no-carry-forward rider at construction time."""
    h4 = build_h4_bars(DAYS * BARS_PER_DAY + 4)
    assert len(aggregate_to_daily(h4)) == DAYS


def test_both_series_carry_provenance_and_pass_the_spacing_check(two_series):
    series, _, _ = two_series
    assert series.resolutions() == ("1d", "4h")
    for resolution, interval in (("1d", DAY_SECONDS), ("4h", H4_SECONDS)):
        registered = series[resolution]
        assert registered.provenance.bar_interval_seconds == interval
        assert registered.provenance.timestamp_convention == "open"
        assert registered.verification.modal_spacing_seconds == float(interval)
        assert registered.verification.multiples_seen == (1,)
        assert "SYNTHETIC" in registered.provenance.source


# ═══════════════════════════════════ R-TB-3, the arithmetic


def test_the_first_decision_moment_is_the_first_daily_close(two_series):
    """Warm-up, stated: no event until EVERY resolution has a closed bar.

    Daily bar 0 closes at T0 + 86400, which is the close of 4-hour bar 5. So
    the first five 4-hour closes yield nothing — and that absence is "the
    replay has not started", which must not share a signal with "no series is
    registered".
    """
    series, _, _ = two_series
    events = list(AlignedSeriesReplay(series).iter_market_events())

    assert len(events) == DAYS * BARS_PER_DAY - (BARS_PER_DAY - 1)
    assert events[0].ts == T0 + DAY_SECONDS
    assert events[0].staleness == {"1d": 0.0, "4h": 0.0}


def test_the_current_days_daily_bar_is_invisible_until_it_closes(two_series):
    """**THE RULE'S WHOLE POINT.**

    Through a day the decision sees YESTERDAY's daily bar. At the sixth
    4-hour close — which IS the day's close — today's daily bar becomes
    visible, because "at t" is admissible.
    """
    series, _, daily_bars = two_series
    events = list(AlignedSeriesReplay(series).iter_market_events())

    # Event 0 is 4-hour bar 5, the close of day 0. Events 1..5 are day 1's
    # first five 4-hour bars, and must all still show day 0's daily bar.
    for i in range(1, BARS_PER_DAY):
        assert events[i].latest["1d"].close == daily_bars[0]["close"], (
            f"event {i} sees a daily bar it should not")
        assert "1d" not in events[i].advanced

    # Event 6 is day 1's sixth 4-hour bar: day 1's daily bar closes exactly
    # there and becomes visible in the same moment.
    assert events[BARS_PER_DAY].latest["1d"].close == daily_bars[1]["close"]
    assert "1d" in events[BARS_PER_DAY].advanced


def test_stamp_to_close_conversion_is_the_open_convention(two_series):
    """The addition that decides everything, asserted directly.

    Decision moment for 4-hour bar k is its CLOSE, `T0 + 14400·(k+1)` — not
    its stamp `T0 + 14400·k`. If this were read as the stamp, every event
    would carry a bar that had not finished forming.
    """
    series, h4_bars, _ = two_series
    events = list(AlignedSeriesReplay(series).iter_market_events())

    for i, event in enumerate(events):
        k = i + (BARS_PER_DAY - 1)
        assert event.ts == T0 + H4_SECONDS * (k + 1)
        assert event.latest["4h"].ts == h4_bars[k]["ts"] == T0 + H4_SECONDS * k
        # The visible daily index is exactly floor((k-5)/6).
        expected_daily = (k - (BARS_PER_DAY - 1)) // BARS_PER_DAY
        assert event.latest["1d"].ts == T0 + DAY_SECONDS * expected_daily


def test_no_bar_visible_at_a_moment_closes_after_it(two_series):
    """The rule stated negatively, over the whole replay — the property a
    single worked example could not establish."""
    series, _, _ = two_series
    replay = AlignedSeriesReplay(series)

    for event in replay.iter_market_events():
        for resolution in replay.resolutions:
            registered = series[resolution]
            close = (event.latest[resolution].ts
                     + registered.provenance.bar_interval_seconds)
            assert close <= event.ts, (
                f"{resolution} bar closing {close} is visible at {event.ts}")


def test_staleness_is_reported_rather_than_carried_forward(two_series):
    """R-TB-3's rider. Four hours into a day, yesterday's daily bar is four
    hours old and the event says so — it is not advanced toward the moment."""
    series, _, _ = two_series
    events = list(AlignedSeriesReplay(series).iter_market_events())

    assert [events[i].staleness["1d"] for i in range(BARS_PER_DAY + 1)] == [
        0.0, 14400.0, 28800.0, 43200.0, 57600.0, 72000.0, 0.0]
    # The 4-hour series is never stale: every decision moment is one of its
    # own closes.
    assert all(e.staleness["4h"] == 0.0 for e in events)


def test_the_finest_resolution_drives(two_series):
    series, _, _ = two_series
    assert AlignedSeriesReplay(series).driving_resolution == "4h"


def test_an_empty_series_set_has_no_decision_moments():
    with pytest.raises(ValueError, match="at least one registered series"):
        AlignedSeriesReplay(SeriesSet())


# ═══════════════════════════════════ what reaches the pipeline


def test_the_two_families_are_computed_from_different_series(two_series):
    """The fabrication's negation, at the feature layer.

    `atr_20_d` and `atr_20_4h` were EQUAL BY CONSTRUCTION when one series fed
    both. They cannot be now: one is computed over daily bars and the other
    over 4-hour bars, and the events carry both.
    """
    series, _, _ = two_series
    replay = AlignedSeriesReplay(series)
    runner = ReplayRunner(replay_adapter=replay, pipeline=RuntimePipeline())

    seen = []

    class Capture:
        def process_market_event(self, instrument, market_event):
            seen.append(dict(market_event))
            if len(seen) == 3:
                raise SystemExit
            return SimpleNamespace(symbol="BTC-USD", venue="kraken",
                                   status="PASS", stage="capture",
                                   decision=None, intent=None, economics=None)

    runner.pipeline = Capture()
    with pytest.raises(SystemExit):
        runner.run()

    # Event 0 is a DAY BOUNDARY, where `close_d == close_4h` is CORRECT and not
    # duplication: a day's close IS its last 4-hour bar's close, which is what
    # aggregation means. Asserting inequality there would have been asserting
    # that a true aggregate is wrong. Event 1 is four hours into the next day,
    # where the daily close is yesterday's and the two genuinely differ.
    boundary, mid_day = seen[0], seen[1]
    assert boundary["close_d"] == boundary["close_4h"]

    assert mid_day["resolutions"] == ("1d", "4h")
    assert mid_day["close_d"] != mid_day["close_4h"]
    assert mid_day["resolution_staleness_seconds"] == {"1d": 14400.0, "4h": 0.0}

    # The families are computed over different windows on EVERY event, day
    # boundary included — this is the pair that was equal by construction.
    for event in seen:
        assert event["atr_20_d"] != event["atr_20_4h"]
        assert event["high_d"] != event["high_4h"]


def test_the_daily_family_does_not_change_between_daily_closes(two_series):
    """A resolution's rolling state advances only when one of ITS bars closes.

    Reusing the previous family is not carrying a bar forward — it asserts
    that the last closed bar's features still stand, which is true, and the
    staleness travels alongside so the age is visible.
    """
    series, _, _ = two_series
    replay = AlignedSeriesReplay(series)
    runner = ReplayRunner(replay_adapter=replay, pipeline=RuntimePipeline())

    captured = []

    class Capture:
        def process_market_event(self, instrument, market_event):
            captured.append(dict(market_event))
            if len(captured) == BARS_PER_DAY:
                raise SystemExit
            return SimpleNamespace(symbol="BTC-USD", venue="kraken",
                                   status="PASS", stage="capture",
                                   decision=None, intent=None, economics=None)

    runner.pipeline = Capture()
    with pytest.raises(SystemExit):
        runner.run()

    daily_keys = [k for k in captured[0] if k.endswith("_d")]
    assert daily_keys
    for later in captured[1:]:
        assert all(later[k] == captured[0][k] for k in daily_keys)

    # While the 4-hour family DOES move, every event.
    assert len({e["ema_20_4h"] for e in captured}) == len(captured)
