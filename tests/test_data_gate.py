"""Station 1 — the data gate kills hard, waives loudly, and marks cells.

The traps these tests pin:

* **Absence of an eligibility record is not eligibility** — `tradeable=None`
  is a HARD failure, M5's design carried to this gate. A gate that treated
  None as "probably fine" would admit every instrument nobody ever screened.
* **Close-only panels are a WAIVER with the estimator named** — the estate's
  actual working panels lack OHLC, and the consequence (Yang-Zhang
  unavailable, close-to-close fallback) must ride on the check, not be
  discovered when the ensemble refuses.
* **A cell that cannot be tested is CANNOT-TEST, not thinly tested** — and
  the instrument stays ready for the cells that hold.
* **Provenance is declared, not inferred** — blank refuses; a declaration
  carrying a survivorship defect kills at any length.
"""

import pytest

from adaptive_apex.research.data_gate import (
    DataGateMisuse, MAX_CALENDAR_GAP_DAYS, MIN_HISTORY_BARS, REMEDY_ROUTES,
    evaluate,
)


def _closes(n, start_year=2020):
    """n contiguous weekday-ish dates (every day; gaps introduced by tests)."""
    from datetime import date, timedelta
    d0 = date(start_year, 1, 1)
    return {str(d0 + timedelta(days=i)): 100.0 + i * 0.1 for i in range(n)}


def _labels_for(dates, label="calm"):
    return {ts: (label, "FILTERED") for ts in dates}


GOOD = dict(
    bar_size="1d",
    provenance="vendor daily closes, survivorship-free index membership, "
               "assembled 2026-08-27",
    tradeable=True,
    family_trips_per_bar=0.1,
    minimum_trades_per_cell=30,
    minimum_trades_provenance="chosen a priori: CLT floor used by the pilot",
)


class TestHardKills:
    def test_history_below_the_floor_is_not_ready_and_names_the_routes(self):
        closes = _closes(MIN_HISTORY_BARS - 1)
        v = evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"], regime_labels={}, **GOOD)
        assert not v.ready
        hist = next(c for c in v.checks if c.name == "history_length")
        assert not hist.met and not hist.waiver
        assert v.remedy_routes == REMEDY_ROUTES
        assert len(v.remedy_routes) == 4

    def test_tradeable_none_is_not_eligible(self):
        """Absence of an eligibility record must kill, not pass by default."""
        closes = _closes(MIN_HISTORY_BARS)
        v = evaluate(instrument="XYZ", dated_closes=closes,
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "tradeable": None})
        assert not v.ready
        trad = next(c for c in v.checks if c.name == "tradeable")
        assert not trad.met and "absence is not eligibility" in trad.measured

    def test_tradeable_false_kills(self):
        v = evaluate(instrument="XRP", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "tradeable": False})
        assert not v.ready

    def test_a_declared_survivorship_defect_kills_at_any_length(self):
        v = evaluate(instrument="SPY", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "provenance":
                        "reconstructed from current members — survivor bias "
                        "not removed"})
        assert not v.ready
        pit = next(c for c in v.checks
                   if c.name == "point_in_time_declaration")
        assert not pit.met

    def test_survivorship_free_declaration_passes_the_pit_check(self):
        """'survivorship-free' contains 'survivor' — the check must not kill
        the declaration that asserts the defect's ABSENCE."""
        v = evaluate(instrument="SPY", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={}, **GOOD)
        pit = next(c for c in v.checks
                   if c.name == "point_in_time_declaration")
        assert pit.met and v.ready


class TestWaivers:
    def test_close_only_panel_is_a_waiver_naming_the_lost_estimator(self):
        """The estate's real panels are close-only; ready, consequence stated."""
        v = evaluate(instrument="EFA", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={}, **GOOD)
        assert v.ready
        (w,) = [c for c in v.waivers if c.name == "ohlc_fields"]
        assert "Yang-Zhang" in w.consequence
        assert "close-to-close" in w.consequence

    def test_full_ohlc_clears_the_field_check(self):
        v = evaluate(instrument="BTC-USD",
                     dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["open", "high", "low", "close"],
                     regime_labels={}, **GOOD)
        fields = next(c for c in v.checks if c.name == "ohlc_fields")
        assert fields.met

    def test_an_interior_hole_is_a_waiver_not_a_kill(self):
        """The BTC missing-November shape: a gap far over tolerance waives."""
        from datetime import date, timedelta
        d0 = date(2020, 1, 1)
        closes = {}
        for i in range(MIN_HISTORY_BARS):
            skip = 30 if i > 250 else 0  # a month-wide hole mid-series
            closes[str(d0 + timedelta(days=i + skip))] = 100.0
        v = evaluate(instrument="BTC-USD", dated_closes=closes,
                     fields_present=["open", "high", "low", "close"],
                     regime_labels={}, **GOOD)
        assert v.ready
        (gap,) = [c for c in v.waivers if c.name == "interior_gaps"]
        assert "31 days" in gap.measured  # the 30-day skip plus the 1-day step

    def test_weekend_sized_gaps_pass(self):
        v = evaluate(instrument="SPY", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={}, **GOOD)
        gap = next(c for c in v.checks if c.name == "interior_gaps")
        assert gap.met, f"contiguous days must clear {MAX_CALENDAR_GAP_DAYS}d"

    def test_unparseable_dates_waive_and_say_the_check_did_not_run(self):
        closes = {f"bar-{i:04d}": 100.0 for i in range(MIN_HISTORY_BARS)}
        v = evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"], regime_labels={}, **GOOD)
        gap = next(c for c in v.checks if c.name == "interior_gaps")
        assert not gap.met and "not run" in gap.measured


class TestRegimeCells:
    def test_a_thin_cell_is_cannot_test_and_the_instrument_stays_ready(self):
        closes = _closes(600)
        dates = sorted(closes)
        labels = {ts: ("calm", "FILTERED") for ts in dates[:550]}
        labels.update({ts: ("stress", "FILTERED") for ts in dates[550:]})
        v = evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"], regime_labels=labels, **GOOD)
        assert v.ready
        by_label = {c.label: c for c in v.cells}
        assert by_label["calm"].can_test          # 550 * 0.1 = 55 >= 30
        thin = by_label["stress"]                 # 50 * 0.1 = 5 < 30
        assert not thin.can_test
        assert "CANNOT-TEST" in thin.reason
        assert "pilot" in thin.reason             # the estimate is verified later
        assert GOOD["minimum_trades_provenance"] in thin.reason

    def test_unfiltered_labels_are_refused_not_counted(self):
        closes = _closes(MIN_HISTORY_BARS)
        labels = {ts: ("calm", "SMOOTHED") for ts in sorted(closes)}
        with pytest.raises(DataGateMisuse, match="FILTERED"):
            evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"], regime_labels=labels, **GOOD)

    def test_a_bare_label_without_marking_is_refused(self):
        closes = _closes(MIN_HISTORY_BARS)
        labels = {ts: "calm" for ts in sorted(closes)}
        with pytest.raises(DataGateMisuse, match="FILTERED"):
            evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"], regime_labels=labels, **GOOD)

    def test_negative_turnover_is_refused(self):
        closes = _closes(MIN_HISTORY_BARS)
        with pytest.raises(DataGateMisuse, match="negative"):
            evaluate(instrument="SPY", dated_closes=closes,
                     fields_present=["close"],
                     regime_labels=_labels_for(sorted(closes)),
                     **{**GOOD, "family_trips_per_bar": -0.1})


class TestRefusals:
    def test_blank_provenance_is_refused_not_defaulted(self):
        with pytest.raises(DataGateMisuse, match="provenance"):
            evaluate(instrument="SPY",
                     dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "provenance": "  "})

    def test_blank_minimum_trades_provenance_is_refused(self):
        with pytest.raises(DataGateMisuse, match="unmeasured"):
            evaluate(instrument="SPY",
                     dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "minimum_trades_provenance": ""})

    def test_blank_bar_size_is_refused(self):
        with pytest.raises(DataGateMisuse, match="bar size"):
            evaluate(instrument="SPY",
                     dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={},
                     **{**GOOD, "bar_size": ""})

    def test_there_is_no_floor_lowering_parameter(self):
        """NEVER LOWER THE FLOOR: the signature must not accept a history
        floor override — the remedy branch's four routes are the only exits."""
        import inspect
        params = inspect.signature(evaluate).parameters
        assert not any("min_history" in p or "floor" in p for p in params)

    def test_ready_verdict_carries_no_remedy_routes(self):
        v = evaluate(instrument="SPY", dated_closes=_closes(MIN_HISTORY_BARS),
                     fields_present=["close"], regime_labels={}, **GOOD)
        assert v.ready and v.remedy_routes == ()
