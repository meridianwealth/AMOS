"""F299 / CL-1289 — `latest_visible_bar` returned the last bar in LIST order.

THE DEFECT, measured 2026-12-09 by session A15 (audit R12, dossier FP33) and
reproduced by this file's plant: bars stamped 36000, 28800, 32400 in that
order, close convention, as_of 36000. `latest_visible_bar` returned the
32400 bar while `visible_bars(...).newest_close` reported 36000 beside it: a
stale bar read, silently, in the helper written to prevent one.

THE RULE BUILT (research/R-CL1289-alignment-chronology.md): `visible_bars`
REFUSES a series whose close times step BACKWARD, as the estate's two other
chronology owners do (`provenance.verify_spacing`, and
`bar_completeness._chronology`, F43 / CL-1267, which declares a backward step
untrusted). An EQUAL step is named-not-refused there, so it is tolerated here,
except where it makes the answer ambiguous: two DIFFERENT bars sharing the
newest close leave no single latest bar, and `latest_visible_bar` refuses
rather than pick one (the `series/repeated_stamps.py` rule: choosing one would
declare a truth the vendor did not settle).

Each plant has a twin on the same path that is healthy and must stay green.
"""
from __future__ import annotations

import pytest

from adaptive_apex.series.alignment import (
    AlignmentUndeterminable,
    AlignmentUnordered,
    latest_visible_bar,
    visible_bars,
)
from adaptive_apex.series.provenance import SeriesProvenance


def _prov(**kw) -> SeriesProvenance:
    base = dict(series_id="T", bar_interval_seconds=3600,
                timestamp_unit="seconds", timestamp_convention="close",
                interval_declared_by="VENDOR_DOCUMENTED", symbol="X",
                venue="v", source="s", trusted_bars=0)
    base.update(kw)
    return SeriesProvenance(**base)


# ---------------------------------------------------------------- the plant

def test_plant_FP33_unordered_input_never_yields_the_older_bar():
    """THE AUDIT'S FIXTURE, verbatim. Before the fix this returned
    {'ts': 32400}. Now the input is refused: no bar is handed out at all."""
    bars = [{"ts": 36000}, {"ts": 28800}, {"ts": 32400}]
    with pytest.raises(AlignmentUnordered, match="index 1"):
        latest_visible_bar(bars, provenance=_prov(), as_of=36000)


def test_twin_FP33_the_same_bars_in_order_yield_the_newest():
    bars = [{"ts": 28800}, {"ts": 32400}, {"ts": 36000}]
    assert latest_visible_bar(bars, provenance=_prov(), as_of=36000) == {"ts": 36000}
    window = visible_bars(bars, provenance=_prov(), as_of=36000)
    assert window.bars[-1]["ts"] == window.newest_close == 36000


# ------------------------------------------- what the mechanism does beyond it

def test_visible_bars_refuses_a_backward_step_too():
    """The defect lives in the WINDOW's order, not only in its last element:
    `real_calibration_builder` hands `window.bars` to a feature builder that
    reads it positionally. The refusal is at `visible_bars`, for every
    consumer, not patched into the one helper the audit fixture called."""
    bars = [{"ts": 0}, {"ts": 7200}, {"ts": 3600}]
    with pytest.raises(AlignmentUnordered, match="do not advance"):
        visible_bars(bars, provenance=_prov(), as_of=7200)


def test_a_backward_step_among_bars_not_yet_visible_still_refuses():
    """The series' chronology is broken whether or not the decision can see
    the offending bar; CL-1267 declares such a series wholly untrusted, and a
    window cut from it would be ordered only by luck of the as_of."""
    bars = [{"ts": 0}, {"ts": 3600}, {"ts": 14400}, {"ts": 10800}]
    with pytest.raises(AlignmentUnordered):
        visible_bars(bars, provenance=_prov(), as_of=3600)


def test_backward_is_judged_on_CLOSE_time_under_the_open_convention():
    prov = _prov(timestamp_convention="open")
    with pytest.raises(AlignmentUnordered):
        visible_bars([{"ts": 3600}, {"ts": 0}], provenance=prov, as_of=10 ** 6)
    window = visible_bars([{"ts": 0}, {"ts": 3600}], provenance=prov, as_of=7200)
    assert window.newest_close == 7200


def test_the_refusal_is_an_AlignmentUndeterminable():
    """A caller that already catches the alignment rule's refusal catches
    this one; nothing is widened into a bare crash."""
    assert issubclass(AlignmentUnordered, AlignmentUndeterminable)
    assert issubclass(AlignmentUnordered, ValueError)


def test_the_refusal_names_the_series_the_index_and_both_closes():
    with pytest.raises(AlignmentUnordered) as caught:
        visible_bars([{"ts": 7200}, {"ts": 3600}],
                     provenance=_prov(series_id="BTC-1h"), as_of=7200)
    message = str(caught.value)
    assert "BTC-1h" in message and "index 1" in message
    assert "7200" in message and "3600" in message


# ------------------------------------------------------------- equal closes

def test_an_identical_repeat_is_tolerated_and_is_one_bar():
    """Named-not-refused, as `bar_completeness._chronology` treats it: an
    identical repeat is one bar served twice, so the latest bar is not in
    doubt."""
    bars = [{"ts": 0, "c": 1.0}, {"ts": 3600, "c": 2.0}, {"ts": 3600, "c": 2.0}]
    window = visible_bars(bars, provenance=_prov(), as_of=3600)
    assert len(window) == 3 and window.newest_close == 3600
    assert latest_visible_bar(bars, provenance=_prov(), as_of=3600) == {"ts": 3600, "c": 2.0}


def test_plant_conflicting_bars_at_the_newest_close_refuse():
    """Two prices claiming one slot: list order would pick the last one seen,
    which is the defect `series/fx_candle.py` plants as "keep the last"."""
    bars = [{"ts": 0, "c": 1.0}, {"ts": 3600, "c": 2.0}, {"ts": 3600, "c": 9.0}]
    with pytest.raises(AlignmentUnordered, match="newest close"):
        latest_visible_bar(bars, provenance=_prov(), as_of=3600)


def test_twin_a_conflict_older_than_the_newest_close_is_not_this_helpers_call():
    """The latest bar is unambiguous; the older conflict is the write-side
    owner's (`series/repeated_stamps.py`), and the window keeps both rows as
    it always did."""
    bars = [{"ts": 0, "c": 1.0}, {"ts": 0, "c": 9.0}, {"ts": 3600, "c": 2.0}]
    assert latest_visible_bar(bars, provenance=_prov(), as_of=3600) == {"ts": 3600, "c": 2.0}
    assert len(visible_bars(bars, provenance=_prov(), as_of=3600)) == 3


def test_nothing_visible_is_still_none_not_a_refusal():
    assert latest_visible_bar([{"ts": 7200}], provenance=_prov(), as_of=0) is None
