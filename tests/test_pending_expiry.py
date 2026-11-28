r"""`G14 CP-PENDING-EXPIRY` — a decision one bar old is a decision; older is not.

The row's pin: *"expiry after ONE BAR OF ITS OWN INTERVAL, counted in BARS not
days, asserted by an intraday case a day-based rule would wrongly admit."*

**THE RECORD'S REASON FOR CALLING THIS LATENT IS WRONG, measured 2026-09-26.**
The dispositions table says *"Latent: longest observed gap is one day."* Measured
over `data/tester/t1_state.jsonl`: day-gaps between successive processed dates run
**1 (x86), 2 (x8), 3 (x7) and 9 (x3)**, and `pending="enter"` appears 220 times.
No pending decision has yet survived a gap — so the defect IS latent — but **by
coincidence rather than because gaps are short.** The two have simply not
coincided. That makes the guard more urgent than the record implies, not less.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import pytest

from adaptive_apex.testing import t1_paper as tp

#: A rule that is always long, so a decision is pending at every bar and the
#: expiry is the only thing that can stop a fill.
FAMILY = "buy_and_hold"


def series(dates, price=100.0):
    return [(d, price * (1 + i * 0.01)) for i, d in enumerate(dates)]


def daily(n, start="2026-01-01"):
    d0 = dt.date.fromisoformat(start)
    return [(d0 + dt.timedelta(days=i)).isoformat() for i in range(n)]


def eight_hourly(n, start="2026-01-01T00:00:00"):
    t0 = dt.datetime.fromisoformat(start)
    return [(t0 + dt.timedelta(hours=8 * i)).isoformat() for i in range(n)]


def step(tmp, dates, *, start_after, prices=None):
    return tp.step_paper(
        str(tmp / "state.jsonl"), str(tmp / "telemetry.jsonl"),
        strategy_id="S-EXPIRY", family=FAMILY, instrument="BTC-USD",
        params={}, series=prices or series(dates), cost_side=80.0 / 1e4,
        start_after=start_after)


# ───────────────────────────────── a fresh decision still fills

def test_a_pending_decision_executes_on_the_very_next_bar(tmp_path):
    ds = daily(4)
    first = step(tmp_path, ds[:2], start_after=ds[0])
    assert first["pending"] == "enter", "the rule wants in"
    assert first["trades_this_step"] == 0, "nothing fills on the decision bar"

    second = step(tmp_path, ds[:3], start_after=ds[0])
    assert second["trades_this_step"] == 1, "the next bar fills it"
    assert "pending_expired" not in second


def test_a_weekend_shaped_gap_in_the_SERIES_is_still_one_bar(tmp_path):
    """**The pin's first clause.** A daily equity series has no Saturday bar, so
    Monday IS the next bar. A calendar rule would drop this fill; a bar rule
    keeps it."""
    ds = ["2026-01-02", "2026-01-05", "2026-01-06"]        # Fri, Mon, Tue
    first = step(tmp_path, ds[:2], start_after=ds[0])
    assert first["pending"] == "enter"
    second = step(tmp_path, ds, start_after=ds[0])
    assert second["trades_this_step"] == 1, (
        "Monday is the next BAR after Friday even though it is three days later")
    assert "pending_expired" not in second


# ───────────────────────────────── a stale decision is dropped

def test_a_rolling_window_that_drops_the_decision_bar_expires_it(tmp_path):
    """**The pin's second clause, constructed the way it actually occurs.**

    The runner fetches a ROLLING WINDOW. After a long pause the window returns
    bars that begin AFTER the decision, so `last` is not in the series at all
    and adjacency cannot be established. The order is dropped rather than filled
    at whatever price happened to arrive.
    """
    ds = daily(10)
    first = step(tmp_path, ds[:2], start_after=ds[0])
    assert first["pending"] == "enter"

    # the window has rolled past ds[1]: it now starts at ds[4]
    resumed = tp.step_paper(
        str(tmp_path / "state.jsonl"), str(tmp_path / "telemetry.jsonl"),
        strategy_id="S-EXPIRY", family=FAMILY, instrument="BTC-USD",
        params={}, series=series(ds[4:8]), cost_side=80.0 / 1e4,
        start_after=ds[0])
    # **THE OBSERVABLE IS "NO FILL ON THAT BAR", NOT "NO FILL AT ALL", and the
    # first draft of this test asserted the wrong one.** The guard drops the
    # stale order and the engine then makes a FRESH decision at the resumed bar,
    # which fills one bar later — correctly. A test asserting zero trades would
    # have been asserting that the engine stops working, and the pressure would
    # have been to weaken the guard.
    exp = resumed["pending_expired"]
    assert exp["pending"] == "enter"
    assert exp["decided_after"] == ds[1]
    assert exp["would_execute_on"] == ds[4]
    assert exp["last_in_series"] is False
    assert "DROPPED" in exp["reason"]
    assert not any(t["date"] == ds[4] for t in resumed["trades"]), (
        "the stale order must not fill on the bar it would have filled on")
    assert [t["date"] for t in resumed["trades"]] == [ds[5]], (
        "and a FRESH decision at the resumed bar fills one bar later")


def test_a_series_that_is_ITSELF_missing_bars_is_NOT_caught_and_that_is_stated(
        tmp_path):
    """**THE HONEST LIMIT, pinned so nobody mistakes this guard for complete.**

    If the series simply omits the bar after the decision, the two remaining
    dates LOOK adjacent and nothing here can tell a market holiday from an
    absent bar. Detecting that needs the venue's own calendar and belongs to the
    data-quality chain, which already owns it: `HC-DQ-3` grades freshness on the
    last bar against the venue's own calendar.

    A wall-clock rule would "fix" this and wrongly drop every Monday fill of
    every daily equity strategy, which is why it was not used.
    """
    ds = daily(6)
    step(tmp_path, ds[:2], start_after=ds[0])
    resumed = tp.step_paper(
        str(tmp_path / "state.jsonl"), str(tmp_path / "telemetry.jsonl"),
        strategy_id="S-EXPIRY", family=FAMILY, instrument="BTC-USD",
        params={}, series=series([ds[0], ds[1], ds[3], ds[4]]),
        cost_side=80.0 / 1e4, start_after=ds[0])
    assert "pending_expired" not in resumed, (
        "if this starts passing, the guard grew a calendar and this test should "
        "be retired deliberately")
    assert resumed["trades_this_step"] == 1


def test_the_expiry_is_recorded_in_the_state_not_merely_returned(tmp_path):
    """A dropped order is a decision the engine declined to act on. Silent is
    not an option."""
    ds = daily(10)
    step(tmp_path, ds[:2], start_after=ds[0])
    tp.step_paper(
        str(tmp_path / "state.jsonl"), str(tmp_path / "telemetry.jsonl"),
        strategy_id="S-EXPIRY", family=FAMILY, instrument="BTC-USD",
        params={}, series=series(ds[4:8]),
        cost_side=80.0 / 1e4, start_after=ds[0])
    rows = [json.loads(l) for l
            in (tmp_path / "state.jsonl").read_text(encoding="utf-8").splitlines()
            if l.strip()]
    assert "pending_expired" in rows[-1]
    assert "pending_expired" not in rows[0], "only the row that expired one"


# ───────────────────────────────── BARS, not days

def test_an_intraday_gap_a_DAY_BASED_rule_would_wrongly_admit(tmp_path):
    """**The pin's third clause, and the whole reason the count is in bars.**

    An 8-hour strategy resuming one calendar DAY later has skipped THREE bars.
    A rule reading "within one day" would fill that order; a rule reading "the
    next bar of the series" drops it.
    """
    ts = eight_hourly(8)                       # 00:00, 08:00, 16:00, 00:00...
    first = step(tmp_path, ts[:2], start_after=ts[0])
    assert first["pending"] == "enter"

    # ts[4] is exactly 24 hours after ts[1] — one DAY, but THREE bars
    assert (dt.datetime.fromisoformat(ts[4])
            - dt.datetime.fromisoformat(ts[1])) == dt.timedelta(days=1)
    resumed = tp.step_paper(
        str(tmp_path / "state.jsonl"), str(tmp_path / "telemetry.jsonl"),
        strategy_id="S-EXPIRY", family=FAMILY, instrument="BTC-USD",
        params={}, series=series(ts[4:7]), cost_side=80.0 / 1e4,
        start_after=ts[0])
    assert not any(t["date"] == ts[4] for t in resumed["trades"]), (
        "a day-based rule would have filled this; three bars is not one")
    assert resumed["pending_expired"]["would_execute_on"] == ts[4]
    assert resumed["pending_expired"]["last_in_series"] is False


def test_the_engine_takes_no_interval_parameter_and_does_not_need_one():
    """The series defines what a bar is. An interval argument would be a second
    statement of the same fact, free to disagree with the data."""
    import inspect
    sig = inspect.signature(tp.step_paper)
    assert "interval" not in sig.parameters


# ───────────────────────────────── adjacency within one call is untouched

def test_many_bars_in_one_call_all_fill_as_before(tmp_path):
    """Within a single call `pending` is set at bar i-1 and executed at bar i, so
    adjacency holds by construction and the guard must not interfere."""
    ds = daily(8)
    out = step(tmp_path, ds, start_after=ds[0])
    assert out["trades_this_step"] == 1, "buy_and_hold enters once"
    assert "pending_expired" not in out
    assert out["held"] is True


def test_a_resumption_with_no_pending_decision_is_not_an_expiry(tmp_path):
    ds = daily(5)
    first = step(tmp_path, ds, start_after=ds[0])
    assert first["pending"] is None, "already held, nothing pending"
    second = step(tmp_path, ds + daily(2, "2026-02-01"), start_after=ds[0])
    assert "pending_expired" not in second


# ───────────────────────────────── the record's own reason was wrong

def test_every_carried_decision_in_the_live_state_was_handled_by_the_guards_own_rule():
    """**The live check, CL-412 (F106, 2026-10-27).** This replaces a tripwire,
    `test_gaps_longer_than_one_day_exist_although_none_has_carried_a_decision`,
    that asserted no pending decision had ever sat before a gap of more than a
    day between STATE rows. It fired on S-BG-7669 (an `exit` decided after
    2026-10-14, next row 2026-10-19) and, the ledger being append-only, could
    never pass again. Its docstring read the failure as "the guard above is
    what stopped it". Measured against the cached series, both were wrong:
    the next row processed 2026-10-15 first, which IS the bar after 10-14, so
    the decision was fresh, filled once, and the guard rightly did not fire.
    The gap was between tester cycles, the guard's own documented non-cause.

    It now asks the question the tripwire was for, of EVERY carried decision:
    did the guard's decision match its own rule on the series? A missed stale
    order, a wrongly dropped fresh one and a decision that vanished are each a
    failure; a carry across a long cycle gap is not. The reader is
    `adaptive_apex/testing/pending_carry.py`; its gate is
    `scripts/mc_cl412_carried_decisions.py`."""
    from adaptive_apex.testing import pending_carry as PC
    rep = PC.live_report(pathlib.Path(__file__).resolve().parents[1])
    if rep is None:
        pytest.skip("no t1 state on this machine")
    assert rep["events"] == sum(rep["counts"].values()), rep
    assert not rep["violations"], rep["violations"]
    # an unreadable series is said, never passed: it may not hide a violation
    assert rep["counts"][PC.UNVERIFIABLE] == 0, rep


@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-no-expiry"], True),
    (["--plant-expire-always"], True),
    (["--plant-wall-clock"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    """`--plant-wall-clock` is the plausible WRONG fix — "expire if more than one
    interval of wall-clock has passed" — and it breaks 18 weekend fills of the
    300-world run. That is why the rule is stated in bars of the series and not
    in days."""
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_pending_expiry.py",
         "--worlds", "150", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
