"""Intraday spread profile — E2-3, open item #57.

The module exists to answer "what did the spread do at this time of day", and
these tests exist to pin the three things it must refuse to do: speak for a
venue it did not observe, price when it is not eligible to, and invent a
session for a venue that has none.
"""
import datetime as _dt

import pytest

from adaptive_apex.execution.intraday_spread_profile import (
    AUCTION_WINDOW_MINUTES, CONTINUOUS_VENUES, IntradayProfileMisuse,
    IntradaySpreadProfile, IntradaySpreadProfileRegistry, PhaseBasis,
    PhaseSpread, SessionPhase, bucket_of, build_default_profile_registry,
    phase_of, summarise)
from adaptive_apex.runtime.session_calendar import (
    build_default_session_calendar)
from adaptive_apex.runtime.spread_monitor import SpreadMonitor

UTC = _dt.timezone.utc


def _profile(**kw):
    defaults = dict(
        instrument_id="BTC-USD", source_venue="kraken",
        basis=PhaseBasis.UTC_HOUR,
        observed_from=_dt.date(2026, 4, 12), observed_to=_dt.date(2026, 4, 18),
        buckets={"09": summarise("09", [1.0, 2.0, 3.0]),
                 "22": summarise("22", [5.0, 6.0, 7.0])},
    )
    defaults.update(kw)
    return IntradaySpreadProfile(**defaults)


# ------------------------------------------------------------- the venue guard

def test_a_profile_will_not_speak_for_a_venue_it_did_not_observe():
    """The core refusal. Apex's only intraday data was observed somewhere it
    does not execute, and substituting it silently is R-002 in the time
    dimension: one figure, two unreconciled sources."""
    p = _profile(source_venue="kraken")
    with pytest.raises(IntradayProfileMisuse) as e:
        p.spread_for("09", execution_venue="ibkr")
    assert "kraken" in str(e.value) and "ibkr" in str(e.value)
    assert "no nearest match is substituted" in str(e.value)


def test_a_matching_venue_resolves():
    p = _profile(source_venue="kraken")
    assert p.spread_for("09", execution_venue="kraken").n == 3


def test_a_non_pricing_profile_refuses_even_at_its_own_venue():
    """Ineligibility is about provenance, not about which venue asked."""
    p = _profile(non_pricing_reasons=("observed at a de-registered venue",))
    assert p.pricing_eligible is False
    with pytest.raises(IntradayProfileMisuse) as e:
        p.spread_for("09", execution_venue="kraken")
    assert "not\neligible" in str(e.value).replace(" ", "\n") or \
           "not eligible" in str(e.value)


def test_an_absent_bucket_is_absent_and_not_zero():
    p = _profile()
    with pytest.raises(IntradayProfileMisuse) as e:
        p.spread_for("03", execution_venue="kraken")
    assert "Absent, not zero" in str(e.value)


# ------------------------------------------------------------------ statistics

def test_summarise_reports_median_mean_p99_and_max():
    s = summarise("09", [1.0, 2.0, 3.0, 4.0, 100.0])
    assert s.n == 5
    assert s.median_bps == 3.0
    assert s.mean_bps == 22.0
    assert s.max_bps == 100.0


def test_p99_is_nearest_rank_and_never_interpolated():
    """With most mass on one tick value a fitted quantile reports the fit, not
    the book — so p99 must be an observation that actually occurred."""
    values = [0.001] * 99 + [5.0]
    s = summarise("09", values)
    assert s.p99_bps in values
    assert s.max_bps == 5.0


def test_a_bucket_with_no_observations_is_refused():
    with pytest.raises(IntradayProfileMisuse):
        PhaseSpread(bucket="09", n=0, median_bps=0.0, mean_bps=0.0,
                    p99_bps=0.0, max_bps=0.0)
    with pytest.raises(IntradayProfileMisuse):
        summarise("09", [])


def test_varies_needs_two_buckets_to_mean_anything():
    """E2-3 turns on this: one bucket cannot demonstrate variation."""
    one = _profile(buckets={"09": summarise("09", [1.0, 2.0])})
    assert one.varies(statistic="p99_bps") is False
    assert _profile().varies(statistic="p99_bps") is True


def test_varies_can_be_true_on_the_tail_and_false_on_the_median():
    """The finding from the real data, as a property: a tick-pinned book has a
    flat median and a varying tail, so the statistic chosen decides the
    answer."""
    # 100 observations per bucket so nearest-rank p99 lands on index 98 and can
    # actually see the tail. With ten it lands on index 8 and cannot, which is
    # the same sample-size trap the real data has at 1,500+ per hour.
    flat_median = {
        "09": summarise("09", [1.0] * 100),
        "22": summarise("22", [1.0] * 98 + [90.0, 91.0]),
    }
    p = _profile(buckets=flat_median)
    assert p.varies(statistic="median_bps") is False
    assert p.varies(statistic="p99_bps") is True


# ----------------------------------------------------------------- phase_of

def test_a_24_hour_venue_has_no_open_mid_or_close():
    """E2-3's stressor is defined against a session. Labelling a continuous
    book MID would let a crypto observation be read later as a mid-session
    measurement."""
    cal = build_default_session_calendar()
    when = _dt.datetime(2026, 8, 10, 3, 0, tzinfo=UTC)
    assert phase_of("kraken", when, session_calendar=cal) is SessionPhase.CONTINUOUS
    assert "kraken" in CONTINUOUS_VENUES


def test_a_session_venue_without_a_calendar_refuses_rather_than_guessing():
    when = _dt.datetime(2026, 8, 10, 14, 0, tzinfo=UTC)
    with pytest.raises(IntradayProfileMisuse) as e:
        phase_of("ibkr", when, session_calendar=None)
    assert "Defaulting to MID" in str(e.value)


@pytest.mark.parametrize("utc_hour,utc_minute,expected", [
    (13, 35, SessionPhase.OPEN),    # 09:35 ET, 5 min in
    (13, 59, SessionPhase.OPEN),    # 09:59 ET, 29 min in — still inside
    (14,  1, SessionPhase.MID),     # 10:01 ET, 31 min in — out
    (16,  0, SessionPhase.MID),     # 12:00 ET
    (19, 45, SessionPhase.CLOSE),   # 15:45 ET, 15 min left
    (19, 29, SessionPhase.MID),     # 15:29 ET, 31 min left — not yet
])
def test_ibkr_session_phases(utc_hour, utc_minute, expected):
    """2026-08-10 is a Monday and not a US market holiday."""
    cal = build_default_session_calendar()
    when = _dt.datetime(2026, 8, 10, utc_hour, utc_minute, tzinfo=UTC)
    assert phase_of("ibkr", when, session_calendar=cal) is expected


def test_the_close_bucket_moves_with_a_half_day():
    """Measuring the last 30 minutes against the regular close would put the
    half-day auction in MID and leave CLOSE permanently empty."""
    cal = build_default_session_calendar()
    # 2026-11-27, the Friday after Thanksgiving: a published US half day,
    # closing 13:00 ET.
    assert phase_of("ibkr", _dt.datetime(2026, 11, 27, 17, 45, tzinfo=UTC),
                    session_calendar=cal) is SessionPhase.CLOSE
    assert phase_of("ibkr", _dt.datetime(2026, 11, 27, 16, 0, tzinfo=UTC),
                    session_calendar=cal) is SessionPhase.MID


def test_an_observation_outside_the_session_has_no_phase_within_it():
    cal = build_default_session_calendar()
    saturday = _dt.datetime(2026, 8, 8, 14, 0, tzinfo=UTC)
    with pytest.raises(IntradayProfileMisuse) as e:
        phase_of("ibkr", saturday, session_calendar=cal)
    assert "CLOSED" in str(e.value)


def test_the_auction_window_is_declared_rather_than_implicit():
    assert AUCTION_WINDOW_MINUTES == 30


def test_bucket_of_switches_on_the_basis():
    cal = build_default_session_calendar()
    when = _dt.datetime(2026, 8, 10, 16, 0, tzinfo=UTC)
    assert bucket_of("ibkr", when, basis=PhaseBasis.UTC_HOUR,
                     session_calendar=cal) == "16"
    assert bucket_of("ibkr", when, basis=PhaseBasis.SESSION,
                     session_calendar=cal) == "MID"


# ------------------------------------------------------------------- registry

def test_the_registry_applies_no_default_and_no_nearest_match():
    reg = IntradaySpreadProfileRegistry()
    reg.register(_profile(source_venue="kraken"))
    with pytest.raises(IntradayProfileMisuse) as e:
        reg.get("BTC-USD", "ibkr")
    assert "No default is applied" in str(e.value)


def test_two_profiles_for_one_pair_are_a_defect_not_a_tie():
    reg = IntradaySpreadProfileRegistry()
    reg.register(_profile())
    with pytest.raises(IntradayProfileMisuse) as e:
        reg.register(_profile())
    assert "already registered" in str(e.value)


def test_pricing_eligible_for_never_raises_on_an_absent_pair():
    reg = IntradaySpreadProfileRegistry()
    assert reg.pricing_eligible_for("BTC-USD", "kraken") is False


def test_the_shipped_registry_is_empty():
    """The load-bearing fact behind E2-3's continued failure.

    Apex has 51,044 real intraday observations and **not one of them may price
    a decision**: they were taken at a venue de-registered on 2026-07-29, and
    `test_single_venue_discipline.test_no_module_hardcodes_coinbase` forbids
    naming that venue in package code. So this ships empty, exactly as
    `corporate_actions.build_default_registry()` does — an empty registry
    cannot be mistaken for evidence.

    **This test should start failing once Apex accumulates matched-venue
    observations, and should then be retired deliberately** rather than
    weakened.
    """
    reg = build_default_profile_registry()
    assert reg.profiles == ()
    assert reg.pricing_eligible_for("BTC-USD", "kraken") is False


# --------------------------------------------------- SpreadMonitor bucketing

def test_phase_is_optional_and_none_changes_nothing():
    """Every existing caller passes no phase. The alarm window must be
    byte-identical with and without it, or this wiring regressed E2-1."""
    without, with_phase = SpreadMonitor(window=5), SpreadMonitor(window=5)
    for v in (1.0, 2.0, 3.0):
        without.observe("ISUS", v)
        with_phase.observe("ISUS", v, phase="OPEN")
    assert without.observations("ISUS") == with_phase.observations("ISUS")
    assert without.check("ISUS", 1.0).mean_observed_bps == \
           with_phase.check("ISUS", 1.0).mean_observed_bps
    assert without.phases("ISUS") == ()


def test_observations_accumulate_per_phase():
    m = SpreadMonitor(window=5)
    for v in (1.0, 2.0):
        m.observe("ISUS", v, phase="OPEN")
    for v in (10.0, 20.0, 30.0):
        m.observe("ISUS", v, phase="MID")
    assert m.phases("ISUS") == ("MID", "OPEN")
    assert m.phase_observations("ISUS", "OPEN") == (1.0, 2.0)
    assert m.phase_observations("ISUS", "MID") == (10.0, 20.0, 30.0)
    assert set(m.phase_buckets("ISUS")) == {"OPEN", "MID"}


def test_phase_accumulation_outlives_the_alarm_window():
    """The distinction the capacity exists for: the alarm asks 'is it wide
    now', a profile asks 'what is this phase's distribution'."""
    m = SpreadMonitor(window=3, phase_capacity=100)
    for v in range(10):
        m.observe("ISUS", float(v), phase="MID")
    assert len(m.observations("ISUS")) == 3
    assert len(m.phase_observations("ISUS", "MID")) == 10


def test_phases_are_kept_apart_per_instrument():
    m = SpreadMonitor(window=5)
    m.observe("ISUS", 1.0, phase="OPEN")
    m.observe("BTC-USD", 2.0, phase="OPEN")
    assert m.phase_observations("ISUS", "OPEN") == (1.0,)
    assert m.phase_observations("BTC-USD", "OPEN") == (2.0,)


def test_a_rejected_reading_never_reaches_a_phase_bucket():
    """The NaN guard has to cover the new path too — a NaN in a phase bucket
    would poison a profile's mean exactly as it poisons the window's."""
    m = SpreadMonitor(window=5)
    for bad in (None, "x", float("nan"), float("inf"), -1.0):
        m.observe("ISUS", bad, phase="MID")
    assert m.phase_observations("ISUS", "MID") == ()
    assert m.phases("ISUS") == ()


def test_an_unobserved_phase_reports_empty_rather_than_raising():
    m = SpreadMonitor(window=5)
    m.observe("ISUS", 1.0, phase="OPEN")
    assert m.phase_observations("ISUS", "CLOSE") == ()


def test_the_monitor_and_the_profile_compose_over_a_session():
    """End to end, the way accumulation is meant to be driven: bucket with the
    real calendar, accumulate in the real monitor, reduce with the real
    summariser."""
    cal = build_default_session_calendar()
    m = SpreadMonitor(window=50)
    marks = [(13, 35, 4.0), (13, 40, 6.0), (16, 0, 1.0), (16, 5, 1.2),
             (19, 45, 8.0), (19, 50, 9.0)]
    for hour, minute, spread in marks:
        when = _dt.datetime(2026, 8, 10, hour, minute, tzinfo=UTC)
        m.observe("ISUS", spread,
                  phase=bucket_of("ibkr", when, basis=PhaseBasis.SESSION,
                                  session_calendar=cal))
    buckets = {p: summarise(p, v) for p, v in m.phase_buckets("ISUS").items()}
    assert set(buckets) == {"OPEN", "MID", "CLOSE"}
    profile = IntradaySpreadProfile(
        instrument_id="ISUS", source_venue="ibkr", basis=PhaseBasis.SESSION,
        observed_from=_dt.date(2026, 8, 10), observed_to=_dt.date(2026, 8, 10),
        buckets=buckets)
    assert profile.pricing_eligible is True
    assert profile.varies(statistic="median_bps") is True
    assert profile.spread_for("MID", execution_venue="ibkr").median_bps == 1.1
