"""F14 / CL-518: a coarser bar is cut by the clock, never by position."""
import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import g4_clock as GC
from adaptive_apex.research import intraday_session as IS
from adaptive_apex.series import clock_bars as CB
from scripts import mc_cl518_clock_bars as G


def _hours(day, hours, start=100.0):
    return [(f"{day} {h:02d}:00", start + h) for h in hours]


def test_a_gap_does_not_move_the_phase():
    """Positional: a missing 10:00 shifts every later bar of the day. The cut does not move."""
    day = "2026-03-02"
    rows = _hours(day, [9, 11, 12, 13, 14, 15, 16])
    c = G._FakeClock()
    got = [s[11:16] for s, _ in CB.cut(rows, span_minutes=240, step_minutes=60, clock=c).bars]
    assert got == ["12:00", "16:00"]
    assert [s[11:16] for s, _ in G.positional(rows, 4)] == ["13:00"]


def test_a_slot_still_open_is_no_bar():
    rows = _hours("2026-03-02", [9, 10, 11])
    rep = CB.cut(rows, span_minutes=240, step_minutes=60, clock=G._FakeClock())
    assert rep.bars == () and rep.open_tail == 3


def test_a_later_bar_closes_a_short_slot():
    rows = _hours("2026-03-02", [9, 10]) + _hours("2026-03-03", [9])
    rep = CB.cut(rows, span_minutes=240, step_minutes=60, clock=G._FakeClock())
    assert [s for s, _ in rep.bars] == ["2026-03-02 10:00"]


def test_a_bar_outside_the_session_belongs_to_no_slot_and_is_counted():
    rows = _hours("2026-03-02", [7, 8, 9, 10, 11, 12])
    rep = CB.cut(rows, span_minutes=240, step_minutes=60, clock=G._FakeClock())
    assert rep.outside_session == 2 and [s[11:16] for s, _ in rep.bars] == ["12:00"]


def test_a_venue_with_no_clock_takes_the_utc_day():
    rows = _hours("2026-03-02", range(24))
    got = CB.cut(rows, span_minutes=480, step_minutes=60, clock=None).bars
    assert [s[11:16] for s, _ in got] == ["07:00", "15:00", "23:00"]


def test_crypto_lands_on_the_venue_s_own_native_boundaries():
    rows = [(f"2026-03-02 {h:02d}:00", 1.0 + h) for h in range(24)]
    got = CB.cut_for("BTC-USD.CC", rows, span_minutes=240, step_minutes=60)
    assert [s[11:16] for s, _ in got] == ["03:00", "07:00", "11:00", "15:00", "19:00", "23:00"]


def test_us_equity_is_anchored_on_the_session_across_a_clock_change():
    """EST and EDT: the same slots of the session, an hour apart in UTC."""
    winter = [(f"2026-03-02 {h:02d}:30", 1.0) for h in range(14, 21)]
    summer = [(f"2026-03-16 {h:02d}:30", 1.0) for h in range(13, 20)]
    a = CB.cut_for("SPY.US", winter + [("2026-03-03 14:30", 1.0)], span_minutes=240, step_minutes=60)
    b = CB.cut_for("SPY.US", summer + [("2026-03-17 13:30", 1.0)], span_minutes=240, step_minutes=60)
    off = lambda rows, h: [int(s[11:13]) - h for s, _ in rows]
    assert off(a, 14) == off(b, 13)


@pytest.mark.parametrize("span,step", [(60, 60), (50, 15), (30, 60)])
def test_a_span_that_is_no_multiple_is_refused(span, step):
    with pytest.raises(CB.ClockBarsMisuse):
        CB.cut([], span_minutes=span, step_minutes=step)


def test_the_close_after_stamp_stays_true_of_every_cut_bar():
    """A 4h bar's stamp is its last hour's start, so it closes one hour after it, a short slot too."""
    assert IS.CLOSE_AFTER_STAMP["binance"]["4h"].total_seconds() == 3600
    assert IS.CLOSE_AFTER_STAMP["eodhd"]["15m"].total_seconds() == 300


def test_the_block_split_still_finds_every_hour():
    rows = _hours("2026-03-02", range(9, 17)) + _hours("2026-03-03", range(9, 17), start=120.0)
    bars = list(CB.cut(rows, span_minutes=240, step_minutes=60, clock=G._FakeClock()).bars)
    import math
    keep = {bars[i][0]: math.log(bars[i][1] / bars[i - 1][1]) for i in range(1, len(bars))}
    got = GC.disaggregate_blocks(bars, rows, {i: 1 for i in range(len(bars))}, 0.0, keep)
    assert got.returns is not None


def test_the_door_cuts_4h_by_the_clock(monkeypatch):
    rows = _hours("2026-03-02", range(24))
    monkeypatch.setattr(md, "_eodhd_intraday", lambda *a, **k: rows if a[1] == "1h" else None)
    got = md._clock_cut_hours("XYZ.NOCLOCK", rows, "4h")
    assert [s[11:16] for s, _ in got] == ["03:00", "07:00", "11:00", "15:00", "19:00", "23:00"]


def test_the_gate_reads_green_and_its_plants_red(monkeypatch):
    monkeypatch.setattr(G, "N_WORLDS", 6)
    monkeypatch.setattr(G, "selection", lambda: {"read": False})
    assert all(G.run([518])["invariants"].values())
    for plant, inv in G.TARGET.items():
        assert not G.run([518], plant)["invariants"][inv], plant
