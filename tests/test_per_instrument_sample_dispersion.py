"""G09's evidence: the per-instrument measurement must RETAIN the
dispersion R6's NOT SURE verdict needs, and must refuse to publish a width
it never observed.

Measured 2026-10-01 (ledger addendum 485) on the shipped store's own 105
rows: **the published point spread equals its own reported median on 105 of
105.** Three independent samples of a moving touch would coincide about a
third of the time, not always — so each instrument got ONE observation
three times. The samples are taken `--interval-s` apart, default **1.2 s**,
which is a rate-limit courtesy interval standing in for a sampling
interval.

Addendum 479 recorded that "the dispersion ACROSS samples was not
retained". It is sharper than that: there was none to retain, and nothing
in the row said so.

`execution/cost_surface.py` names the consumer in its own docstring — *"the
row that makes the band decide anything is G09 CP-FABRIC-COST, where R6's
NOT SURE verdict parks a cell inside its own cost band"* — and a median is
not a band.
"""

import json
import os

import pytest

from adaptive_apex.execution.per_instrument_cost import (
    PerInstrumentMisuse, fold_samples)

STORE = "data/health/per_instrument_cost.jsonl"
TIER = {"taker_bps": 80.0, "maker_bps": 40.0, "venue": "kraken"}


def _sample(spread, **extra):
    return dict({"quoted_spread_bps": float(spread),
                 "half_spread_bps": float(spread) / 2.0,
                 "instrument": "X-USD", "venue": "kraken",
                 "venue_pair": "XUSD", "run_on": "2026-10-01",
                 "fee_tier": dict(TIER), "profile": [],
                 "all_in_round_trip_bps": 2.0 * (80.0 + float(spread) / 2.0)},
                **extra)


# ---- PIN 1: an unobserved dispersion is an ABSENCE, never a zero --------

def test_identical_samples_give_no_width_and_say_why():
    r = fold_samples([_sample(10.0) for _ in range(3)], interval_s=1.2)
    assert r["quoted_spread_width_bps"] is None
    b = r["spread_dispersion_basis"]
    assert "UNRESOLVED" in b
    assert "NO DISPERSION WAS OBSERVED" in b
    assert "ABSENCE, not a measurement of zero" in b
    assert "1.2s apart" in b          # the spacing is named, not implied
    assert "would read as certainty" in b


def test_the_samples_and_their_spacing_are_retained():
    """A reader cannot tell a measured dispersion from an unmoved book
    unless both the samples and their spacing travel with the row."""
    r = fold_samples([_sample(9.0), _sample(10.0), _sample(13.0)],
                     interval_s=900)
    assert r["quoted_spread_bps_samples"] == [9.0, 10.0, 13.0]
    assert r["samples_taken"] == 3
    assert r["sample_interval_s"] == 900.0


# ---- PIN 2: a width that WAS observed is published, with its basis ------

def test_differing_samples_give_half_the_observed_range():
    r = fold_samples([_sample(9.0), _sample(10.0), _sample(13.0)],
                     interval_s=900)
    assert r["quoted_spread_width_bps"] == pytest.approx((13.0 - 9.0) / 2.0)
    b = r["spread_dispersion_basis"]
    assert "derived from data" in b
    assert "HALF THE OBSERVED RANGE" in b
    assert "900s apart" in b
    # R1: the basis must not overclaim what a range at this n can support
    assert "not a sigma claim" in b


def test_two_distinct_values_are_enough_to_resolve_a_width():
    r = fold_samples([_sample(10.0), _sample(10.0), _sample(10.5)],
                     interval_s=60)
    assert r["quoted_spread_width_bps"] == pytest.approx(0.25)


# ---- PIN 3: the headline and the arithmetic belong to one observation ---

def test_the_published_point_is_the_median_sample_not_the_arrival_middle():
    """The shipped fold took `samples[len // 2]`, the middle sample by
    ARRIVAL. It agreed with the median only because every sample was
    identical; the moment they differ the profile and the all-in figure
    would belong to a different observation than the headline spread."""
    # arrival order puts 40.0 in the middle; the median is 10.0
    samples = [_sample(10.0, venue_pair="A"), _sample(40.0, venue_pair="B"),
               _sample(4.0, venue_pair="C")]
    assert samples[len(samples) // 2]["quoted_spread_bps"] == 40.0
    r = fold_samples(samples, interval_s=300)
    assert r["quoted_spread_bps_median"] == 10.0
    assert r["quoted_spread_bps"] == 10.0            # the median sample
    assert r["venue_pair"] == "A"                    # ...and its whole row
    assert r["all_in_round_trip_bps"] == pytest.approx(2.0 * (80.0 + 5.0))


def test_the_fold_is_deterministic_on_a_tie():
    a = _sample(10.0, venue_pair="FIRST")
    b = _sample(10.0, venue_pair="SECOND")
    assert fold_samples([a, b], interval_s=10)["venue_pair"] == "FIRST"
    assert fold_samples([b, a], interval_s=10)["venue_pair"] == "SECOND"


# ---- PIN 4: the refusals -----------------------------------------------

def test_no_samples_is_refused_rather_than_folded_to_zero():
    with pytest.raises(PerInstrumentMisuse) as e:
        fold_samples([], interval_s=1.2)
    assert "ABSENT rather than zero" in str(e.value)


def test_a_missing_or_negative_spacing_is_refused():
    for bad in (None, -1.0):
        with pytest.raises(PerInstrumentMisuse) as e:
            fold_samples([_sample(10.0)], interval_s=bad)
        assert "sample spacing" in str(e.value)


def test_a_single_sample_resolves_no_width():
    r = fold_samples([_sample(10.0)], interval_s=0)
    assert r["quoted_spread_width_bps"] is None
    assert "UNRESOLVED" in r["spread_dispersion_basis"]


# ---- PIN 5: the finding itself, on the shipped store -------------------

def test_the_shipped_rows_show_the_samples_never_moved():
    """The measurement that produced this build. Legacy rows are those
    written before the fold retained its spacing; every one of them has a
    point spread equal to its own median, which is what identical samples
    produce and what independent ones would not."""
    if not os.path.exists(STORE):
        pytest.skip("no per-instrument cost store on this machine")
    rows = [json.loads(l) for l in
            open(STORE, encoding="utf-8").read().splitlines() if l.strip()]
    # **SELECTED BY WHAT THEY ARE, not by what they lack (2026-10-03).**
    # "legacy" means a pre-fold WALK row. Selecting on the absence of
    # `sample_interval_s` alone also swept in a second writer's `roll_15m`
    # rows, which never had that field and carry `spread_bps` instead of
    # `quoted_spread_bps` — so the selector KeyError'd on rows it was never
    # about. An absence is a weak identity; the fields the test then reads are
    # the real one.
    legacy = [r for r in rows
              if "sample_interval_s" not in r
              and "quoted_spread_bps" in r
              and "quoted_spread_bps_median" in r]
    if not legacy:
        pytest.skip("no pre-fold rows left in the store")
    agree = [r for r in legacy
             if abs(r["quoted_spread_bps"]
                    - r["quoted_spread_bps_median"]) < 1e-12]
    assert len(agree) == len(legacy), (
        f"{len(legacy) - len(agree)} of {len(legacy)} legacy rows disagree; "
        "the finding was that ALL of them agree")
    # and none of them carries a width at all — the gap G09 waits on
    assert all("quoted_spread_width_bps" not in r for r in legacy)
