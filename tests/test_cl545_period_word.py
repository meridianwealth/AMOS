"""F16 / CL-545 (2026-11-04): a PERIOD's exposure word is its most informative
cycle's, not its last's.

T1 writes a period row every cycle and most cycles see no new bar, so
`one_per_period` read WAITING for a period an earlier cycle had seen a bar in:
through it, no strategy's record showed one exposed period, and a later WAITING
hid an earlier STALE. The last row stays right for the SCORE. The gate is
`scripts/mc_cl545_period_word.py`. Hermetic: every row is planted.
"""
from __future__ import annotations

import copy

import pytest

from adaptive_apex.alerts import activity
from adaptive_apex.research import family_fade as ff
from adaptive_apex.testing import forward_exposure as fe


def _row(sid, end, word, score=0.5):
    r = {"shape": "period", "strategy_id": sid, "period_end": end, "running_score": score}
    if word is not None:
        r["exposure"] = {"status": word, "exposed": word in fe.EXPOSED,
                         "fault": word in fe.FAULTS, "legs": {"S": {}}, "basis": "b"}
    return r


@pytest.mark.parametrize("words,want", [
    (["QUIET", "WAITING", "WAITING"], "QUIET"),
    (["ACTIVE", "WAITING"], "ACTIVE"),
    (["QUIET", "ACTIVE", "WAITING"], "ACTIVE"),
    (["STALE", "WAITING"], "STALE"),
    (["STALE", "QUIET", "WAITING"], "QUIET"),
    (["STALE", "BLOCKED", "WAITING"], "BLOCKED"),
    (["BLOCKED", "STUCK"], "STUCK"),
    (["WAITING", "WAITING"], "WAITING"),
    ([None, "WAITING"], "WAITING"),
    ([None, None], None),
    ([], None),
])
def test_a_periods_word_is_its_most_informative_cycles(words, want):
    assert fe.period_word(words) == want


def test_plant_a_period_that_saw_a_bar_reads_exposed_though_its_last_row_waits():
    rows = [_row("S", "2026-11-03", "QUIET", 0.1), _row("S", "2026-11-03", "WAITING", 0.2),
            _row("S", "2026-11-03", "WAITING", 0.3)]
    [one] = fe.one_per_period(rows)
    assert fe.exposure_of(one) == "QUIET"
    assert one["exposure"]["exposed"] is True and one["exposure"]["fault"] is False
    assert one["exposure"]["cycle_words"] == {"QUIET": 1, "WAITING": 2}
    assert one["exposure"]["last_status"] == "WAITING"
    assert fe.accrual([fe.exposure_of(one)])["exposed_periods"] == 1


def test_the_score_and_every_other_field_stay_the_last_rows():
    rows = [_row("S", "2026-11-03", "QUIET", 0.1), _row("S", "2026-11-03", "WAITING", 0.3)]
    rows[1]["extra"] = "kept"
    [one] = fe.one_per_period(rows)
    assert one["running_score"] == 0.3 and one["extra"] == "kept"
    assert one["exposure"]["legs"] == {"S": {}} and one["exposure"]["basis"] == "b"


def test_a_later_waiting_does_not_hide_an_earlier_fault():
    [one] = fe.one_per_period([_row("S", "d", "STALE"), _row("S", "d", "WAITING")])
    assert fe.exposure_of(one) == "STALE" and one["exposure"]["fault"] is True


def test_twin_a_one_cycle_period_keeps_its_word_and_an_unrecorded_row_is_untouched():
    q, u = _row("S", "d1", "QUIET"), _row("S", "d2", None)
    a, b = fe.one_per_period([q, u])
    assert fe.exposure_of(a) == "QUIET" and a["exposure"]["last_status"] == "QUIET"
    assert b is u and fe.exposure_of(b) is None


def test_the_recorded_rows_are_never_rewritten():
    rows = [_row("S", "d", "QUIET"), _row("S", "d", "WAITING")]
    before = copy.deepcopy(rows)
    fe.one_per_period(rows)
    assert rows == before


def test_periods_stay_in_order_and_strategies_apart():
    rows = [_row("B", "d2", "QUIET"), _row("A", "d2", "STALE"), _row("A", "d1", "ACTIVE")]
    got = [(r["strategy_id"], r["period_end"], fe.exposure_of(r)) for r in fe.one_per_period(rows)]
    assert got == [("A", "d1", "ACTIVE"), ("A", "d2", "STALE"), ("B", "d2", "QUIET")]


def test_now_is_still_the_newest_word_not_the_periods():
    rows = [_row("S", "d", "ACTIVE"), _row("S", "d", "WAITING")]
    assert fe.latest_exposure(rows, "S") == "WAITING"


def test_the_fade_reader_sees_a_fault_only_where_no_bar_was_seen():
    seen_a_bar = [_row("S", f"2026-10-{d:02d}", w) for d in range(1, 12)
                  for w in ("QUIET", "WAITING")]
    assert ff.member_trends(seen_a_bar)["S"].latest is not None
    last_day_faulted = seen_a_bar + [_row("S", "2026-10-12", "STALE"), _row("S", "2026-10-12", "WAITING")]
    assert "engine fault now (STALE)" in ff.member_trends(last_day_faulted)["S"].excluded_reason


def test_the_telegram_section_and_this_reader_order_the_words_alike():
    assert tuple(activity.EXPOSURE_ORDER) == tuple(fe.PERIOD_WORD_ORDER)
