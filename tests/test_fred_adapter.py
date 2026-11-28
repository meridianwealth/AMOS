"""FRED macro series — the refusals, exercised without a network.

**THE ONE THAT MATTERS IS TRUNCATION.** On 2026-08-22, fetching seven series
returned deep history for six and 785 observations from 2023-08-25 for
BAMLH0A0HYM2 — a series whose history begins in 1996. Nothing about that
response looks wrong: it is well-formed CSV with real numbers. A backtest run
on it would have answered a different question from the one asked, silently.
Every check below exists because that failure mode is invisible.

The opener is injected, so the parsing and refusal logic run against
constructed responses. A test that needed FRED to be up would be skipped in CI
and would never catch the thing it was written for.
"""
import pytest

from adaptive_apex.data_vendors.fred_adapter import (
    KNOWN_SERIES, FredError, FredSeriesAbsent, FredSeriesTruncated,
    fetch_many, fetch_series,
)

HEADER = ["observation_date", "VIXCLS"]


def opener_for(rows):
    """Return an opener yielding a header plus `rows` of [date, value]."""
    def _open(url, timeout):
        return [HEADER] + [list(map(str, r)) for r in rows]
    return _open


def daily(start_day, n, value=15.0):
    return [(f"2020-01-{start_day + i:02d}", value) for i in range(n)]


# ─────────────────────────────────────────────────────── the truncation guard

def test_a_short_window_is_refused():
    """**THE CONTROL THIS MODULE EXISTS FOR.** Asked from 1996, given 2023."""
    op = opener_for([("2023-08-25", 3.9), ("2023-08-28", 3.85)])
    with pytest.raises(FredSeriesTruncated, match="earliest returned"):
        fetch_series("BAMLH0A0HYM2", observation_start="1996-12-31",
                     opener=op)


def test_the_refusal_names_both_dates_and_says_not_to_proceed():
    """A truncation the caller cannot see is the defect; the message has to
    carry enough to act on."""
    op = opener_for([("2023-08-25", 3.9)])
    try:
        fetch_series("BAMLH0A0HYM2", observation_start="1996-12-31", opener=op)
    except FredSeriesTruncated as exc:
        text = str(exc)
    assert "1996-12-31" in text and "2023-08-25" in text
    assert "Do not proceed" in text


def test_a_window_that_is_honoured_passes():
    """The firing control: without it, a guard that raised on everything
    would pass the check above and be useless."""
    op = opener_for(daily(2, 5))
    s = fetch_series("VIXCLS", observation_start="2020-01-02", opener=op)
    assert len(s.observations) == 5
    assert s.first == "2020-01-02"


def test_a_start_is_required():
    """The endpoint's default window is what truncated BAMLH0A0HYM2. A
    caller who named no start cannot be told their history is short."""
    with pytest.raises(FredError, match="observation_start is required"):
        fetch_series("VIXCLS", observation_start="", opener=opener_for([]))


# ───────────────────────────────────────────────── missing values are not zero

def test_a_missing_observation_is_absent_not_zero():
    """**FRED writes `.` for a gap.** A credit spread of 0.0 is a market with
    no risk premium; a missing one is a day nobody measured. Coercing the
    first into the second flatters every risk-off signal in the library."""
    op = opener_for([("2020-01-02", 15.0), ("2020-01-03", "."),
                     ("2020-01-06", 16.0)])
    s = fetch_series("VIXCLS", observation_start="2020-01-02", opener=op)

    assert len(s.observations) == 2
    assert 0.0 not in s.observations.values()
    assert "2020-01-03" not in s.observations
    assert s.missing == ("2020-01-03",)


def test_reported_gaps_are_kept_rather_than_dropped():
    """"The publisher reported a gap" is evidence. Losing it makes the gap
    look like something nobody asked about."""
    op = opener_for([("2020-01-02", 15.0), ("2020-01-03", "."),
                     ("2020-01-06", ".")])
    s = fetch_series("VIXCLS", observation_start="2020-01-02", opener=op)
    assert len(s.missing) == 2


def test_an_all_gap_window_is_refused():
    """Zero real observations is not a series; returning an empty mapping
    would read downstream as a quiet market."""
    op = opener_for([("2020-01-02", "."), ("2020-01-03", ".")])
    with pytest.raises(FredSeriesAbsent, match="every returned row was a gap"):
        fetch_series("VIXCLS", observation_start="2020-01-02", opener=op)


# ────────────────────────────────────────────────── the series must be declared

def test_an_undeclared_series_is_refused():
    """A mistyped id returns valid CSV for a DIFFERENT quantity — a silent
    substitution no downstream test can catch."""
    with pytest.raises(FredError, match="not in KNOWN_SERIES"):
        fetch_series("VIXCLZ", observation_start="2020-01-02",
                     opener=opener_for(daily(2, 3)))


def test_every_declared_series_states_a_frequency_and_a_purpose():
    """A series with no stated frequency gets joined to daily bars by
    whoever needs it, and the forward-fill becomes invisible."""
    for sid, (freq, why) in KNOWN_SERIES.items():
        assert freq in ("daily", "monthly"), sid
        assert why and len(why) > 15, f"{sid} does not say what it is for"


def test_frequency_travels_with_the_series():
    """CPIAUCSL is monthly and VIXCLS is daily. Joining them means
    forward-filling one, which is a modelling decision the caller must make
    rather than one a join makes for them."""
    op = opener_for([("2020-01-01", 257.9), ("2020-02-01", 258.7)])
    s = fetch_series("CPIAUCSL", observation_start="2020-01-01", opener=op)
    assert s.frequency == "monthly"


# ─────────────────────────────────────────────────────────── panels and shape

def test_a_partial_panel_raises_rather_than_returning():
    """A macro panel missing one series produces a strategy conditioned on a
    signal that was absent for the window — which reads as the signal never
    firing, not as an error."""
    def flaky(url, timeout):
        if "T10Y2Y" in url:
            return [HEADER]          # no observations
        return [HEADER] + [["2020-01-02", "15.0"]]
    with pytest.raises(FredSeriesAbsent):
        fetch_many(["VIXCLS", "T10Y2Y"], observation_start="2020-01-02",
                   opener=flaky)


def test_values_between_is_inclusive_and_ordered():
    op = opener_for(daily(2, 6))
    s = fetch_series("VIXCLS", observation_start="2020-01-02", opener=op)
    assert len(s.values_between("2020-01-03", "2020-01-05")) == 3


def test_no_credential_is_accepted_or_referenced():
    """The endpoint is public. A reader looking for where the key is handled
    should find that there is not one."""
    import inspect

    from adaptive_apex.data_vendors import fred_adapter
    src = inspect.getsource(fred_adapter).lower()
    for forbidden in ("api_key", "apikey", "api_token", "secret", "password"):
        assert forbidden not in src, f"{forbidden} in a keyless adapter"


def test_it_reads_no_clock():
    """Standing rule: the window is threaded, never read off the wall clock."""
    import inspect

    from adaptive_apex.data_vendors import fred_adapter
    src = inspect.getsource(fred_adapter)
    for forbidden in ("datetime.now", "date.today", "time.time", "utcnow"):
        assert forbidden not in src, f"{forbidden} reached the adapter"
