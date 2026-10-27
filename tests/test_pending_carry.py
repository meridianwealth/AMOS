"""CL-412 (F106): the carried-decision reader, on planted state rows — hermetic.

Each verdict is pinned on the smallest row pair that produces it, and the case
that fired the old tripwire (S-BG-7669) is pinned as FRESH_CONSUMED.
"""
from __future__ import annotations

import pytest

from adaptive_apex.testing import pending_carry as PC

#: CHFSGD's daily bars around the S-BG-7669 event, as the cache holds them
#: (2026-10-17 is absent from the vendor file; 10-18 is present).
FX = ["2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15", "2026-10-16",
      "2026-10-18", "2026-10-19", "2026-10-20"]


def row(last, pending=None, held=False, bars=None, trades=0, expired=None, sid="S-T"):
    r = {"strategy_id": sid, "last_date": last, "pending": pending, "held": held,
         "trades_this_step": trades, "bars_this_step": len(bars) if bars else 0,
         "bar_equity": [[d, 1.0] for d in (bars or [])]}
    if expired is not None:
        r["pending_expired"] = expired
    return r


def one(rows, series=FX):
    ev = PC.carry_events(rows)
    assert len(ev) == 1, ev
    return ev[0], PC.judge(ev[0], series)


def test_the_case_that_fired_the_tripwire_is_a_fresh_fill_across_a_cycle_gap():
    e, v = one([row("2026-10-14", "exit", held=True, bars=["2026-10-14"]),
                row("2026-10-19", None, bars=FX[3:7], trades=1)])
    assert v == PC.FRESH_CONSUMED
    assert e.cycle_gap_days == 5, "five calendar days between rows, one bar in the series"


def test_a_window_that_rolled_past_the_decision_and_was_dropped_is_correct():
    exp = {"pending": "enter", "decided_after": "2026-10-13", "last_in_series": False}
    _, v = one([row("2026-10-13", "enter", bars=["2026-10-13"]),
                row("2026-10-19", None, bars=FX[5:7], trades=0, expired=exp)])
    assert v == PC.EXPIRED_STALE


def test_the_record_witnesses_the_window_even_when_the_cache_now_holds_the_bar():
    """The engine's window lacked the decision bar; the cache read later has
    it. The expiry's own `last_in_series: False` is the witness, so this is
    not a WRONG_EXPIRY."""
    exp = {"pending": "enter", "decided_after": "2026-10-13", "last_in_series": False}
    _, v = one([row("2026-10-13", "enter", bars=["2026-10-13"]),
                row("2026-10-14", None, bars=["2026-10-14"], expired=exp)])
    assert v == PC.EXPIRED_STALE


def test_a_stale_order_that_filled_is_a_missed_stale():
    _, v = one([row("2026-10-12", "enter", bars=["2026-10-12"]),
                row("2026-10-16", None, bars=["2026-10-15", "2026-10-16"], trades=1)])
    assert v == PC.MISSED_STALE


def test_a_fresh_order_that_was_dropped_is_a_wrong_expiry():
    exp = {"pending": "enter", "decided_after": "2026-10-16", "last_in_series": True}
    _, v = one([row("2026-10-16", "enter", bars=["2026-10-16"]),
                row("2026-10-18", None, bars=["2026-10-18"], expired=exp)])
    assert v == PC.WRONG_EXPIRY, "Friday-to-Monday shaped: one bar, two calendar days"


def test_a_fresh_actionable_order_that_booked_nothing_vanished():
    _, v = one([row("2026-10-14", "enter", bars=["2026-10-14"]),
                row("2026-10-15", None, bars=["2026-10-15"], trades=0)])
    assert v == PC.VANISHED


def test_a_non_actionable_carry_booking_nothing_is_not_vanished():
    _, v = one([row("2026-10-14", "enter", held=True, bars=["2026-10-14"]),
                row("2026-10-15", None, held=True, bars=["2026-10-15"], trades=0)])
    assert v == PC.FRESH_CONSUMED


def test_no_series_is_unverifiable_never_a_pass():
    e, _ = one([row("2026-10-14", "exit", held=True), row("2026-10-15", None, trades=1)])
    assert PC.judge(e, None) == PC.UNVERIFIABLE
    assert PC.judge(e, []) == PC.UNVERIFIABLE


def test_a_legacy_row_without_bar_equity_is_inferred_only_for_one_bar():
    legacy = [row("2026-10-14", "exit", held=True), row("2026-10-15", None, trades=1)]
    for r in legacy:
        r.pop("bar_equity")
    _, v = one(legacy)
    assert v == PC.FRESH_CONSUMED
    several = [row("2026-10-14", "exit", held=True), row("2026-10-16", None, trades=1)]
    for r in several:
        r.pop("bar_equity")
    _, v = one(several)
    assert v == PC.UNVERIFIABLE, "two bars advanced and the first is not recorded"


def test_rows_that_processed_no_bar_carry_the_decision_unchanged():
    rows = [row("2026-10-14", "exit", held=True, bars=["2026-10-14"]),
            row("2026-10-14", "exit", held=True), row("2026-10-14", "exit", held=True),
            row("2026-10-15", None, bars=["2026-10-15"], trades=1)]
    e, v = one(rows)
    assert (e.decided_after, v) == ("2026-10-14", PC.FRESH_CONSUMED)


def test_an_expiry_recorded_on_a_repeat_row_is_not_lost():
    exp = {"pending": "enter", "decided_after": "2026-10-12", "last_in_series": False}
    rows = [row("2026-10-12", "enter", bars=["2026-10-12"]),
            row("2026-10-19", None, bars=["2026-10-19"]),
            row("2026-10-19", None, expired=exp)]
    _, v = one(rows)
    assert v == PC.EXPIRED_STALE


def test_a_float_target_is_actionable_and_judged_the_same_way():
    _, v = one([row("2026-10-14", 0.5, bars=["2026-10-14"]),
                row("2026-10-15", None, bars=["2026-10-15"], trades=0)])
    assert v == PC.VANISHED


def test_strategies_are_judged_separately():
    rows = [row("2026-10-14", "exit", held=True, bars=["2026-10-14"], sid="A"),
            row("2026-10-14", None, bars=["2026-10-14"], sid="B"),
            row("2026-10-15", None, bars=["2026-10-15"], trades=1, sid="A")]
    ev = PC.carry_events(rows)
    assert [e.strategy_id for e in ev] == ["A"]


def test_the_summary_partitions_and_names_every_violation():
    ev = PC.carry_events([row("2026-10-14", "enter", bars=["2026-10-14"]),
                          row("2026-10-15", None, bars=["2026-10-15"], trades=0)])
    vs = [PC.judge(e, FX) for e in ev]
    s = PC.summary(ev, vs)
    assert s["events"] == sum(s["counts"].values()) == 1
    assert set(s["counts"]) == set(PC.VERDICTS)
    assert s["violations"] == [("S-T", "2026-10-14", "2026-10-15", PC.VANISHED)]


@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-no-guard"], True),
    (["--plant-expire-always"], True),
    (["--plant-wall-clock"], True),
    (["--plant-vanish"], True),
    (["--plant-calendar-reader"], True),
])
def test_the_mc_gate_twin_is_green_and_every_plant_is_red(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cl412_carried_decisions.py",
         "--worlds", "120", "--seed", "20261027", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
