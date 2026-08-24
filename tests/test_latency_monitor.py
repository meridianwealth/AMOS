"""Latency judgement, and the effective age it exists to compute.

**THE FAILURE MODE THIS FILE IS WRITTEN AGAINST.** A monitor is almost all
threshold comparison, and a threshold assertion that never meets a violating
value has not been exercised. Every claim below is checked in BOTH directions.

**The determinism claim gets its own test rather than a comment.** Latency is
a time measurement and the standing rule forbids reading a clock in a decision
path, so "this module does not time anything" is the load-bearing property and
is asserted against the source.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime.latency_monitor import (
    ABNORMAL_BASELINE_MULTIPLE,
    EFFECTIVE_AGE_EXCEEDED,
    LATENCY_DEGRADING,
    LATENCY_SPIKE,
    MIN_BASELINE_SAMPLES,
    SPIKE_ALARM_MS,
    TREND_RATIO,
    TREND_WINDOW,
    LatencyMisuse,
    LatencyMonitor,
    LatencyPath,
    effective_age_ticks,
)


# ------------------------------------------------- effective age at arrival

def test_effective_age_is_the_age_on_arrival_not_at_the_decision():
    """**THE HALF NO ORACLE ASKS FOR.** A bar five ticks old, with a latency
    of two ticks' worth, is SEVEN ticks old when the order lands — and Apex
    would have called it five."""
    assert effective_age_ticks(5.0, latency_ms=2000.0, tick_ms=1000.0) == 7.0
    # Zero latency is the degenerate case where the old answer was right.
    assert effective_age_ticks(5.0, latency_ms=0.0, tick_ms=1000.0) == 5.0


def test_tick_duration_is_threaded_not_assumed():
    """The same latency is a different number of ticks on a daily bar and a
    4-hour one. A module that guessed would silently be wrong on one."""
    slow = effective_age_ticks(0.0, latency_ms=3600_000.0, tick_ms=86_400_000.0)
    fast = effective_age_ticks(0.0, latency_ms=3600_000.0, tick_ms=3_600_000.0)
    assert slow < fast and fast == 1.0
    with pytest.raises(LatencyMisuse, match="tick_ms"):
        effective_age_ticks(1.0, latency_ms=10.0, tick_ms=0.0)


def test_negative_inputs_surface_rather_than_flatter_the_age():
    with pytest.raises(LatencyMisuse):
        effective_age_ticks(-1.0, latency_ms=10.0, tick_ms=100.0)
    with pytest.raises(LatencyMisuse):
        effective_age_ticks(1.0, latency_ms=-10.0, tick_ms=100.0)


def test_staleness_is_judged_on_arrival_age_and_fires_only_when_it_should():
    mon = LatencyMonitor()
    mon.observe(2000.0)
    age, events = mon.assess_staleness(
        data_age_ticks=5.0, tick_ms=1000.0, staleness_bound_ticks=6.0)
    assert age == 7.0 and EFFECTIVE_AGE_EXCEEDED in events
    # Same data age, same bound, faster venue -> within bound.
    quick = LatencyMonitor()
    quick.observe(100.0)
    age2, events2 = quick.assess_staleness(
        data_age_ticks=5.0, tick_ms=1000.0, staleness_bound_ticks=6.0)
    assert age2 < 6.0 and events2 == ()


def test_staleness_uses_the_latest_trip_not_the_mean():
    """An average would let a fast history excuse a slow present."""
    mon = LatencyMonitor(alarm_ms=100_000.0)
    for fast in (10.0, 10.0, 10.0):
        mon.observe(fast)
    mon.observe(5000.0)
    age, events = mon.assess_staleness(
        data_age_ticks=0.0, tick_ms=1000.0, staleness_bound_ticks=1.0)
    assert age == 5.0 and EFFECTIVE_AGE_EXCEEDED in events


def test_unobserved_latency_refuses_rather_than_assuming_zero():
    """Assuming zero reports the DECISION age as the ARRIVAL age — the exact
    error this module was built to remove."""
    with pytest.raises(LatencyMisuse, match="no ENTRY latency"):
        LatencyMonitor().assess_staleness(
            data_age_ticks=1.0, tick_ms=1000.0, staleness_bound_ticks=2.0)


# ------------------------------------------------------------ spike vs trend

def test_a_spike_fires_and_withholds_sending():
    mon = LatencyMonitor(alarm_ms=1000.0)
    ok = mon.observe(999.0)
    assert LATENCY_SPIKE not in ok.events and ok.may_send is True
    bad = mon.observe(1001.0)
    assert LATENCY_SPIKE in bad.events and bad.may_send is False


def test_degradation_fires_before_any_single_sample_is_alarming():
    """**A TREND IS NOT A THRESHOLD**, and this is the property that
    distinguishes them: every observation below is well under the alarm, and
    the session is still degrading."""
    mon = LatencyMonitor(alarm_ms=10_000.0, trend_window=3, trend_ratio=1.5)
    for v in (100.0, 100.0, 100.0):
        assert mon.observe(v).events == ()
    for v in (150.0, 200.0, 300.0):
        last = mon.observe(v)
    assert LATENCY_DEGRADING in last.events
    assert LATENCY_SPIKE not in last.events, "no single sample was alarming"
    assert last.may_send is True, "a trend warns; it does not withhold"


def test_a_steady_session_never_degrades():
    mon = LatencyMonitor(alarm_ms=10_000.0, trend_window=3)
    last = None
    for _ in range(12):
        last = mon.observe(200.0)
    assert LATENCY_DEGRADING not in last.events


def test_an_improving_session_never_degrades():
    """At or below a ratio of 1.0 every session degrades, including one
    getting faster — which is why the ratio is validated at construction."""
    mon = LatencyMonitor(alarm_ms=10_000.0, trend_window=3)
    last = None
    for v in (500.0, 480.0, 460.0, 200.0, 150.0, 100.0):
        last = mon.observe(v)
    assert LATENCY_DEGRADING not in last.events
    with pytest.raises(LatencyMisuse, match="not an increase"):
        LatencyMonitor(trend_ratio=1.0)


def test_a_trend_needs_two_non_overlapping_windows():
    """With fewer samples the same observations sit at both ends of the
    comparison and every session looks flat."""
    mon = LatencyMonitor(alarm_ms=10_000.0, trend_window=3)
    last = None
    for v in (100.0, 100.0, 100.0, 900.0, 900.0):
        last = mon.observe(v)
    assert LATENCY_DEGRADING not in last.events, "fired on 5 samples"
    last = mon.observe(900.0)
    assert LATENCY_DEGRADING in last.events, "did not fire on the 6th"


# ------------------------------------------------------- entry versus exit

def test_entry_and_exit_are_never_pooled():
    """A venue fast to accept and slow to cancel is the dangerous shape.
    Sizing against entry latency assumes an exit that is not there."""
    mon = LatencyMonitor(alarm_ms=10_000.0)
    mon.observe(100.0, LatencyPath.ENTRY)
    mon.observe(5000.0, LatencyPath.EXIT)
    assert mon.samples(LatencyPath.ENTRY) == (100.0,)
    assert mon.samples(LatencyPath.EXIT) == (5000.0,)
    assert mon.paths_differ() is True


def test_paths_that_match_report_a_measured_negative():
    """"They do not differ" must be a MEASURED statement, not an assumption
    nobody tested."""
    mon = LatencyMonitor(alarm_ms=10_000.0)
    mon.observe(100.0, LatencyPath.ENTRY)
    mon.observe(105.0, LatencyPath.EXIT)
    assert mon.paths_differ() is False


def test_one_observed_path_is_not_a_claim_the_two_match():
    mon = LatencyMonitor()
    mon.observe(100.0, LatencyPath.ENTRY)
    assert mon.paths_differ() is False, "no exit observed — no claim either way"
    assert mon.samples(LatencyPath.EXIT) == ()


def test_a_free_string_path_is_refused():
    with pytest.raises(LatencyMisuse, match="LatencyPath"):
        LatencyMonitor().observe(10.0, "ENTRY")


# ------------------------------------------------------------- the guards

def test_a_negative_round_trip_surfaces_as_a_clock_fault():
    with pytest.raises(LatencyMisuse, match="negative"):
        LatencyMonitor().observe(-1.0)


def test_a_nonpositive_alarm_is_refused():
    with pytest.raises(LatencyMisuse, match="not positive"):
        LatencyMonitor(alarm_ms=0.0)


def test_a_window_too_short_to_be_a_trend_is_refused():
    with pytest.raises(LatencyMisuse, match="cannot describe a trend"):
        LatencyMonitor(trend_window=1)


def test_this_module_judges_time_and_never_reads_it():
    """**THE LOAD-BEARING PROPERTY.** Latency is a time measurement and the
    standing rule forbids reading a clock in a decision path, so the naive
    build is forbidden outright. The adapter times; this judges."""
    import inspect

    from adaptive_apex.runtime import latency_monitor

    src = inspect.getsource(latency_monitor)
    for forbidden in ("time.time", "time.perf_counter", "datetime.now",
                      "utcnow", "monotonic", "random."):
        assert forbidden not in src, f"{forbidden} in a decision path"
    # Same observations, same verdicts, from independent monitors.
    a, b = LatencyMonitor(), LatencyMonitor()
    for v in (10.0, 20.0, 4000.0):
        assert a.observe(v) == b.observe(v)


def test_the_thresholds_are_the_stated_ones():
    """~~`SPIKE_ALARM_MS == 1000.0`~~ **REVISED to 250.0 on 2026-08-21**, from
    a-priori guess to venue data: Kraken publishes ~2.5ms baseline and jitter
    under 30ms through load, so 250ms is ~100x baseline and ~8x the worst
    published jitter."""
    assert SPIKE_ALARM_MS == 250.0
    assert ABNORMAL_BASELINE_MULTIPLE == 10.0
    assert MIN_BASELINE_SAMPLES == 5
    assert TREND_WINDOW == 3
    assert TREND_RATIO == 1.5


def test_the_alarm_is_about_venue_health_not_market_movement():
    """**THE REFRAMING, PINNED AS A PROPERTY.** Apex decides on daily and
    4-hour bars, where a second of latency costs approximately nothing in
    price — the practitioner consensus is that a swing strategy tolerates
    50-150ms with no measurable effect. What a slow round trip costs is
    CERTAINTY about whether the order landed.

    So the alarm must sit where "something is wrong with the venue" begins,
    not where "the price moved" begins — which means it must be far below any
    fraction of a bar. Asserted against the shortest bar Apex uses.
    """
    four_hour_ms = 4 * 60 * 60 * 1000
    assert SPIKE_ALARM_MS / four_hour_ms < 0.0001, (
        "the alarm is a material fraction of a bar, which means it was set "
        "against market movement rather than venue health")


def test_an_abnormal_sample_alarms_even_below_the_absolute_floor():
    """**THE ADAPTIVE HALF.** Kraken at 2.5ms and a retail broker link are
    different distributions and Apex trades both, so an absolute figure alone
    encodes an assumption about which venue is on the other end."""
    mon = LatencyMonitor(alarm_ms=250.0, abnormal_multiple=10.0,
                         min_baseline=5)
    for _ in range(5):
        assert mon.observe(2.5).events == ()
    # 40ms is nowhere near 250ms, and is 16x this venue's own baseline.
    spike = mon.observe(40.0)
    assert LATENCY_SPIKE in spike.events and spike.may_send is False


def test_a_venue_that_is_merely_slow_does_not_alarm_forever():
    """The negative control on the adaptive limb: a uniformly slow venue has
    a high baseline, so its ordinary samples are NOT abnormal against it."""
    mon = LatencyMonitor(alarm_ms=250.0, min_baseline=5)
    for _ in range(5):
        mon.observe(120.0)
    assert mon.observe(130.0).events == ()


def test_a_spike_does_not_raise_the_baseline_that_judges_it():
    """A spike allowed into its own baseline would partly excuse itself, and
    a run of them would normalise the venue's bad behaviour one observation
    at a time."""
    mon = LatencyMonitor(alarm_ms=10_000.0, abnormal_multiple=10.0,
                         min_baseline=5)
    for _ in range(5):
        mon.observe(1.0)
    first = mon.observe(50.0)
    assert LATENCY_SPIKE in first.events
    second = mon.observe(50.0)
    assert LATENCY_SPIKE in second.events, (
        "the second identical spike was excused — the first one raised the "
        "baseline that judges it")


def test_the_adaptive_limb_is_refused_when_it_cannot_be_meaningful():
    with pytest.raises(LatencyMisuse, match="not a multiple"):
        LatencyMonitor(abnormal_multiple=1.0)
    with pytest.raises(LatencyMisuse, match="too few"):
        LatencyMonitor(min_baseline=2)
