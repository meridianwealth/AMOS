"""F153 / CL-629: the live bar loop in shadow (`scripts/loop_bars.py`).
Plants and twins for its holders, its retry, its refusal and its record."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from adaptive_apex.runtime import bar_scheduler as bs
from adaptive_apex.runtime import broker_bars as bb
import scripts.loop_bars as lb

UTC = dt.timezone.utc
REPO = Path(__file__).resolve().parents[1]
CLOSE = dt.datetime(2026, 11, 11, 15, 15, tzinfo=UTC)


# F28 / CL-1085 (2026-12-23, A9): a live bar-loop ENTRY now needs the bar loop's live stop switch ON and a
# stop rule (R-CL1085-1 A1 + F1, ledger addendum 1911). These worlds test other gates, so the switch reads
# ON here and each READY strategy declares a stop; the gate itself is tested in tests/test_cl1085_live_stops.py.
import pytest as _pytest_cl1085  # noqa: E402


@_pytest_cl1085.fixture(autouse=True)
def _cl1085_live_stop_switch_on(monkeypatch):
    from adaptive_apex.runtime import live_stops
    monkeypatch.setattr(live_stops, "read_switch",
                        lambda sender, path=None: live_stops.Switch(sender, True, "test: ON"))


def _row(sid="S-X", interval="15m", inst="BTC-USD.CC", family="breakout"):
    return {"strategy_id": sid, "family": family, "interval": interval,
            "instrument": inst, "params": {"fast": 5, "slow": 20}, "verified_on": "2026-11-01"}


def test_holders_are_sub_day_legs_with_a_broker_reader_and_daily_is_untouched():
    hs, skipped = lb.holders_from([_row(), _row("S-D", "1d"), _row("S-E", "1h", "EURUSD.FOREX"),
                                   _row("S-A", "15m", "AMD.US")])
    assert [(h.strategy_id, h.source) for h in hs] == [
        ("S-X|BTC-USD.CC", "kraken_ohlc"), ("S-E|EURUSD.FOREX", "ibkr_history"),
        ("S-A|AMD.US", "ibkr_history")]
    assert skipped == []


def test_the_measured_lags_are_read_from_their_own_records():
    lags = lb.lag_summaries(REPO)
    assert lags["kraken_ohlc"].state == "MEASURED" and lags["kraken_ohlc"].n >= 29
    assert lags["ibkr_history"].state == "MEASURED" and lags["ibkr_history"].n == 45


def _firing(due_s=2.0, give_s=30.0):
    h = bs.Holder("S-X|BTC-USD.CC", "BTC-USD.CC", "15m", "kraken_ohlc")
    return bs.Firing(h, CLOSE, CLOSE + dt.timedelta(seconds=due_s),
                     give_up_at=CLOSE + dt.timedelta(seconds=give_s))


class _Clock:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=s)


def _kraken(newest_close, n=300, step=15):
    starts = [int((newest_close - dt.timedelta(minutes=step * (n - k))).timestamp()) for k in range(n + 1)]
    # Dated note, 2026-12-23 (F268 / CL-1344, session A3, research/R-F268-broker-bar-checks.md):
    # the reader now refuses a bar whose close lies outside its low-high range. This world gave
    # every bar o = h = l = 1 under a close of 100+; each bar is now flat at its close. The closes
    # the rule reads, the key and the timing are unchanged. A world, not a criterion.
    rows = [[s, c, c, c, c, "1", "1", 1] for k, s in enumerate(starts) for c in [str(100 + (k % 7))]]
    return {"error": [], "result": {"XXBTZUSD": rows, "last": starts[-1]}}


def test_plant_an_unpublished_bar_is_asked_again_never_decided_on_the_previous_bar(monkeypatch):
    clk = _Clock(CLOSE + dt.timedelta(seconds=2))
    calls = []

    def fetch(url, params):
        calls.append(clk())
        # the venue shows the 15:15 bar only from 15:15:20
        shown = CLOSE if clk() >= CLOSE + dt.timedelta(seconds=20) else CLOSE - dt.timedelta(minutes=15)
        return _kraken(shown)
    monkeypatch.setattr(lb, "decide", lambda row, read: (1, ""))
    # due +2 s, retried every 15 s: +17 s misses the bar, +32 s finds it
    row = lb.run_firing(_firing(give_s=60.0), _row(), fetch, clk, clk.sleep)
    assert len(calls) >= 2 and row["attempts"] == len(calls)
    assert row["decision"] == 1 and row["bar_close"] == CLOSE.isoformat()
    assert row["close_to_decision_s"] >= 20 and row["order"] is None


def test_twin_a_bar_never_shown_records_missing_at_its_give_up_instant():
    clk = _Clock(CLOSE + dt.timedelta(seconds=2))
    row = lb.run_firing(_firing(give_s=40.0), _row(),
                        lambda u, p: _kraken(CLOSE - dt.timedelta(minutes=15)), clk, clk.sleep)
    assert row["decision"] is None and row["decided"] is None
    assert row["why"].startswith("MISSING")


def test_a_short_broker_series_is_refused_not_guessed():
    read = bb.kraken_bars("BTC-USD.CC", "15m", CLOSE + dt.timedelta(seconds=5),
                          lambda u, p: _kraken(CLOSE, n=50))
    d, why = lb.decide(_row(), read)
    assert d is None and "warms up" in why


def test_one_pass_with_no_holder_writes_a_heartbeat_and_no_decision(tmp_path):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(json.dumps(_row("S-D", "1d")) + "\n")
    for src, rel in lb.LAG_RECORDS.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text((REPO / rel).read_text(encoding="utf-8"), encoding="utf-8")
    clk = _Clock(CLOSE)
    res = lb.one_pass(tmp_path, clk(), lambda u, p: {}, clk, clk.sleep)
    assert res["holders"] == 0 and res["fired"] == 0
    rows = (tmp_path.joinpath(*bs.TICK_STORE)).read_text().splitlines()
    assert len(rows) == 1 and json.loads(rows[0])["module"] == "heartbeat"
    lb.one_pass(tmp_path, clk(), lambda u, p: {}, clk, clk.sleep)       # within the hour
    assert len(tmp_path.joinpath(*bs.TICK_STORE).read_text().splitlines()) == 1


def test_the_rows_the_loop_writes_are_the_rows_the_bound_is_derived_from(tmp_path):
    rows = []
    for k in range(40):
        c = CLOSE + dt.timedelta(minutes=15 * k)
        f = bs.Firing(bs.Holder("S-X|BTC-USD.CC", "BTC-USD.CC", "15m", "kraken_ohlc"), c,
                      c + dt.timedelta(seconds=2))
        rows.append(lb.tick_row(f.holder, "kraken", f, c, c, c + dt.timedelta(seconds=3 + k % 4),
                                1, 1, "", 100.0))
    rows.append({"module": "heartbeat", "strategy_id": "-", "venue": None,
                 "scheduled": CLOSE.isoformat(), "started": CLOSE.isoformat(), "ended": CLOSE.isoformat()})
    lb._append(tmp_path.joinpath(*bs.TICK_STORE), rows)
    b = bs.scheduler_bound("kraken", tmp_path)
    assert b.seconds is not None and 3.0 <= b.seconds <= 7.0
    assert bs.scheduler_bound("ibkr", tmp_path).seconds is None


def _dec_row(sid="S-X|BTC-USD.CC", target=1):
    return {"module": "shadow_decision", "strategy_id": sid, "decision": target,
            "venue": "kraken", "symbol": "BTC-USD.CC", "decided": CLOSE.isoformat(),
            "bar_close": CLOSE.isoformat(), "broker_close": 74000.0}


def test_twin_the_registered_loop_runs_in_shadow_holds_every_order_and_never_sends():
    sent = []
    rows = lb.order_step(REPO, [_dec_row()], {}, live_act=False,
                         t2_status={"status": {"S-X": {"state": "READY_AWAITING_LIVE_FLAG"}}},
                         kill_switch={"enabled": True}, live_root_verdict={"ok": True},
                         send=lambda p: sent.append(p) or [])
    assert sent == [] and rows[0]["state"] == "HELD" and "SHADOW" in rows[0]["reasons"][0]
    assert rows[0]["tif"] == "IOC"


def test_plant_a_passed_preflight_reaches_the_sender_with_t2s_pilot_notional():
    sent = []
    state = {}
    lb.order_step(REPO, [_dec_row()], state, live_act=True,
                  t2_status={"status": {"S-X": {"state": "READY_AWAITING_LIVE_FLAG",
                                                "stop_bps": 200.0,
                                                "dry_order": {"notional_gbp": 25.0}}}},
                  kill_switch={"enabled": True}, live_root_verdict={"ok": True},
                  send=lambda p: sent.append(p) or [{"state": "FILLED"}])
    assert len(sent) == 1 and sent[0][0][1] == 25.0
    assert state["position"] == {"S-X|BTC-USD.CC": 1}


def test_plant_a_ruled_void_sub_day_strategy_gets_no_decision(tmp_path, monkeypatch):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(json.dumps(_row("S-V")) + "\n")
    import adaptive_apex.testing.forward_holds as fh
    monkeypatch.setattr(fh, "voided", lambda root: {"S-V"})
    clk = _Clock(CLOSE)
    res = lb.one_pass(tmp_path, clk(), lambda u, p: {}, clk, clk.sleep)
    assert res["holders"] == 0
