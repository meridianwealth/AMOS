"""G09 step 1: coverage must SEE the venue-measured store, and must not
confuse a measured cost with a ratified schedule or with a BAND.

`cost_coverage.py`'s own docstring promised: *"`G09` becomes buildable the
day coverage is non-zero, and the estate can see that day arrive rather than
discover it."* Measured 2026-10-01 (ledger addendum 487): the day had
arrived and the module could not see it. Coverage reported **0 of 120
priceable (0.0%)** and printed *"ZERO … `G09 CP-FABRIC-COST` cannot gate on
a cost block that no row has"*, while `data/health/per_instrument_cost.jsonl`
held **105 rows, every one of them a targeted instrument**. The evidence had
landed in a different store from the one the instrument looked in.

With the measured store supplied: **105 of 120 MEASURED (87.5%)**, the gap
falls from 120 to 15 (11 equities, 4 crypto), and **0 of 120 can answer R6**
— because a cost figure is not a band and no measured row has a resolved
width (addendum 485: the three samples were 1.2 s apart and read the same
book).

Three separations this file exists to hold:
  * MEASURED is JUNIOR to PRICED and consulted only where the registry
    refuses — a ratified, bitemporal schedule is not one day's observation;
  * `priceable` keeps meaning REGISTRY-priceable, so no existing caller's
    gate widens by accident;
  * a COST is not a BAND, so `can_answer_r6` is false on a measured row with
    no resolved width.
"""

import datetime as dt

import pytest

from adaptive_apex.prospecting.cost_coverage import (
    ABSENT, MEASURED, NEEDS_SHARE_PRICE, PRICED, coverage_for,
    measured_index, report_line, tally, unpriceable_by_class)

AS_OF = dt.date(2026, 10, 1)
ROWS = [
    {"instrument": "SAHARA-USD", "venue": "kraken", "asset_class": "crypto"},
    {"instrument": "JUNO-USD", "venue": "kraken", "asset_class": "crypto"},
    {"instrument": "GMAB.CO", "venue": "eodhd", "asset_class": "equity"},
]


def _measured(instrument, *, on="2026-10-01", rt=192.8, width=None,
              venue="kraken", taker=80.0):
    return {"instrument": instrument, "venue": venue, "run_on": on,
            "all_in_round_trip_bps": rt, "quoted_spread_width_bps": width,
            "fee_tier": {"taker_bps": taker, "venue": venue}}


# ---- the registry stays senior -----------------------------------------

def test_a_measured_row_is_only_consulted_where_the_registry_refuses():
    """A ratified schedule is a dated governance act; a measured row is one
    day's observation. BTC-USD/kraken IS registered, so it must come back
    PRICED even when a measured row also exists for it."""
    rows = [{"instrument": "BTC-USD", "venue": "kraken",
             "asset_class": "crypto"}]
    cov = coverage_for(rows, as_of=AS_OF,
                       measured_rows=[_measured("BTC-USD", rt=999.0)])
    assert len(cov) == 1
    assert cov[0].status == PRICED
    assert cov[0].measured_round_trip_bps is None   # not folded in
    assert cov[0].priceable is True


def test_supplying_no_measured_rows_reproduces_the_old_behaviour():
    cov = coverage_for(ROWS, as_of=AS_OF)
    assert [c.status for c in cov] == [ABSENT, ABSENT, ABSENT]
    t = tally(cov)
    assert t[MEASURED] == 0 and t[PRICED] == 0
    assert "ZERO" in report_line(cov)


def test_a_measured_row_turns_absent_into_measured_and_never_into_priced():
    cov = coverage_for(ROWS, as_of=AS_OF, measured_rows=[
        _measured("SAHARA-USD", rt=192.8),
        _measured("JUNO-USD", rt=13373.7)])
    by = {c.instrument: c for c in cov}
    assert by["SAHARA-USD"].status == MEASURED
    assert by["JUNO-USD"].status == MEASURED
    assert by["GMAB.CO"].status == ABSENT        # nothing measured for it
    # junior to PRICED in every sense that could widen a gate
    assert by["SAHARA-USD"].priceable is False
    assert by["SAHARA-USD"].costed is True
    assert by["JUNO-USD"].measured_round_trip_bps == pytest.approx(13373.7)
    # and the reason names BOTH records
    assert "venue-MEASURED" in by["SAHARA-USD"].reason
    assert "Registry said" in by["SAHARA-USD"].reason


# ---- a COST is not a BAND ----------------------------------------------

def test_a_measured_cost_without_a_width_cannot_answer_r6():
    """Addendum 485: all 105 shipped rows carry no resolved width, because
    the samples were 1.2 s apart and read the same book. R6's third verdict
    needs the band, so a point must not satisfy it."""
    cov = coverage_for(ROWS, as_of=AS_OF,
                       measured_rows=[_measured("SAHARA-USD", width=None)])
    m = [c for c in cov if c.status == MEASURED][0]
    assert m.measured_width_bps is None
    assert m.can_answer_r6 is False
    t = tally(cov)
    assert t[MEASURED] == 1
    assert t["measured_with_resolved_width"] == 0
    assert t["can_answer_r6"] == 0


def test_a_measured_cost_WITH_a_width_can_answer_r6():
    cov = coverage_for(ROWS, as_of=AS_OF,
                       measured_rows=[_measured("SAHARA-USD", width=4.5)])
    m = [c for c in cov if c.status == MEASURED][0]
    assert m.measured_width_bps == pytest.approx(4.5)
    assert m.can_answer_r6 is True
    assert tally(cov)["can_answer_r6"] == 1


# ---- bitemporal, like the registry -------------------------------------

def test_a_measurement_cannot_inform_a_date_before_it_was_taken():
    meas = [_measured("SAHARA-USD", on="2026-10-01")]
    assert tally(coverage_for(ROWS, as_of=dt.date(2026, 9, 30),
                              measured_rows=meas))[MEASURED] == 0
    assert tally(coverage_for(ROWS, as_of=dt.date(2026, 10, 1),
                              measured_rows=meas))[MEASURED] == 1


def test_the_newest_measurement_on_or_before_the_date_wins():
    meas = [_measured("SAHARA-USD", on="2026-09-20", rt=100.0),
            _measured("SAHARA-USD", on="2026-10-01", rt=200.0),
            _measured("SAHARA-USD", on="2026-10-05", rt=300.0)]
    idx = measured_index(meas, as_of=AS_OF)
    assert idx[("SAHARA-USD", "kraken")]["all_in_round_trip_bps"] == 200.0


def test_an_undated_measurement_is_skipped_not_assumed_current():
    bad = dict(_measured("SAHARA-USD"))
    bad.pop("run_on")
    assert measured_index([bad], as_of=AS_OF) == {}
    assert tally(coverage_for(ROWS, as_of=AS_OF,
                              measured_rows=[bad]))[MEASURED] == 0


def test_the_index_keys_on_venue_as_well_as_instrument():
    meas = [_measured("SAHARA-USD", venue="otherexchange")]
    assert tally(coverage_for(ROWS, as_of=AS_OF,
                              measured_rows=meas))[MEASURED] == 0


# ---- the report says what is true, including what is still missing -----

def test_the_report_stops_saying_zero_and_names_what_is_still_absent():
    cov = coverage_for(ROWS, as_of=AS_OF, measured_rows=[
        _measured("SAHARA-USD"), _measured("JUNO-USD", rt=13373.7)])
    line = report_line(cov)
    assert "ZERO" not in line
    assert "2 venue-MEASURED" in line
    assert "0 of those with a resolved width" in line
    # the honest successor sentence
    assert "can answer R6" in line
    assert "a cost figure is not a band" in line


def test_a_measured_row_is_no_longer_counted_as_a_gap_to_fill():
    cov = coverage_for(ROWS, as_of=AS_OF,
                       measured_rows=[_measured("SAHARA-USD"),
                                      _measured("JUNO-USD")])
    # only the equity remains unpriced and uncosted
    assert unpriceable_by_class(cov) == {"equity": 1}


def test_no_row_is_ever_dropped_whatever_the_store_holds():
    """The module's own standing promise: it GATES NOTHING and DROPS
    NOTHING."""
    for meas in ([], [_measured("SAHARA-USD")], [_measured("NOT-TARGETED")]):
        cov = coverage_for(ROWS, as_of=AS_OF, measured_rows=meas)
        assert len(cov) == len(ROWS)
        assert [c.instrument for c in cov] == [r["instrument"] for r in ROWS]
        assert tally(cov)["targeted"] == len(ROWS)
        assert all(c.status in (PRICED, ABSENT, MEASURED, NEEDS_SHARE_PRICE)
                   for c in cov)
