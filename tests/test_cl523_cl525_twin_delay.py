"""F16 / CL-523 and CL-525 (2026-11-04): the paper twin's fill delay is
stated in SECONDS on a sub-day series, and every trade row names the bar its
decision read.

CL-525: the twin wrote the FILL bar as `decided_on` and kept no decision
stamp, so a delay in seconds had no origin to be measured from. Every trade
row now carries `decision_bar`, strictly before the fill bar, and
`decision_price` is that bar's close; `decided_on` keeps its value (the fill
bar), which is what each of its readers reads.

CL-523: one bar of delay is 900 s on a 15m series while the live path's own
declared bound is 3,660 s (ibkr), so the pessimistic twin was optimistic
against live below a one-hour bar. A sub-day step is handed the judge's own
delay and fills at the first close at or after the decision's close instant
plus it; a daily step is unchanged. The gate is
`scripts/mc_cl523_twin_delay.py`. Hermetic: every store is under tmp_path.
"""
from __future__ import annotations

import datetime as dt
import json
import math

import pytest

from adaptive_apex.research import fill_convention as fc
from adaptive_apex.testing import averaged_position as ap
from adaptive_apex.testing import t1_paper as tp
from adaptive_apex.testing.telemetry_store import StoreRefused, write_trade

UTC = dt.timezone.utc
START = dt.datetime(2026, 11, 2, 0, 0, tzinfo=UTC)


def _series(n, step_min, base=100.0, drift=0.001):
    out = []
    for k in range(n):
        t = START + dt.timedelta(minutes=step_min * k)
        out.append((t.strftime("%Y-%m-%d %H:%M"),
                    round(base * math.exp(drift * k + 0.004 * math.sin(k)), 6)))
    return out


def _close_at(series, step_min):
    return {d: dt.datetime.strptime(d, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)
            + dt.timedelta(minutes=step_min) for d, _ in series}


def _rows(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


@pytest.fixture
def signals(monkeypatch):
    box = {}
    monkeypatch.setattr(tp, "_rule_signals", lambda fam, params, series: {
        d: box["fn"](k) for k, (d, _) in enumerate(series)})
    return box


def _step(tmp_path, series, *, delay=None, name="s", engine=tp.step_paper, **kw):
    return engine(tmp_path / f"{name}_state.jsonl", tmp_path / f"{name}_tel.jsonl",
                  strategy_id="S", family="planted", instrument="X", params={},
                  series=series, cost_side=5e-4, start_after=series[0][0],
                  delay=delay, **kw)


# ─────────────────────────────────────────────── CL-525: the decision stamp

def test_every_trade_row_names_its_decision_bar_before_its_fill_bar(tmp_path, signals):
    s = _series(40, 1440)
    signals["fn"] = lambda k: (k // 5) % 2 == 0
    _step(tmp_path, s)
    rows = _rows(tmp_path / "s_tel.jsonl")
    dates = [d for d, _ in s]
    assert rows, "the planted signal trades"
    closes = dict(s)
    for r in rows:
        assert r["decision_bar"] < r["decided_on"] == r["fills"][0]["date"]
        assert dates.index(r["decided_on"]) - dates.index(r["decision_bar"]) == 1
        assert r["decision_price"] == closes[r["decision_bar"]]


def test_the_store_refuses_a_decision_on_or_after_its_fill_bar(tmp_path):
    kw = dict(strategy_id="S", stage="T1", decision_price=1.0, order_route="r",
              fills=[{"px": 1.0, "qty": 1.0, "date": "2026-11-03"}],
              shortfall={"delay": 0.0, "explicit": 1.0,
                         "implicit": {"not_applicable": "x"},
                         "opportunity": {"not_applicable": "x"}},
              execution_delay_bars=1.0, regime_at_decision="u",
              regime_realised="u", venue_fees_bps=1.0)
    for bad in ("2026-11-03", "2026-11-04"):
        with pytest.raises(StoreRefused, match="decision_bar"):
            write_trade(tmp_path / "t.jsonl", decided_on="2026-11-03",
                        decision_bar=bad, **kw)
    row = write_trade(tmp_path / "t.jsonl", decided_on="2026-11-03",
                      decision_bar="2026-11-02", **kw)
    assert row["decision_bar"] == "2026-11-02"
    legacy = write_trade(tmp_path / "t.jsonl", decided_on="2026-11-03", **kw)
    assert "decision_bar" not in legacy           # older writers unchanged


# ─────────────────────────────────────────────── CL-523: the delay in seconds

def test_twin_a_delay_shorter_than_the_bar_is_exactly_the_one_bar_engine(tmp_path, signals):
    """I1's twin: on 4h bars a 3,660 s delay lands on the next close, so the
    delayed path must reproduce `step_paper` trade for trade."""
    s = _series(120, 240)
    signals["fn"] = lambda k: (k // 7) % 3 != 0
    a = _step(tmp_path, s, name="a")
    b = _step(tmp_path, s, name="b",
              delay=tp.FillDelay(3660.0, "test bound", True, _close_at(s, 240)))
    assert [(t["date"], t["side"]) for t in a["trades"]] == \
           [(t["date"], t["side"]) for t in b["trades"]]
    assert b["equity"] == pytest.approx(a["equity"], rel=1e-12)
    ta, tb = _rows(tmp_path / "a_tel.jsonl"), _rows(tmp_path / "b_tel.jsonl")
    assert [r["fills"] for r in ta] == [r["fills"] for r in tb]
    assert all(r["fill_timing"]["elapsed_s"] == 4 * 3600 for r in tb)


def test_plant_on_15m_bars_an_hour_long_delay_fills_five_bars_later(tmp_path, signals):
    s = _series(80, 15)
    signals["fn"] = lambda k: 10 <= k < 30
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "ibkr bound", True, _close_at(s, 15)))
    rows = _rows(tmp_path / "s_tel.jsonl")
    dates = [d for d, _ in s]
    assert [t["side"] for t in r["trades"]] == ["buy", "sell"]
    for row in rows:
        ft = row["fill_timing"]
        assert ft["elapsed_s"] >= 3660 and ft["elapsed_s"] == 75 * 60
        assert row["execution_delay_bars"] == 5.0
        assert dates.index(row["decided_on"]) - dates.index(row["decision_bar"]) == 5
        assert ft["next_close_bar"] == dates[dates.index(row["decision_bar"]) + 1]
    assert r["fill_rule"]["rule"] == tp.DELAYED_RULE and r["pending"] is None


def test_a_signal_held_through_the_delay_sends_one_order_not_five(tmp_path, signals):
    s = _series(60, 15)
    signals["fn"] = lambda k: k >= 10
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, _close_at(s, 15)))
    assert [t["side"] for t in r["trades"]] == ["buy"]


def test_a_signal_that_reverses_inside_the_delay_trades_both_orders(tmp_path, signals):
    """Live would have sent both: an order in flight is not recalled by a
    later bar's signal, and each pays the side cost (pessimistic)."""
    s = _series(60, 15)
    signals["fn"] = lambda k: 10 <= k < 12
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, _close_at(s, 15)))
    assert [t["side"] for t in r["trades"]] == ["buy", "sell"]


def test_stepping_bar_by_bar_equals_stepping_once(tmp_path, signals):
    s = _series(90, 15)
    signals["fn"] = lambda k: (k // 9) % 2 == 1
    delay = tp.FillDelay(3660.0, "b", True, _close_at(s, 15))
    once = _step(tmp_path, s, name="once", delay=delay)
    for n in range(2, len(s) + 1):
        inc = _step(tmp_path, s[:n], name="inc", delay=delay)
    assert inc["equity"] == pytest.approx(once["equity"], rel=1e-12)
    assert [r["fills"] for r in _rows(tmp_path / "inc_tel.jsonl")] == \
           [r["fills"] for r in _rows(tmp_path / "once_tel.jsonl")]


def test_a_carried_queue_across_a_window_gap_is_dropped_on_the_record(tmp_path, signals):
    s = _series(60, 15)
    signals["fn"] = lambda k: k >= 20
    delay = tp.FillDelay(3660.0, "b", True, _close_at(s, 15))
    first = _step(tmp_path, s[:22], delay=delay)
    assert first["pending_orders"], "an entry is in flight"
    resumed = _step(tmp_path, s[:1] + s[30:], delay=delay)
    assert resumed["pending_expired"]["pending_orders"] == first["pending_orders"]
    assert not resumed["trades"] or resumed["trades"][0]["date"] > s[30][0]


def test_no_delay_keeps_the_next_close_and_says_it_is_unbounded(tmp_path, signals):
    s = _series(40, 15)
    signals["fn"] = lambda k: k >= 5
    a = _step(tmp_path, s, name="a")
    b = _step(tmp_path, s, name="b", delay=tp.FillDelay(None, "no bound", False, {}))
    assert a["trades"] == b["trades"]
    assert b["fill_rule"]["rule"] == tp.NEXT_CLOSE_RULE
    assert b["fill_rule"]["against_live"].startswith("UNBOUNDED")
    assert "fill_rule" not in a


def test_a_bar_with_no_close_instant_is_refused_never_guessed(tmp_path, signals):
    s = _series(30, 15)
    signals["fn"] = lambda k: k >= 5
    ca = _close_at(s, 15)
    ca.pop(s[12][0])
    with pytest.raises(tp.PaperMisuse, match="close instant"):
        _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, ca))


def test_the_averaged_engine_takes_the_same_delay(tmp_path, monkeypatch):
    s4, s15 = _series(100, 240), _series(80, 15)
    monkeypatch.setattr(ap, "position_path", lambda fam, params, series: {
        d: [0.0, 0.4, 1.0][(k // 6) % 3] for k, (d, _) in enumerate(series)})
    a = _step(tmp_path, s4, name="a", engine=tp.step_paper_averaged)
    b = _step(tmp_path, s4, name="b", engine=tp.step_paper_averaged,
              delay=tp.FillDelay(3660.0, "b", True, _close_at(s4, 240)))
    assert b["equity"] == pytest.approx(a["equity"], rel=1e-12)
    assert [t["date"] for t in a["trades"]] == [t["date"] for t in b["trades"]]
    c = _step(tmp_path, s15, name="c", engine=tp.step_paper_averaged,
              delay=tp.FillDelay(3660.0, "b", True, _close_at(s15, 15)))
    rows = _rows(tmp_path / "c_tel.jsonl")
    assert rows and all(r["execution_delay_bars"] == 5.0 for r in rows)
    assert c["fill_rule"]["delay_s"] == 3660.0


# ─────────────────────────────────────────────── R-CL521-3: the session's close

def _session_world():
    """Three days of 15m bars, each day 14:00 to 20:00 UTC, as a session venue."""
    out, close_at, closure = [], {}, {}
    for day in range(3):
        base = START + dt.timedelta(days=day, hours=14)
        for k in range(24):
            t = base + dt.timedelta(minutes=15 * k)
            stamp = t.strftime("%Y-%m-%d %H:%M")
            out.append((stamp, round(100.0 + day + 0.01 * k, 6)))
            close_at[stamp] = t + dt.timedelta(minutes=15)
            closure[stamp] = (base + dt.timedelta(hours=6),
                              base + dt.timedelta(days=1)
                              if day < 2 else base + dt.timedelta(days=2))
    return out, close_at, closure


def test_plant_an_entry_decided_too_late_to_fill_is_not_taken_and_is_recorded(tmp_path, signals):
    s, ca, cl = _session_world()
    signals["fn"] = lambda k: k == 22              # one bar's signal, 30 min before the close
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, ca, cl))
    assert r["trades"] == [] and not r["held"]
    assert [u["decision_bar"] for u in r["unfillable"]] == [s[22][0]]
    assert r["unfillable"][0]["session_close_utc"] == "2026-11-02T20:00:00Z"


def test_twin_the_same_entry_earlier_in_the_session_fills_inside_it(tmp_path, signals):
    s, ca, cl = _session_world()
    signals["fn"] = lambda k: 5 <= k < 20
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, ca, cl))
    assert r["unfillable"] == []
    assert r["trades"][0]["date"] == s[10][0]      # five bars on, the same day


def test_plant_an_exit_decided_too_late_carries_overnight_past_the_open_plus_the_delay(tmp_path, signals):
    s, ca, cl = _session_world()
    signals["fn"] = lambda k: 2 <= k < 22
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, ca, cl))
    assert [t["side"] for t in r["trades"]] == ["buy", "sell"]
    rows = _rows(tmp_path / "s_tel.jsonl")
    ft = rows[1]["fill_timing"]
    assert rows[1]["decision_bar"] == s[22][0] and ft["carried_overnight"] is True
    # the next session opens 14:00; 14:00 + 3,660 s = 15:01; the first close at
    # or after it is the bar stamped 15:00, which closes 15:15
    assert r["trades"][1]["date"] == "2026-11-03 15:00"
    assert rows[0]["fill_timing"]["carried_overnight"] is False


def test_the_overnight_carry_survives_stepping_bar_by_bar(tmp_path, signals):
    s, ca, cl = _session_world()
    signals["fn"] = lambda k: 2 <= k < 22
    delay = tp.FillDelay(3660.0, "b", True, ca, cl)
    once = _step(tmp_path, s, name="once", delay=delay)
    for n in range(2, len(s) + 1):
        inc = _step(tmp_path, s[:n], name="inc", delay=delay)
    assert inc["equity"] == pytest.approx(once["equity"], rel=1e-12)
    assert [r["fills"] for r in _rows(tmp_path / "inc_tel.jsonl")] == \
           [r["fills"] for r in _rows(tmp_path / "once_tel.jsonl")]


def test_a_bar_the_closure_does_not_name_has_no_close_to_cross(tmp_path, signals):
    s = _series(60, 15)
    signals["fn"] = lambda k: 10 <= k < 30
    r = _step(tmp_path, s, delay=tp.FillDelay(3660.0, "b", True, _close_at(s, 15), {}))
    assert r["unfillable"] == [] and [t["side"] for t in r["trades"]] == ["buy", "sell"]


def test_the_averaged_engine_holds_a_late_increase_and_carries_a_late_decrease(tmp_path, monkeypatch):
    s, ca, cl = _session_world()
    tgt = {2: 0.5, 22: 1.0, 23: 0.2}
    def path(fam, params, series):
        cur, out = 0.0, {}
        for k, (d, _) in enumerate(series):
            cur = tgt.get(k, cur)
            out[d] = cur
        return out
    monkeypatch.setattr(ap, "position_path", path)
    r = _step(tmp_path, s, engine=tp.step_paper_averaged,
              delay=tp.FillDelay(3660.0, "b", True, ca, cl))
    assert [u["decision_bar"] for u in r["unfillable"]] == [s[22][0]]
    assert [t["side"] for t in r["trades"]] == ["buy", "sell"]
    assert r["trades"][1]["date"] == "2026-11-03 15:00"


def test_session_closures_reads_the_venue_and_only_a_real_closure():
    import scripts.t1_paper_run as run
    from adaptive_apex.research import intraday_session as isn
    us = isn.SessionClock("AMD.US")
    fri = "2026-11-06 20:30"                       # 15:30 New York, a Friday
    ca = {fri: dt.datetime(2026, 11, 6, 20, 45, tzinfo=UTC)}
    c = run.session_closures(us, ca)[fri]
    assert c == (dt.datetime(2026, 11, 6, 21, 0, tzinfo=UTC),
                 dt.datetime(2026, 11, 9, 14, 30, tzinfo=UTC))
    assert run.session_closures(isn.SessionClock("BTC-USD.CC"), ca) == {}
    fx = isn.SessionClock("EURUSD.FOREX")
    tue = {"t": dt.datetime(2026, 11, 3, 12, 0, tzinfo=UTC)}
    close, nxt = run.session_closures(fx, tue)["t"]
    assert close.weekday() == 4 and nxt.weekday() == 6   # Friday's close, Sunday's open


# ─────────────────────────────────────────────── one owner for the delay

def test_the_twin_reads_the_judges_delay_owner():
    assert fc.decision_delay_s("AMD.US", "1d", None)[0] is None
    secs, basis, bounded = fc.decision_delay_s("AMD.US", "15m", None)
    assert (secs, bounded) == (fc.DELAY_BOUNDS["ibkr"].seconds, True)
    assert "R-CL517-2" in basis
    assert fc.decision_delay_s("BTC-USD.CC", "1h", None)[0] == fc.DELAY_BOUNDS["kraken"].seconds
    rec = {"as_of": "2026-11-04", "summaries": {
        "kraken/ENTRY": {"p90_upper_s": 40.0}, "kraken/EXIT": {"p90_upper_s": 55.0}}}
    assert fc.decision_delay_s("BTC-USD.CC", "15m", rec)[:3:2] == (55.0, False)


def test_the_judge_still_composes_the_same_two_owners_in_the_same_order():
    """`decision_delay_s` is the twin's composer; the judge composes the same
    two owners inline in `_judge_fill_plan`. If the judge's order moves, this
    fails, so the twin and the judge cannot silently charge different delays."""
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts"
           / "loop_background.py").read_text(encoding="utf-8")
    body = src[src.index("def _judge_fill_plan"):src.index("def _session_plan")]
    measured = body.index("fc.measured_latency_s(rec, venue")
    declared = body.index("fc.declared_latency_s(venue")
    assert measured < declared and "if lat is None and interval != \"1d\":" in body


def test_the_runner_hands_a_delay_to_sub_day_legs_only(tmp_path, monkeypatch):
    import scripts.t1_paper_run as run
    monkeypatch.setattr(run, "DELAY_RECORD", tmp_path / "absent.json")
    monkeypatch.setattr(run, "_DELAY_REC", {})
    assert run.sub_day_delay("AMD.US", "1d", [("2026-11-03", 1.0)]) is None
    s = [("2026-11-03 14:30", 1.0), ("2026-11-03 14:45", 1.0)]
    d = run.sub_day_delay("BTC-USD.CC", "15m", s)
    assert isinstance(d, tp.FillDelay) and set(d.close_at) == {x for x, _ in s}
    assert (d.seconds, d.bounded) == (fc.DELAY_BOUNDS["kraken"].seconds, True)
    assert d.close_at[s[0][0]] == dt.datetime(2026, 11, 3, 14, 45, tzinfo=UTC)
    src = open(run.__file__, encoding="utf-8").read()
    assert "start_after=s[\"verified_on\"], delay=delay)" in src


# ─────────── CL-534's leftover: a one-bar decision converted to the queue


def _converted(tmp_path, signals, resume_from):
    """One-bar life to bar 21 (an entry decided on its close), then the first
    DELAYED step, its close instants built from the window it is handed — as
    `scripts/t1_paper_run.sub_day_delay` builds them."""
    s = _series(60, 15)
    signals["fn"] = lambda k: k >= 21
    first = _step(tmp_path, s[:22])
    assert first["pending"] == "enter"
    window = s[:1] + s[resume_from:]
    delay = tp.FillDelay(3660.0, "b", True, _close_at(window, 15))
    return s, first, _step(tmp_path, window, delay=delay)


def test_plant_a_converted_decision_outside_the_window_is_expired_on_the_record(tmp_path, signals):
    """RED on 91c0a6a0: `_load_orders` returned no order when the decision bar
    was not in the window's close instants, so the carried decision vanished
    with no `pending_expired`, where the one-bar path records the same case
    as a window-only expiry (found by `scripts/mc_cl534_queued_carry.py`)."""
    s, first, resumed = _converted(tmp_path, signals, 30)
    exp = resumed.get("pending_expired")
    assert exp, "the dropped decision must be on the record"
    assert exp["decided_after"] == first["last_date"]
    assert exp["last_in_series"] is False
    assert exp["pending"] == "enter"


def test_twin_a_converted_decision_inside_the_window_joins_the_queue(tmp_path, signals):
    s, first, resumed = _converted(tmp_path, signals, 15)
    assert "pending_expired" not in resumed
    assert resumed["trades"] and resumed["trades"][0]["date"] > s[22][0]
