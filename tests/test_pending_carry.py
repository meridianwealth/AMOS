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


# ---------------------------------------------------------------- CL-534 (F134)
#: Four 15m bars and their close instants (the vendor stamps the bar's start).
Q = ["2026-11-04 14:00:00", "2026-11-04 14:15:00", "2026-11-04 14:30:00",
     "2026-11-04 14:45:00", "2026-11-04 15:00:00", "2026-11-04 15:15:00"]


def _close_at(stamps):
    import datetime as dt
    out = {}
    for s in stamps:
        t = dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)
        out[s] = t + dt.timedelta(minutes=15)
    return out


QC = _close_at(Q)


def qrow(last, orders, held=False, bars=None, trades=0, expired=None, sid="S-Q"):
    r = row(last, None, held=held, bars=bars, trades=trades, expired=expired, sid=sid)
    r["pending_orders"] = orders
    r["fill_rule"] = {"rule": "first_close_at_or_after_decision_plus_delay",
                      "delay_s": 1800.0, "basis": "planted", "bounded": True}
    return r


def order(side, bar, due):
    return {"side": side, "decision_bar": bar, "decision_price": 100.0,
            "decision_close_utc": "x", "due_at": due}


#: decided on the 14:00 bar (close 14:15), delay 1800 s: due 14:45, which is
#: the close of the 14:30 bar — so a call resuming at 14:15 fills it on 14:30.
ENTER = order("enter", Q[0], "2026-11-04T14:45:00Z")


def test_cl534_plant_a_carried_queued_order_that_vanished_is_graded():
    """RED on 8dc7cfa0: the reader built events from `pending` only, so this
    carried order reached no reader at all."""
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]),
            qrow(Q[2], [], bars=[Q[1], Q[2]], trades=0)]
    ev = PC.carry_events(rows)
    assert len(ev) == 1, ev
    assert PC.judge(ev[0], Q, close_at=QC, fills={}) == PC.VANISHED


def test_cl534_twin_a_carried_queued_order_filled_at_its_due_bar_is_fresh():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]),
            qrow(Q[2], [], held=True, bars=[Q[1], Q[2]], trades=1)]
    ev = PC.carry_events(rows)
    assert len(ev) == 1, ev
    assert PC.judge(ev[0], Q, close_at=QC, fills={("S-Q", Q[0]): [Q[2]]}) == PC.FRESH_CONSUMED


def _one_q(rows, fills=None):
    ev = PC.carry_events(rows)
    assert len(ev) == 1, ev
    return PC.judge(ev[0], Q, close_at=QC, fills=fills)


def test_cl534_an_order_not_yet_due_is_carried_on():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[1], [ENTER], bars=[Q[1]])]
    assert _one_q(rows, {}) == PC.CARRIED_ON


def test_cl534_an_order_due_and_still_waiting_is_stuck():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[3], [ENTER], bars=[Q[1], Q[2], Q[3]])]
    assert _one_q(rows, {}) == PC.STUCK


def test_cl534_a_fill_on_a_later_bar_than_due_is_mistimed():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]),
            qrow(Q[3], [], held=True, bars=[Q[1], Q[2], Q[3]], trades=1)]
    assert _one_q(rows, {("S-Q", Q[0]): [Q[3]]}) == PC.MISTIMED


def test_cl534_a_pop_before_any_close_reached_due_is_mistimed():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[1], [], held=True, bars=[Q[1]], trades=1)]
    assert _one_q(rows, {("S-Q", Q[0]): [Q[1]]}) == PC.MISTIMED


def test_cl534_a_stale_queue_dropped_on_the_record_is_expired_stale():
    exp = {"pending_orders": [ENTER], "decided_after": Q[0], "last_in_series": True}
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[3], [], bars=[Q[2], Q[3]], expired=exp)]
    assert _one_q(rows, {}) == PC.EXPIRED_STALE


def test_cl534_a_fresh_queue_dropped_is_a_wrong_expiry():
    exp = {"pending_orders": [ENTER], "decided_after": Q[0], "last_in_series": True}
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[2], [], bars=[Q[1], Q[2]], expired=exp)]
    assert _one_q(rows, {}) == PC.WRONG_EXPIRY


def test_cl534_a_stale_queue_left_waiting_is_missed_stale():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[3], [ENTER], bars=[Q[2], Q[3]])]
    assert _one_q(rows, {}) == PC.MISSED_STALE


def test_cl534_every_order_of_a_queue_is_its_own_token_and_the_position_is_walked():
    """Enter then exit, both due by the resuming row's last bar: both owe a
    fill, because the walk starts flat and the enter flips it."""
    ex = order("exit", Q[1], "2026-11-04T15:00:00Z")
    rows = [qrow(Q[1], [ENTER, ex], bars=[Q[1]]),
            qrow(Q[4], [], bars=[Q[2], Q[3], Q[4]], trades=2)]
    ev = PC.carry_events(rows)
    assert [e.owes_fill for e in ev] == [True, True]
    assert all(e.fills_owed == 2 for e in ev)
    f = {("S-Q", Q[0]): [Q[2]], ("S-Q", Q[1]): [Q[3]]}
    assert [PC.judge(e, Q, close_at=QC, fills=f) for e in ev] == [PC.FRESH_CONSUMED] * 2


def test_cl534_without_trade_rows_a_short_count_reads_vanished_for_the_boundary():
    """The stated limit: the count cannot say WHICH token vanished."""
    ex = order("exit", Q[1], "2026-11-04T15:00:00Z")
    rows = [qrow(Q[1], [ENTER, ex], bars=[Q[1]]),
            qrow(Q[4], [], bars=[Q[2], Q[3], Q[4]], trades=1)]
    vs = [PC.judge(e, Q, close_at=QC, fills=None) for e in PC.carry_events(rows)]
    assert vs == [PC.VANISHED, PC.VANISHED]
    rows[1]["trades_this_step"] = 2
    vs = [PC.judge(e, Q, close_at=QC, fills=None) for e in PC.carry_events(rows)]
    assert vs == [PC.FRESH_CONSUMED] * 2


def test_cl534_a_one_bar_decision_converted_by_the_delayed_path_is_due_at_close_plus_delay():
    """`pending` on a next-close row, resumed by a delayed row: one token,
    due 14:15 + 1800 s = 14:45, the close of the 14:30 bar."""
    a = row(Q[0], "enter", bars=[Q[0]], sid="S-Q")
    b = qrow(Q[1], [{"side": "enter", "decision_bar": Q[0], "due_at": "2026-11-04T14:45:00Z"}],
             bars=[Q[1]])
    ev = PC.carry_events([a, b])
    assert len(ev) == 1 and ev[0].order.get("converted")
    assert PC.judge(ev[0], Q, close_at=QC, fills={}) == PC.CARRIED_ON
    b2 = qrow(Q[2], [], held=True, bars=[Q[1], Q[2]], trades=1)
    ev = PC.carry_events([a, b2])
    assert PC.judge(ev[0], Q, close_at=QC, fills={("S-Q", Q[0]): [Q[2]]}) == PC.FRESH_CONSUMED


def test_cl534_a_queued_carry_without_close_instants_is_unverifiable_never_passed():
    rows = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[1], [ENTER], bars=[Q[1]])]
    ev = PC.carry_events(rows)
    assert PC.judge(ev[0], Q, close_at=None, fills={}) == PC.UNVERIFIABLE


def test_cl534_a_one_bar_carry_is_judged_exactly_as_before():
    ev = PC.carry_events([row("2026-10-14", "exit", held=True, bars=["2026-10-14"]),
                          row("2026-10-19", None, bars=["2026-10-15", "2026-10-16", "2026-10-18",
                                                        "2026-10-19"], trades=1)])
    assert ev[0].order is None
    assert PC.judge(ev[0], FX) == PC.judge(ev[0], FX, close_at={}, fills={}) == PC.FRESH_CONSUMED


def test_cl534_consumed_record_gives_the_sub_day_dates_the_engine_was_handed():
    rows = [{"series": "BTC-USD.CC|15m", "date": Q[2], "prev_date": Q[1]},
            {"series": "BTC-USD.CC|15m", "date": Q[3], "prev_date": Q[2]},
            {"series": "BTC-USD.CC|1h", "date": "2026-11-04 16:00:00", "prev_date": Q[0]}]
    assert PC.consumed_series_dates(rows, "BTC-USD.CC", "15m") == [Q[1], Q[2], Q[3]]
    assert PC.consumed_series_dates(rows, "ETH-USD.CC", "15m") is None


def test_cl534_live_report_grades_a_sub_day_queue_from_the_estate_records(tmp_path):
    """End to end on a planted estate: the registry names a 15m leg, the
    consumed-bars record its dates, the trade rows its fill; the close
    instants come from `intraday_session`, their one owner."""
    import json
    t = tmp_path / "data" / "tester"
    t.mkdir(parents=True)
    reg = {"strategy_id": "S-Q", "instrument": "BTC-USD.CC", "interval": "15m"}
    (t / "registry.jsonl").write_text(json.dumps(reg) + "\n", encoding="utf-8")
    st = [qrow(Q[0], [ENTER], bars=[Q[0]]), qrow(Q[2], [], held=True, bars=[Q[1], Q[2]], trades=1)]
    (t / "t1_state.jsonl").write_text("".join(json.dumps(r) + "\n" for r in st), encoding="utf-8")
    cons = [{"series": "BTC-USD.CC|15m", "date": Q[k], "prev_date": Q[k - 1]} for k in range(1, 5)]
    (t / "consumed_bars.jsonl").write_text("".join(json.dumps(r) + "\n" for r in cons), encoding="utf-8")
    tr = {"shape": "trade", "strategy_id": "S-Q", "stage": "T1", "decision_bar": Q[0], "decided_on": Q[2]}
    (t / "telemetry.jsonl").write_text(json.dumps(tr) + "\n", encoding="utf-8")
    rep = PC.live_report(tmp_path)
    assert rep["events"] == 1 and rep["counts"][PC.FRESH_CONSUMED] == 1, rep
    (t / "telemetry.jsonl").write_text("", encoding="utf-8")
    rep = PC.live_report(tmp_path)
    assert rep["violations"] == [("S-Q", Q[0], Q[1], PC.VANISHED)], rep


@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-no-guard"], True),
    (["--plant-expire-always"], True),
    (["--plant-late"], True),
    (["--plant-early"], True),
    (["--plant-vanish"], True),
    (["--plant-blind-reader"], True),
])
def test_cl534_the_mc_gate_twin_is_green_and_every_plant_is_red(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_cl534_queued_carry.py",
         "--worlds", "120", "--seed", "534", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
