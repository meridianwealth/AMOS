"""CL-517 (F131): the first sub-day family, its session clock, its minute-priced
fill, its ruled venue scope (R-CL517-1), the declared delay bound (R-CL517-2)
and the T2 wait. The Monte Carlo gate is `scripts/mc_cl517_intraday_family.py`;
these pin the mechanism's pieces one by one."""

from __future__ import annotations

import datetime as dt

import pytest

import scripts.run_specifications as rs
from adaptive_apex.research import family_scope as fs
from adaptive_apex.research import fill_convention as fc
from adaptive_apex.research import intraday_scope as isc
from adaptive_apex.research import intraday_session as isn

UTC = dt.timezone.utc
NEW = "intraday_momentum"


def _t(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


# ---------------------------------------------------------------- the clock
def test_close_instants_follow_each_vendors_stamp():
    # EODHD's 15m is every third 5m bar, stamped with that 5m bar's START
    assert isn.close_instant("EURUSD.FOREX", "15m", "2026-10-05 07:10") == _t("2026-10-05 07:15")
    # Binance's stamp is the kline's open
    assert isn.close_instant("BTC-USD.CC", "15m", "2026-10-05 07:00") == _t("2026-10-05 07:15")
    # 4h / 8h are positional cuts of 1h: one hour after the stamp, not four
    assert isn.close_instant("EURUSD.FOREX", "4h", "2026-10-05 07:00") == _t("2026-10-05 08:00")
    assert isn.close_instant("BTC-USD.CC", "8h", "2026-10-05 07:00") == _t("2026-10-05 08:00")


def test_a_session_bar_closes_no_later_than_its_session():
    clock = isn.SessionClock("SPY.US")
    # 2026-11-02 is after the US DST change: 09:30-16:00 NY = 14:30-21:00 UTC
    assert isn.close_instant("SPY.US", "1h", "2026-11-02 20:30", clock) == _t("2026-11-02 21:00")


def test_session_bounds_carry_dst_half_days_and_holidays():
    clock = isn.SessionClock("SPY.US")
    o, c = clock.bounds(dt.date(2026, 7, 1))
    assert (o, c) == (_t("2026-07-01 13:30"), _t("2026-07-01 20:00"))
    o, c = clock.bounds(dt.date(2026, 11, 27))            # a half day
    assert c == _t("2026-11-27 18:00")
    assert clock.bounds(dt.date(2026, 12, 25)) is None    # a holiday
    assert clock.bounds(dt.date(2026, 10, 31)) is None    # a Saturday


def test_fx_and_crypto_days_are_the_estates_ruled_ones():
    fx = isn.SessionClock("EURUSD.FOREX")
    assert fx.bounds(dt.date(2026, 10, 31)) is None       # Saturday: no FX day
    o, c = fx.bounds(dt.date(2026, 11, 3))
    assert c == _t("2026-11-03 22:00")                    # 17:00 New York, winter
    cc = isn.SessionClock("BTC-USD.CC")
    assert cc.bounds(dt.date(2026, 11, 3)) == (_t("2026-11-03 00:00"), _t("2026-11-04 00:00"))
    # ~~assert isn.SessionClock("005930.KO").kind is None~~ (struck 2026-11-19, session A1:
    # the pin encoded "Korea has no calendar", which Hussain's CL-62 ruling (a), ledger note
    # fe8a297e, changed on purpose: KRX is a session calendar since acc626a2.) The intent kept:
    # a ruled venue has the session kind, and a suffix with no ruled calendar still has none.
    assert isn.SessionClock("005930.KO").kind == "session"
    assert isn.SessionClock("NESN.SW").kind is None


def _clock_series(day: dt.date, n_days: int, px=100.0, up=True):
    """Clock-aligned SPY 15m bars (EODHD stamps: close - 5 minutes)."""
    out, d = [], day
    clock = isn.SessionClock("SPY.US")
    while len(out) < 26 * n_days:
        b = clock.bounds(d)
        if b:
            t = b[0] + dt.timedelta(minutes=15)
            while t <= b[1]:
                px *= 1.001 if up else 0.999
                out.append(((t - dt.timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M"), px))
                t += dt.timedelta(minutes=15)
        d += dt.timedelta(days=1)
    return out


def test_the_entry_decision_is_the_bar_closing_half_an_hour_before_the_close():
    s = _clock_series(dt.date(2026, 10, 5), 3)
    roles = isn.decision_roles("SPY.US", "15m", [x for x, _ in s], open_min=30, hold_min=30)
    entries = sorted(roles.entries)
    assert len(entries) == 3
    ny = [roles.close_at[e].astimezone(dt.timezone(dt.timedelta(hours=-4))) for e in entries]
    assert all((t.hour, t.minute) == (15, 30) for t in ny)
    assert roles.entries[entries[0]].held                  # day one has no previous close
    assert not roles.entries[entries[1]].held


def test_a_hold_shorter_than_two_bars_is_refused():
    with pytest.raises(isn.IntradaySessionMisuse):
        isn.decision_roles("SPY.US", "1h", ["2026-10-05 13:30"], open_min=30, hold_min=30)


def test_a_continuous_hold_runs_to_the_days_last_bar_a_session_hold_stops_one_short():
    cc = [((_t("2026-10-05 00:00") + dt.timedelta(minutes=15 * k)).strftime("%Y-%m-%d %H:%M"), 1.0)
          for k in range(96 * 2)]
    r = isn.decision_roles("BTC-USD.CC", "15m", [x for x, _ in cc], open_min=30, hold_min=60)
    e = max(r.entries)
    held = sorted(i for i, v in r.role.items() if v == isn.HOLD and i > e)
    # entry closes 23:00; the hold runs through the bar closing 23:45
    assert r.close_at[held[-1]] == _t("2026-10-06 23:45")
    s = _clock_series(dt.date(2026, 10, 5), 2)
    r2 = isn.decision_roles("SPY.US", "15m", [x for x, _ in s], open_min=30, hold_min=60)
    e2 = max(r2.entries)
    held2 = sorted(i for i, v in r2.role.items() if v == isn.HOLD and i > e2)
    assert r2.close_at[held2[-1]].astimezone(dt.timezone(dt.timedelta(hours=-4))).strftime("%H:%M") == "15:30"


# ---------------------------------------------------------------- the rule
def test_the_rule_holds_flat_without_its_cell():
    s = _clock_series(dt.date(2026, 10, 5), 12)
    assert all(rs.r_intraday_momentum(s, i, dict(rs.GRIDS[NEW][1]), 1) == 0
               for i in range(len(s) - 30, len(s)))


def test_long_after_a_rising_first_half_hour_flat_after_a_falling_one():
    p = {**rs.GRIDS[NEW][1], "symbol": "SPY.US", "interval": "15m"}
    for up, want in ((True, 1), (False, 0)):
        s = _clock_series(dt.date(2026, 9, 1), 15, up=up)
        roles = isn.roles_for("SPY.US", "15m", s, open_min=30, hold_min=30)
        e = max(roles.entries)
        assert rs.r_intraday_momentum(s, e, p, 0) == want
        assert rs.r_intraday_momentum(s, e + 1, p, want) == 0   # flat after the hold


def test_the_grid_is_the_published_pair_and_the_family_is_registered():
    grid, cand = rs.GRIDS[NEW]
    assert cand == {"open_min": 30, "hold_min": 30, "confirm": 0}
    assert {g["confirm"] for g in grid} == {0, 1} and len(grid) == 2
    import scripts.loop_background as lb
    from adaptive_apex.research import family_mechanism as fm
    from adaptive_apex.research import shape_family_map as sfm
    assert ("intraday_momentum", NEW) in lb.EFFECTS
    assert NEW in lb.TURNOVER and NEW in lb.KU_HYPS and NEW in lb.E_FIELDS
    assert fm.mechanism_of(NEW) == ("time_series", fm.MECHANISM_VERSION)  # read from the owner since mech-v7
    assert sfm.FAMILY_SHAPE[NEW] == "trend" and sfm.FAMILY_THEME[NEW] == "momentum"
    assert NEW in sfm.PROVISIONAL_SHAPES


def test_the_theme_plan_admits_it_by_a_dated_ruling_and_keeps_the_cap():
    from adaptive_apex.research import theme_variants as tv
    plan = tv.load(".")
    v = plan.allowed(NEW)
    assert v.allowed and v.admission is not None and "R-CL517-3" in v.admission.ruling
    assert plan.cap == 8


# ---------------------------------------------------------------- the scope (R-CL517-1)
@pytest.mark.parametrize("sym,iv,applies,why", [
    ("EURUSD.FOREX", "15m", True, "admitted"),
    ("CHFZAR.FOREX", "15m", True, "admitted"),
    ("SPY.US", "15m", False, "WAITING ON A MEASURED SPREAD"),
    ("XAUUSD.FOREX", "15m", False, "declared, not admitted"),
    ("BTC-USD.CC", "15m", False, "no venue class"),
    ("EURUSD.FOREX", "1h", False, "cannot carry"),
])
def test_the_scope_is_the_ruling(sym, iv, applies, why):
    sc = fs.ScopeContext(root=".", pass_equities=(), aux={}, vix={}).decide(NEW, sym, iv, "2026-11-03")
    assert sc.applies is applies and why in sc.reason
    if applies:
        assert sc.params == {"symbol": sym, "interval": iv}


def test_the_scope_file_refuses_an_undated_entry():
    with pytest.raises(isc.IntradayScopeMisuse):
        isc._parse({"classes": [{"class": "fx", "match": {"suffix": ".FOREX"},
                                 "state": "admitted", "basis": "x"}]})


def test_the_look_order_puts_measured_edge_first_and_unmeasured_last():
    scope = isc.load(".")

    def _row(sym, sr):
        return {"instrument": sym, "performance": {"holdout": {"sharpe_annualised": sr}}}
    cost = {"EURUSD.FOREX": 12.0, "CHFSGD.FOREX": 19.0, "CHFZAR.FOREX": 12.0,
            "SPY.US": 11.0, "AMD.US": 14.0}
    o = isc.look_order(scope, [_row("EURUSD.FOREX", -0.5), _row("SPY.US", 0.2)],
                       as_of="2026-11-03", cost_of=lambda s, _d: cost.get(s))
    assert [r.name for r in o] == ["us_equity", "fx"] and all(r.measured for r in o)
    o2 = isc.look_order(scope, [_row("EURUSD.FOREX", 0.1)], as_of="2026-11-03",
                        cost_of=lambda s, _d: cost.get(s))
    assert [(r.name, r.measured) for r in o2] == [("fx", True), ("us_equity", False)]
    assert not isc.opened("us_equity", o2, {})[0]
    assert isc.opened("us_equity", o2, {"fx": 1})[0]


# ---------------------------------------------------------------- the fill
def test_a_session_intraday_bar_is_priced_inside_its_session_and_falls_back_at_the_boundary():
    s = _clock_series(dt.date(2026, 10, 5), 2)
    clock = isn.SessionClock("SPY.US")
    close_utc = {d: isn.close_instant("SPY.US", "15m", d, clock) for d, _ in s}
    day = {d: clock.day_of(t) for d, t in close_utc.items()}
    fine = sorted((t + dt.timedelta(minutes=k), 100.0) for t in close_utc.values() for k in range(0, 15))
    # F153 / CL-541: the minute AT each bar's close is the anchor a fine fill
    # is carried from, and a real minute store keys every minute by its close
    plan = fc.plan_fills(s, venue_class=fc.SESSION, interval="15m", close_utc=close_utc,
                         fine=fine, latency_s=60.0, session_day=day)
    assert plan.target == fc.CLOSE_PLUS_LATENCY
    assert plan.n_fallback == 1 and fc.SESSION_BOUNDARY in plan.reasons
    plan_b = fc.plan_fills(s, venue_class=fc.SESSION, interval="15m", close_utc=close_utc,
                           fine=fine, latency_s=60.0, session_day=day, bounded=True)
    assert plan_b.target == fc.CLOSE_PLUS_BOUND


def test_the_declared_bound_is_at_least_the_live_poll_and_one_word_reverts_it(monkeypatch):
    for b in fc.DELAY_BOUNDS.values():
        assert b.seconds >= 3600.0 and b.basis and b.dated
    assert fc.declared_latency_s("ibkr", "1d")[0] is None
    assert fc.declared_latency_s("ibkr", "4h")[0] == 3660.0
    assert fc.declared_latency_s("nowhere", "4h")[0] is None
    monkeypatch.setattr(fc, "DELAY_BOUND_POLICY", "next_close")
    assert fc.declared_latency_s("ibkr", "4h")[0] is None
    monkeypatch.setattr(fc, "DELAY_BOUND_POLICY", "maybe")
    with pytest.raises(fc.FillConventionUndefined):
        fc.declared_latency_s("ibkr", "4h")


def _bound_row(executable=5):
    return {"strategy_id": "S-X", "instrument": "EURUSD.FOREX", "interval": "4h",
            "fill_convention": {"plan": {"target": fc.CLOSE_PLUS_BOUND,
                                         "bars_executable": executable,
                                         "latency_basis": "A PRIORI BOUND"}}}


def test_a_bound_priced_verdict_waits_on_a_measured_delay_then_owes_a_rerun():
    measured = {"as_of": "2026-12-01", "summaries": {
        "ibkr/ENTRY": {"p90_upper_s": 30.0}, "ibkr/EXIT": {"p90_upper_s": 40.0}}}
    assert fc.delay_wait_reason(_bound_row(), None).startswith("WAITS ON A MEASURED DELAY")
    assert fc.delay_wait_reason(_bound_row(), measured) is None
    assert fc.delay_wait_reason(_bound_row(executable=0), None) is None
    due = fc.bound_rejudges_due([_bound_row(), _bound_row(0)], measured)
    assert [d["strategy_id"] for d in due] == ["S-X"] and due[0]["measured_latency_s"] == 40.0


def test_the_t2_gate_refuses_while_the_delay_is_unmeasured():
    from adaptive_apex.testing.promotion_judge import t2_promotion_gate
    kw = dict(parity_streak_unbroken=True, paper_trade_count=40,
              expected_trade_range=(1, 10 ** 6), paper_shortfall_mean_bps=1.0,
              cost_dial_bps=50.0, pooled_shortfalls_bps=[1.0] * 40)
    held = t2_promotion_gate(**kw, measured_delay_absent_reason="WAITS ON A MEASURED DELAY: x")
    assert not held.passed and "WAITS ON A MEASURED DELAY" in held.reason
    assert held.conditions["f_measured_delay_if_bound"] is False
    assert t2_promotion_gate(**kw).conditions["f_measured_delay_if_bound"] is True


def test_the_loops_4h_close_instant_is_one_hour_after_its_stamp():
    import scripts.loop_background as lb
    cu, day = lb._intraday_close_instants("EURUSD.FOREX", [("2026-10-05 07:00", 1.0)], "4h")
    assert cu["2026-10-05 07:00"] == _t("2026-10-05 08:00")


# ---------------------------------------------------------------- the minute store
def test_the_minute_store_merges_replaces_and_reads_back(tmp_path, monkeypatch):
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.series import minute_bars as mb
    # the publish's F29 vintage ledger lives under the cache; this test's own
    # root holds it, never the live store
    monkeypatch.setattr(md, "VINTAGES", tmp_path / "vintages")
    a = [(_t("2026-10-05 10:01"), 1.0), (_t("2026-10-05 10:02"), 2.0)]
    got = mb.merge("EURUSD.FOREX", a, fetched_on="2026-11-03", cache_dir=tmp_path)
    assert got == {"stored": 2, "added": 2, "replaced": 0}
    got = mb.merge("EURUSD.FOREX", [(_t("2026-10-05 10:02"), 3.0)], fetched_on="2026-11-03",
                   cache_dir=tmp_path)
    assert got == {"stored": 2, "added": 0, "replaced": 1}
    rows = mb.read("EURUSD.FOREX", cache_dir=tmp_path)
    assert rows == [(_t("2026-10-05 10:01"), 1.0), (_t("2026-10-05 10:02"), 3.0)]
    assert mb.fine_between(rows, _t("2026-10-05 10:01"), _t("2026-10-05 10:05")) == rows[1:]
