r"""`G07 CP-FEE-STATE` — the rung we KNEW then, and the window a move sits in.

The row's pin, from ledger addendum 363 step 6: *"a lookup returns the rung that
applied on its own date, not the newest."*

**THE LIVE LEDGER CANNOT EXERCISE THAT PIN, and that is why the MC gate carries
it.** Measured 2026-09-26: every measured rung in the estate's ledger has the same
`run_on`, because the fee arm only began producing rows that day (`G11`, addendum
433). So on real data `rung_as_of` returns the same row for every resolving date
and "the rung we knew then" is indistinguishable from "the newest" — a green that
means nothing. `scripts/mc_account_fee_state.py` generates ledgers with many
dates and real rung moves; these tests hold the named cases on planted ledgers
and the one property the live ledger CAN show.
"""
from __future__ import annotations

import datetime as dt
import json

import pytest

from adaptive_apex.execution import account_fee_state as afs
from adaptive_apex.execution.venue_fee_measure import (
    HEALTH_DATA_DIR, LEDGER_BASENAME,
)

V, I = "kraken", "BTC-USD"


def fee_row(run_on, taker, maker, *, tier=0.0, measured=True, **over):
    row = {"run_on": run_on, "venue": V, "instrument": I,
           "source": "TradeVolume", "measured": measured,
           "liquidity_role": "taker", "fee_bps": taker,
           "maker_fee_bps": maker, "volume_30d": 54.0,
           "volume_currency": "ZUSD", "tier_volume": tier,
           "next_fee_bps": 60.0, "next_volume": 2500.0,
           "venue_pair": "XXBTZUSD", "basis": "planted"}
    row.update(over)
    return row


@pytest.fixture()
def ledger(tmp_path):
    def write(rows):
        with open(tmp_path / LEDGER_BASENAME, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
        return str(tmp_path)
    return write


# ───────────────────────────────────────── the pin

def test_a_lookup_returns_the_rung_that_was_KNOWN_then_not_the_newest(ledger):
    """**363 step 6's pin, and the whole point of the row.**

    Kraken's own ladder: the account sat at 80/40 and later moved to 60/30. A
    decision dated in July must price at 80, not at September's 60.
    """
    root = ledger([fee_row("2026-07-01", 80.0, 40.0, tier=0.0),
                   fee_row("2026-09-01", 60.0, 30.0, tier=2500.0)])
    july = afs.rung_as_of(V, I, known_by=dt.date(2026, 7, 15), root=root)
    assert july.taker_bps == 80.0 and july.maker_bps == 40.0
    assert july.measured_on == dt.date(2026, 7, 1)
    sept = afs.rung_as_of(V, I, known_by=dt.date(2026, 9, 15), root=root)
    assert sept.taker_bps == 60.0


def test_the_boundary_date_itself_resolves_to_that_measurement(ledger):
    """`measured_on <= known_by`, inclusive: a measurement made on the day is
    knowledge available that day."""
    root = ledger([fee_row("2026-07-01", 80.0, 40.0),
                   fee_row("2026-09-01", 60.0, 30.0, tier=2500.0)])
    on = afs.rung_as_of(V, I, known_by=dt.date(2026, 9, 1), root=root)
    assert on.taker_bps == 60.0


def test_a_date_before_the_first_measurement_refuses_and_names_the_earliest(ledger):
    """**Never the newest.** Substituting it is the defect this refusal exists
    to prevent, and it is what `latest_measurements` does."""
    root = ledger([fee_row("2026-07-01", 80.0, 40.0)])
    with pytest.raises(afs.FeeRungAbsent) as exc:
        afs.rung_as_of(V, I, known_by=dt.date(2026, 6, 30), root=root)
    assert "2026-07-01" in str(exc.value)
    assert "NOT substituted" in str(exc.value)


def test_an_empty_ledger_refuses_and_points_at_the_fee_arm(ledger):
    root = ledger([])
    with pytest.raises(afs.FeeRungAbsent) as exc:
        afs.rung_as_of(V, I, known_by=dt.date(2026, 9, 26), root=root)
    assert "G11" in str(exc.value)


def test_known_by_is_required_and_there_is_no_clock_to_fall_back_on(ledger):
    root = ledger([fee_row("2026-07-01", 80.0, 40.0)])
    with pytest.raises(afs.FeeRungAbsent) as exc:
        afs.rung_as_of(V, I, known_by="2026-07-15", root=root)   # a string
    assert "no clock" in str(exc.value)


# ───────────────────────────────────────── a refusal is not a rate

def test_an_unmeasured_row_is_never_a_rung(ledger):
    """The real case from 2026-09-26: XRP-USD recorded `measured: false` with
    *"pair not in the account's fee response"*. A refusal counted as a rung
    would be a rate invented out of a failure."""
    root = ledger([
        fee_row("2026-09-26", None, None, measured=False,
                note="pair not in the account's fee response"),
        fee_row("2026-09-26", 80.0, 40.0),
    ])
    series = afs.rungs(V, I, root=root)
    assert len(series) == 1
    assert series[0].taker_bps == 80.0


def test_a_spread_row_in_the_same_ledger_is_never_a_rung(ledger):
    root = ledger([
        {"run_on": "2026-09-20", "venue": V, "instrument": I,
         "source": "public Ticker", "measured": True, "median_spread_bps": 0.01},
        fee_row("2026-09-26", 80.0, 40.0),
    ])
    assert [r.taker_bps for r in afs.rungs(V, I, root=root)] == [80.0]


def test_a_measured_row_with_no_fee_is_not_a_rung(ledger):
    root = ledger([fee_row("2026-09-26", None, 40.0)])
    assert afs.rungs(V, I, root=root) == []


def test_ledger_order_breaks_a_tie_within_one_date(ledger):
    """Append-only, so a later LINE is later knowledge. It happens for real on
    2026-09-26, where XRP-USD has a refused row and then a measured one from
    the same day, before and after the symbol-map repair."""
    root = ledger([fee_row("2026-09-26", 80.0, 40.0),
                   fee_row("2026-09-26", 60.0, 30.0, tier=2500.0)])
    got = afs.rung_as_of(V, I, known_by=dt.date(2026, 9, 26), root=root)
    assert got.taker_bps == 60.0, "the later line is later knowledge"


# ───────────────────────────────────────── the uncertainty window

def test_a_change_carries_a_WINDOW_and_its_bounds_are_measurement_dates(ledger):
    """**What the pin does not require.** A single "changed on" date would be a
    fabrication: between two measurements the move could have been any day."""
    root = ledger([fee_row("2026-07-03", 80.0, 40.0, tier=0.0),
                   fee_row("2026-07-21", 60.0, 30.0, tier=2500.0)])
    ch = afs.changes(V, I, root=root)
    assert len(ch) == 1
    assert ch[0].earliest_possible == dt.date(2026, 7, 3)    # exclusive
    assert ch[0].latest_possible == dt.date(2026, 7, 21)     # inclusive
    assert ch[0].uncertainty_days == 18
    assert "18 days of uncertainty" in ch[0].summary()
    assert "not an interpolation" in ch[0].summary()


def test_a_drifting_30_day_volume_is_not_a_rung_change(ledger):
    """The volume moves every day without the rung moving; a change is a change
    in the RATES and the rung's own threshold."""
    root = ledger([fee_row("2026-07-01", 80.0, 40.0, volume_30d=10.0),
                   fee_row("2026-07-08", 80.0, 40.0, volume_30d=900.0),
                   fee_row("2026-07-15", 80.0, 40.0, volume_30d=2400.0)])
    assert afs.changes(V, I, root=root) == []


def test_a_rung_can_move_BACKWARDS_and_that_is_still_a_change(ledger):
    """A 30-day volume window rolls off, so the ladder is not a ratchet."""
    root = ledger([fee_row("2026-07-01", 60.0, 30.0, tier=2500.0),
                   fee_row("2026-08-01", 80.0, 40.0, tier=0.0)])
    ch = afs.changes(V, I, root=root)
    assert len(ch) == 1 and ch[0].after.taker_bps == 80.0


# ───────────────────────────────────────── the state view

def test_state_as_of_shows_every_pair_including_the_refused_ones(ledger):
    """A pair silently missing from a report reads as a pair with no cost."""
    root = ledger([fee_row("2026-09-01", 80.0, 40.0),
                   fee_row("2026-09-20", 80.0, 40.0, instrument="XRP-USD")])
    state = afs.state_as_of(known_by=dt.date(2026, 9, 10), root=root)
    assert isinstance(state[(V, "BTC-USD")], afs.FeeRung)
    assert isinstance(state[(V, "XRP-USD")], str), "a reason, not an omission"
    assert "on or before" in state[(V, "XRP-USD")]


def test_nothing_here_writes_to_the_ledger():
    """A READ-BACK, not a second store. A new `account_fee_state.jsonl` beside
    the measurements ledger would be two stores for one fact, which is R-002."""
    import inspect
    src = inspect.getsource(afs)
    for forbidden in ('"w"', "'w'", '"a"', "'a'", "append_rows", "os.makedirs"):
        assert forbidden not in src, f"{forbidden} appears — this module writes"


# ───────────────────────────────────────── the live ledger, and its limit

def test_the_live_ledger_has_a_measured_rung_and_it_is_the_registered_rate():
    """The one thing real data CAN show: the rung resolves and matches the
    registry. Skipped by absence so a fresh checkout is not a failure."""
    try:
        series = afs.rungs("kraken", "BTC-USD", root=HEALTH_DATA_DIR)
    except FileNotFoundError:                                # pragma: no cover
        pytest.skip("no measurements ledger on this machine")
    if not series:
        pytest.skip("no measured rung yet; the fee arm may not have run here")
    newest = series[-1]
    assert newest.taker_bps == 80.0, (
        "the registered Kraken commission is 80 bps/side; a divergence here is "
        "the COST DRIFT line's business, not this test's")
    assert newest.maker_bps == 40.0


def test_the_live_ledger_now_spans_two_dates_and_the_read_is_dated_on_real_data():
    """**RETIRED AND REPLACED 2026-09-28, exactly as the old test instructed.**

    What stood here was `test_the_live_ledger_cannot_exercise_the_pin_and_this_
    records_why`, a stated limitation: every measured rung shared one `run_on`, so
    no dated lookup could tell "known then" from "newest", and the pin could only
    be exercised on a fixture. Its own docstring said *"When the fee arm has run on
    two different days this test starts failing — and the right response is to
    RETIRE it and add a real dated case, not to loosen it."*

    The fee arm has now run on more than one day, so it failed as designed and this
    is the real dated case. **It is strictly stronger than what it replaces:** the
    old test asserted a limitation, this asserts the BEHAVIOUR on the live ledger.

    Found by the pre-`G25` full-suite run rather than by anyone watching the
    ledger — which is the argument for writing the retirement condition into the
    test in the first place.
    """
    try:
        series = afs.rungs("kraken", "BTC-USD", root=HEALTH_DATA_DIR)
    except FileNotFoundError:                                # pragma: no cover
        pytest.skip("no measurements ledger on this machine")
    if len({r.measured_on for r in series}) < 2:              # pragma: no cover
        pytest.skip("the live ledger has not yet spanned two measurement dates")

    dates = sorted({r.measured_on for r in series})
    earliest, latest = dates[0], dates[-1]
    assert earliest < latest

    # THE PIN, on real data: a lookup returns the rung that applied on its own
    # date, not the newest one.
    for d in dates:
        got = afs.rung_as_of("kraken", "BTC-USD", known_by=d,
                             root=HEALTH_DATA_DIR)
        assert got.measured_on <= d, (d, got.measured_on)
        assert got.measured_on == max(x for x in dates if x <= d)

    # A date between two measurements reads the EARLIER one, never the later.
    import datetime as _dt
    mid = earliest + _dt.timedelta(days=1)
    if mid < latest:                                         # pragma: no branch
        got = afs.rung_as_of("kraken", "BTC-USD", known_by=mid,
                             root=HEALTH_DATA_DIR)
        assert got.measured_on <= mid < latest, (
            "a lookup dated between two measurements must not see the later one — "
            "that substitution is the whole defect G07 closes")

    # And a date before the first measurement REFUSES rather than substituting.
    with pytest.raises(afs.FeeRungAbsent) as exc:
        afs.rung_as_of("kraken", "BTC-USD",
                       known_by=earliest - _dt.timedelta(days=1),
                       root=HEALTH_DATA_DIR)
    assert "NOT substituted" in str(exc.value)


# ───────────────────────────────────────── the defect this works around

def test_latest_measurements_still_returns_the_newest_which_is_why_this_exists(
        ledger):
    """`latest_measurements`' own docstring: *"The newest measured row ... Older
    rows are history."* Asserted so the contrast is explicit and so a change to
    that function is noticed here."""
    from adaptive_apex.execution import venue_fee_measure as vf
    root = ledger([fee_row("2026-07-01", 80.0, 40.0),
                   fee_row("2026-09-01", 60.0, 30.0, tier=2500.0)])
    rows = [r for r in vf.latest_measurements(root) if r.get("fee_bps")]
    assert len(rows) == 1 and rows[0]["fee_bps"] == 60.0
    july = afs.rung_as_of(V, I, known_by=dt.date(2026, 7, 15), root=root)
    assert july.taker_bps == 80.0, "the two readings must differ; that is the row"


# ───────────────────────────────────────── the gate's plants

@pytest.mark.parametrize("flags,expect_red", [
    ([], False),
    (["--plant-return-newest"], True),
    (["--plant-include-unmeasured"], True),
    (["--plant-point-change-date"], True),
])
def test_the_mc_gate_plants_fire(flags, expect_red):
    import subprocess
    import sys
    out = subprocess.run(
        [sys.executable, "scripts/mc_account_fee_state.py",
         "--worlds", "150", "--seed", "20260926", *flags],
        capture_output=True, text=True)
    assert (out.returncode != 0) is expect_red, out.stdout[-900:]
