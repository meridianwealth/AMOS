"""The tag's round trip, the attribution it powers, and the closes lessons take."""

from __future__ import annotations

import pytest

from adaptive_apex.connectors.venue_telemetry import (
    VenueFill, attribute_fill, delay_bars, fill_to_telemetry_row)
from adaptive_apex.contracts.order_tagging import (
    OrderTagMisuse, make_client_order_id, parse_client_order_id)
from adaptive_apex.research.decay_monitor import (
    DecayMonitorMisuse, open_lessons, resolve_lesson)


# ---------------------------------------------------------------- the contract

def test_the_round_trip_is_exact():
    cid = make_client_order_id(strategy_id="NEW1",
                               signal_at_compact="20260828T143000",
                               sequence=2)
    tag = parse_client_order_id(cid)
    assert tag.strategy_id == "NEW1"
    assert tag.signal_at_compact == "20260828T143000"
    assert tag.sequence == 2


def test_a_foreign_id_parses_as_not_ours_never_an_error():
    """Venues carry other systems' ids; a mixed account is the normal case."""
    for foreign in (None, "", "TWS-12345", "AMOS2-X-20260828T143000-1",
                    "AMOS1-bad", "AMOS1-S1-notatime-1", "AMOS1-S1-20260828T143000-zero"):
        assert parse_client_order_id(foreign) is None


def test_a_separator_in_the_strategy_id_round_trips_verbatim():
    """CL-538, 2026-11-12: this test asserted the refusal ("a hyphenated id
    would shift every later field on parse"), which refused every registered
    id. The premise was false: the tag is parsed from the right, where both
    fields are fixed-format, so a hyphenated id comes back verbatim."""
    tag = parse_client_order_id(make_client_order_id(
        strategy_id="NEW-1", signal_at_compact="20260828T143000"))
    assert tag.strategy_id == "NEW-1"
    with pytest.raises(OrderTagMisuse, match="empty"):
        make_client_order_id(strategy_id="",
                             signal_at_compact="20260828T143000")


def test_a_free_form_signal_time_is_refused():
    with pytest.raises(OrderTagMisuse, match="YYYYMMDDTHHMMSS"):
        make_client_order_id(strategy_id="NEW1",
                             signal_at_compact="2026-08-28 14:30")


# ------------------------------------------------------------- the attribution

def _fill(ref):
    return VenueFill(venue="kraken", fill_id="TX9", symbol="XBTUSD",
                     side="buy", executed_at="1724855400.0", quantity=0.001,
                     price=60000.0, notional=60.0, fee=0.48,
                     client_order_ref=ref)


def test_a_tagged_fill_attributes_mechanically():
    cid = make_client_order_id(strategy_id="NEW1",
                               signal_at_compact="20260828T143000")
    fill = attribute_fill(_fill(cid))
    assert fill.strategy_id == "NEW1"
    assert fill.signal_at_compact == "20260828T143000"


def test_a_foreign_ref_leaves_the_fill_held():
    fill = attribute_fill(_fill("TWS-999"))
    assert fill.strategy_id is None


def test_the_attributed_fill_measures_its_own_delay():
    """The tag's whole point: signal time travels the round trip, so delay is
    fill time minus signal time — here 1800s on 900s bars = 2 bars."""
    import calendar
    import time

    cid = make_client_order_id(strategy_id="NEW1",
                               signal_at_compact="20260828T140000")
    fill = attribute_fill(_fill(cid))
    signal_epoch = calendar.timegm(time.strptime("20260828T140000",
                                                 "%Y%m%dT%H%M%S"))
    row = fill_to_telemetry_row(fill, telemetry_id="R1",
                                bar_seconds=900.0,
                                executed_at_epoch=signal_epoch + 1800.0)
    assert row["observed_delay_bars"] == pytest.approx(2.0)


def test_a_fill_before_its_own_signal_yields_none_not_zero():
    """Clock skew or a mis-tagged order; zero would hide either."""
    assert delay_bars(signal_at_compact="20260828T150000",
                      executed_at_epoch=0.0, bar_seconds=900.0) is None


def test_an_untagged_fill_has_no_delay():
    row = fill_to_telemetry_row(
        attribute_fill(_fill(make_client_order_id(
            strategy_id="NEW1", signal_at_compact="20260828T143000"))),
        telemetry_id="R1")               # no bar_seconds supplied
    assert row["observed_delay_bars"] is None


# ------------------------------------------------------------ lesson closure

def _file_lesson(tmp_path):
    from adaptive_apex.research.decay_monitor import _append
    path = tmp_path / "lessons.jsonl"
    _append(path, {"lesson_id": "L1", "kind": "REAL", "date": "2026-08-28",
                   "source": "test", "strategy_id": "S1", "cause": "c",
                   "statement": "s", "response_route": "r", "resolved": False})
    return path


def test_a_lesson_closes_by_implementation_or_by_reasoned_rejection(tmp_path):
    path = _file_lesson(tmp_path)
    resolve_lesson(path, lesson_id="L1", resolution="REJECTED",
                   reason="reviewed; the convention already covers this case",
                   resolved_on="2026-08-29")
    assert open_lessons(path) == (), "a reasoned rejection closes the lesson"


def test_a_close_without_a_reason_is_refused(tmp_path):
    path = _file_lesson(tmp_path)
    with pytest.raises(DecayMonitorMisuse, match="clear the list"):
        resolve_lesson(path, lesson_id="L1", resolution="IMPLEMENTED",
                       reason=" ", resolved_on="2026-08-29")


def test_an_unknown_lesson_cannot_be_resolved(tmp_path):
    path = _file_lesson(tmp_path)
    with pytest.raises(DecayMonitorMisuse, match="never filed"):
        resolve_lesson(path, lesson_id="GHOST", resolution="REJECTED",
                       reason="does not matter", resolved_on="2026-08-29")


def test_the_first_resolution_stands(tmp_path):
    path = _file_lesson(tmp_path)
    resolve_lesson(path, lesson_id="L1", resolution="IMPLEMENTED",
                   reason="done and verified", resolved_on="2026-08-29")
    with pytest.raises(DecayMonitorMisuse, match="already resolved"):
        resolve_lesson(path, lesson_id="L1", resolution="REJECTED",
                       reason="second thoughts", resolved_on="2026-08-30")


def test_the_filing_stays_readable_after_the_close(tmp_path):
    """Append-only: a closed lesson whose filing vanished would be a clean
    state nobody could audit."""
    path = _file_lesson(tmp_path)
    resolve_lesson(path, lesson_id="L1", resolution="IMPLEMENTED",
                   reason="done", resolved_on="2026-08-29")
    lines = path.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 2, "the resolution is a second row, not an overwrite"
