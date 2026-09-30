r"""`G17 CP-FX-CHFZAR`'s window and band arithmetic.

The module under test turns the quote sampler's rows into WINDOWS and windows
into a BAND. Three things are worth pinning and the rest is arithmetic:

  * a PROBE is not a window (the store legitimately holds 4-, 5- and 6-sample
    diagnostic runs taken on 2026-09-30 to check a market-data grade);
  * a SINGLE window cannot produce a band, enforced by a raise rather than by
    the caller remembering;
  * the band is BETWEEN-window, because measured, between-window variation is
    about 3.5x the largest within-window standard error.

MEASURED ON THE LIVE STORE, 2026-09-30
======================================
      2026-09-29 11:36-11:51 UTC   n=60   median 1.152   ESS 39.9   SE 0.031
      2026-09-30 13:16-13:31 UTC   n=59   median 1.453   ESS  9.1   SE 0.052
      2026-09-30 14:42-14:50 UTC   n=33   median 1.383   ESS 31.3   SE 0.020
      pooled 1.309 · between-window sd 0.181 · band 0.947 to 1.671
"""

from __future__ import annotations

import json
import math
import os
import random

import pytest

from adaptive_apex.execution import quote_windows as qw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(REPO, "data", "health", "ibkr_quote_spreads.jsonl")


def _sample(spread, *, bid=100.0, counted=True, stamp="2026-09-30 12:00:00"):
    ask = bid * (1.0 + spread / 1e4)
    return {"stamp": stamp, "bid": bid, "ask": ask, "spread_bps": spread,
            "counted": counted, "two_sided": True, "realtime": counted}


def _row(spreads, *, symbol="TEST.FOREX", run_on="2026-09-30",
         complete=True, stop_reason="", extra_uncounted=0, jitter=True):
    series = []
    for i, s in enumerate(spreads):
        # a moving bid so distinct_mids > 1 and the book reads live
        bid = 100.0 + (i * 1e-6 if jitter else 0.0)
        series.append(_sample(s, bid=bid,
                              stamp="2026-09-30 12:%02d:00" % (i % 60)))
    for i in range(extra_uncounted):
        series.append(_sample(99.0, counted=False))
    return {"symbol": symbol, "run_on": run_on, "series": series,
            "complete": complete, "stop_reason": stop_reason}


# ------------------------------------------------- the autocorrelation maths ----

def test_autocorrelation_of_an_alternating_series_is_minus_one_at_lag_one():
    x = [1.0, -1.0] * 20
    assert qw.autocorrelation(x, 1) == pytest.approx(-1.0, abs=0.06)


def test_autocorrelation_of_a_constant_series_is_zero_not_a_crash():
    assert qw.autocorrelation([5.0] * 20, 1) == 0.0


def test_autocorrelation_refuses_a_lag_it_cannot_compute():
    with pytest.raises(qw.QuoteWindowMisuse):
        qw.autocorrelation([1.0, 2.0, 3.0], 3)


def test_ESS_of_an_independent_series_is_close_to_its_own_length():
    rng = random.Random(20260930)
    x = [rng.gauss(0.0, 1.0) for _ in range(400)]
    ess = qw.effective_samples(x)
    assert ess > 0.6 * len(x), (
        "an IID series should lose little to autocorrelation; %r" % ess)


def test_ESS_of_a_strongly_autocorrelated_series_is_far_below_its_length():
    rng = random.Random(20260930)
    x, prev = [], 0.0
    for _ in range(400):
        prev = 0.9 * prev + rng.gauss(0.0, 1.0)
        x.append(prev)
    ess = qw.effective_samples(x)
    assert ess < 0.25 * len(x), (
        "an AR(1) with phi=0.9 inflates the variance of its mean sharply; "
        "%r" % ess)


def test_ESS_is_clamped_into_one_to_n_because_outside_that_is_an_artefact():
    x = [1.0, -1.0] * 30
    ess = qw.effective_samples(x)
    assert 1.0 <= ess <= len(x)


def test_ESS_refuses_a_series_too_short_to_have_one():
    with pytest.raises(qw.QuoteWindowMisuse):
        qw.effective_samples([1.0])


def test_effective_samples_is_NOT_the_estates_effective_n():
    """Three ICC-based `effective_n`s already exist and two are a known
    duplicate of each other. This is a different quantity and must not become a
    fourth copy: it takes only a series, where every `effective_n` takes a
    cluster count and an ICC."""
    import inspect

    # BEHAVIOURAL, not textual. Two earlier drafts of this test grepped the
    # source for "icc" and both failed on the module's own explanation of why
    # it is not that quantity — a test of prose, which is worth recording as
    # the reason this one checks signatures instead.
    assert list(inspect.signature(qw.effective_samples).parameters) == ["x"]

    from adaptive_apex.scenarios.gate_scorer import effective_n
    # every existing effective_n needs a cluster count AND an ICC; this needs
    # neither, and could not be substituted for one in either direction
    assert len(inspect.signature(effective_n).parameters) >= 3

    # and it is not re-exported under the other name, which is how a fourth
    # copy would actually arrive
    assert not hasattr(qw, "effective_n")


# --------------------------------------------------------- a probe vs a window ----

def test_a_run_below_MIN_SAMPLES_is_a_PROBE_and_yields_no_window():
    assert qw.window_of(_row([1.2] * (qw.MIN_SAMPLES - 1))) is None


def test_a_run_at_MIN_SAMPLES_is_a_window():
    w = qw.window_of(_row([1.2 + i * 0.01 for i in range(qw.MIN_SAMPLES)]))
    assert w is not None and w.n == qw.MIN_SAMPLES


def test_uncounted_samples_are_EXCLUDED_and_counted_separately():
    w = qw.window_of(_row([1.2 + i * 0.01 for i in range(40)],
                          extra_uncounted=3))
    assert w.n == 40
    assert w.excluded == 3, "recorded, because a refused read is evidence"


def test_a_truncated_run_is_a_window_and_says_so():
    w = qw.window_of(_row([1.2 + i * 0.01 for i in range(33)],
                          complete=False, stop_reason="401 Unauthorized"))
    assert w.truncated is True
    assert w.stop_reason == "401 Unauthorized"


def test_a_frozen_book_is_detected_behaviourally():
    """Field 6509 is the primary defence; this is the backstop that caught the
    2026-09-27 read before the field was being requested."""
    w = qw.window_of(_row([1.2] * 40, jitter=False))
    assert w.distinct_mids == 1
    assert w.book_moved is False


# ------------------------------------------------------------------- the band ----

def test_a_single_window_CANNOT_produce_a_band():
    w = qw.window_of(_row([1.2 + i * 0.01 for i in range(40)]))
    with pytest.raises(qw.QuoteWindowMisuse) as exc:
        qw.band_for([w])
    assert "one liquid-hours window on one day" in str(exc.value)


def test_no_windows_at_all_also_refuses():
    with pytest.raises(qw.QuoteWindowMisuse):
        qw.band_for([])


def test_a_frozen_window_may_not_enter_a_band():
    live = qw.window_of(_row([1.2 + i * 0.01 for i in range(40)]))
    frozen = qw.window_of(_row([1.2] * 40, jitter=False))
    with pytest.raises(qw.QuoteWindowMisuse) as exc:
        qw.band_for([live, frozen])
    assert "never moved" in str(exc.value)


def test_the_band_is_BETWEEN_window_and_not_within_window():
    """Two tight windows with very different means: the band must reflect the
    gap between them, not how precise each one was."""
    a = qw.window_of(_row([1.00 + i * 1e-4 for i in range(40)]))
    b = qw.window_of(_row([2.00 + i * 1e-4 for i in range(40)]))
    band = qw.band_for([a, b], sigmas=2.0)
    assert band.pooled_mean_bps == pytest.approx(1.5, abs=0.01)
    assert band.between_window_sd_bps > 0.5, "the half-bps gap dominates"
    assert band.largest_within_window_se_bps < 0.01
    assert band.between_dominates is True
    assert band.high_bps > 2.0 and band.low_bps < 1.0


def test_the_band_never_goes_negative():
    a = qw.window_of(_row([0.10 + i * 1e-4 for i in range(40)]))
    b = qw.window_of(_row([5.00 + i * 1e-4 for i in range(40)]))
    assert qw.band_for([a, b]).low_bps == 0.0, "a negative spread is not a band"


def test_windows_are_returned_oldest_first_and_filtered_by_symbol():
    rows = [_row([1.4 + i * 0.01 for i in range(40)], run_on="2026-09-30"),
            _row([1.1 + i * 0.01 for i in range(40)], run_on="2026-09-29"),
            _row([9.9 + i * 0.01 for i in range(40)], symbol="OTHER.FOREX")]
    got = qw.windows_for(rows, "TEST.FOREX")
    assert [w.run_on for w in got] == ["2026-09-29", "2026-09-30"]


def test_the_line_names_which_variation_dominates():
    a = qw.window_of(_row([1.00 + i * 1e-4 for i in range(40)]))
    b = qw.window_of(_row([2.00 + i * 1e-4 for i in range(40)]))
    line = qw.band_line(qw.band_for([a, b]))
    assert "QUOTE BAND" in line
    assert "between-window variation DOMINATES" in line
    assert "Sessions:" in line


# ------------------------------------------------------------- the live estate ----

def test_the_live_store_yields_exactly_the_registered_chfzar_windows():
    """The measurement the registration rests on, asserted against the store.

    Deliberately `>=` on the window count and `approx` on the figures: the
    store is append-only and a later session may add windows, which must not
    fail this. What is pinned is that the registered constants are reproducible
    from the store as it stands.
    """
    if not os.path.exists(STORE):
        pytest.skip("no quote-spread store in this environment")
    rows = [json.loads(l) for l in open(STORE, encoding="utf-8") if l.strip()]
    windows = qw.windows_for(rows, "CHFZAR.FOREX")
    assert len(windows) >= 3, "three windows were taken 2026-09-29/30"

    probes = [r for r in rows if str(r.get("symbol")) == "CHFZAR.FOREX"
              and qw.window_of(r) is None]
    assert probes, (
        "the store held at least one short diagnostic run, and the point of "
        "MIN_SAMPLES is that it is not mistaken for a window")

    for w in windows[:3]:
        assert w.book_moved, "every registered window had a live book"
        assert w.excluded <= 1

    band = qw.band_for(windows[:3])
    assert band.pooled_mean_bps == pytest.approx(1.309, abs=5e-4)
    assert band.between_window_sd_bps == pytest.approx(0.181, abs=5e-4)
    assert band.between_dominates, (
        "the finding that decides the band's construction")
    assert band.between_window_sd_bps / band.largest_within_window_se_bps > 2.5


def test_the_measurement_refutes_the_registered_v1_figure():
    """The number that justifies a cost act at all."""
    if not os.path.exists(STORE):
        pytest.skip("no quote-spread store in this environment")
    rows = [json.loads(l) for l in open(STORE, encoding="utf-8") if l.strip()]
    windows = qw.windows_for(rows, "CHFZAR.FOREX")
    if len(windows) < 3:
        pytest.skip("the store no longer holds the registered windows")
    band = qw.band_for(windows[:3])
    assert 20.37 / band.pooled_mean_bps > 10.0, (
        "v1 sat inside the Corwin-Schultz noise floor; if this ratio ever "
        "drops below 10 the premise of the re-registration has changed")
    assert band.high_bps < 20.37, (
        "even the top of the measured band is far below the old figure, which "
        "is what makes this a refutation rather than a refinement")
