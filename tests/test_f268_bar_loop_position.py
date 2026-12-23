"""F268 batch 2 — the bar loop's live position follows the venue's fills, exits sell
what filled, an unanswered order holds its strategy, the pending mark is written
before the send and read back from the journal at restart, and a given-up bar is
recorded EXPIRED. CL-1188, CL-1180, CL-1249, CL-1191.
Note: research/R-F268-bar-loop-position.md. The shadow loop is unchanged (twins)."""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("loop_bars_f268", REPO / "scripts" / "loop_bars.py")
lb = importlib.util.module_from_spec(_spec)
sys.modules["loop_bars_f268"] = lb
_spec.loader.exec_module(lb)

CLOSE = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.timezone.utc)
KEY = "S-X|BTC-USD.CC"
READY = {"status": {"S-X": {"state": "READY_AWAITING_LIVE_FLAG", "stop_bps": 200.0,
                            "dry_order": {"notional_gbp": 25.0}}}}


# F28 / CL-1085 (2026-12-23, A9): a live bar-loop ENTRY now needs the bar loop's live stop switch ON and a
# stop rule (R-CL1085-1 A1 + F1, ledger addendum 1911). These worlds test other gates, so the switch reads
# ON here and each READY strategy declares a stop; the gate itself is tested in tests/test_cl1085_live_stops.py.
import pytest as _pytest_cl1085  # noqa: E402


@_pytest_cl1085.fixture(autouse=True)
def _cl1085_live_stop_switch_on(monkeypatch):
    from adaptive_apex.runtime import live_stops
    monkeypatch.setattr(live_stops, "read_switch",
                        lambda sender, path=None: live_stops.Switch(sender, True, "test: ON"))


def _dec(target):
    return {"module": "shadow_decision", "strategy_id": KEY, "decision": target,
            "venue": "kraken", "symbol": "BTC-USD.CC", "decided": CLOSE.isoformat(),
            "bar_close": CLOSE.isoformat(), "broker_close": 74000.0}


def _step(state, target, answer, *, live=True, saved=None):
    sent = []

    def send(p):
        sent.append(p)
        return [dict(answer, strategy_id=KEY)] if answer is not None else []
    rows = lb.order_step(REPO, [_dec(target)], state, live_act=live, t2_status=READY,
                         kill_switch={"enabled": True}, live_root_verdict={"ok": True},
                         send=send, save_ahead=(saved.append if saved is not None else None))
    return rows, sent


# ---------------------------------------------------------------- CL-1188

def test_plant_cl1188_a_refused_live_entry_is_not_booked_held():
    st = {}
    _step(st, 1, {"state": "REFUSED"})
    assert st["position"].get(KEY, 0) == 0, "a refused entry was booked as held"


def test_plant_cl1188_an_unfilled_ioc_entry_is_not_booked_held():
    st = {}
    _step(st, 1, {"state": "CANCELED", "filled_quantity": 0.0})
    assert st["position"].get(KEY, 0) == 0


def test_twin_cl1188_a_filled_entry_is_held_with_its_quantity():
    st = {}
    _step(st, 1, {"state": "FILLED", "filled_quantity": 0.0003})
    assert st["position"][KEY] == 1 and st["live_qty"][KEY] == 0.0003


def test_twin_cl1188_the_shadow_position_still_follows_the_decision():
    st = {}
    rows, sent = _step(st, 1, None, live=False)
    assert sent == [] and st["position"][KEY] == 1


# ---------------------------------------------------------------- CL-1180

def test_plant_cl1180_an_exit_sells_the_filled_quantity_not_pilot_over_price():
    st = {"position": {KEY: 1}, "live_qty": {KEY: 0.0002}}
    rows, sent = _step(st, 0, {"state": "FILLED", "filled_quantity": 0.0002})
    assert sent and sent[0][0][2] == 0.0002, "the exit was not sized from the filled entry"
    assert st["position"][KEY] == 0 and KEY not in st["live_qty"]


def test_plant_cl1180_an_exit_with_nothing_filled_on_record_is_held():
    st = {"position": {KEY: 1}}
    rows, sent = _step(st, 0, {"state": "FILLED"})
    assert sent == [] and any("CL-1180" in r for r in rows[0]["reasons"])


def test_plant_cl1180_a_part_filled_exit_keeps_the_rest_held():
    st = {"position": {KEY: 1}, "live_qty": {KEY: 0.0004}}
    _step(st, 0, {"state": "CANCELED", "filled_quantity": 0.0001})
    assert st["position"][KEY] == 1 and abs(st["live_qty"][KEY] - 0.0003) < 1e-12


# ---------------------------------------------------------------- CL-1249

def test_plant_cl1249_the_pending_mark_is_saved_before_the_send():
    st, saved = {}, []
    _step(st, 1, {"state": "UNKNOWN"}, saved=saved)
    assert saved and KEY in saved[0]["pending"], "nothing was written ahead of the send"
    assert KEY in st["pending"]


def test_plant_cl1249_an_unanswered_order_holds_the_next_order():
    st = {"pending": {KEY: "abc"}}
    rows, sent = _step(st, 1, {"state": "FILLED", "filled_quantity": 1.0})
    assert sent == [] and any("CL-1249" in r for r in rows[0]["reasons"])


def test_plant_cl1249_restart_keeps_a_mark_whose_intent_is_journaled(tmp_path, monkeypatch):
    from adaptive_apex.runtime import money_path
    j = tmp_path / "order_events.jsonl"
    j.write_text(json.dumps({"kind": "SUBMIT_INTENT", "client_order_id": "c1"}) + "\n")
    monkeypatch.setattr(money_path, "paths", lambda *a, **k: type("P", (), {"journal": j})())
    import adaptive_apex.runtime.order_event_log as oel
    monkeypatch.setattr(oel, "read", lambda p: oel.ReadResult(rows=[
        {"kind": "SUBMIT_INTENT", "client_order_id": "c1"},
        {"kind": "SUBMIT_INTENT", "client_order_id": "c3"},
        {"kind": "SUBMIT_REFUSED", "client_order_id": "c3"}]))
    kept = lb._pending_on_record(tmp_path, {"A": "c1", "B": "c2", "C": "c3"})
    assert kept == {"A": "c1"}


def test_twin_cl1249_an_unreadable_journal_keeps_every_mark(tmp_path, monkeypatch):
    import adaptive_apex.runtime.order_event_log as oel

    def boom(p):
        raise OSError("locked")
    monkeypatch.setattr(oel, "read", boom)
    assert lb._pending_on_record(tmp_path, {"A": "c1"}) == {"A": "c1"}


# ---------------------------------------------------------------- CL-1191

def _one_pass_with(tmp_path, monkeypatch, row):
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(
        json.dumps({"strategy_id": "S-X"}) + "\n")
    h = lb.bs.Holder("S-X|BTC-USD.CC", "BTC-USD.CC", "1h", "test")
    f = lb.bs.Firing(h, CLOSE, CLOSE)
    monkeypatch.setattr(lb, "holders_from", lambda rows: ([h], []))
    monkeypatch.setattr(lb, "lag_summaries", lambda root: {})
    monkeypatch.setattr(lb.bs, "due", lambda *a, **k: lb.bs.DueReading((f,), (), None))
    monkeypatch.setattr(lb, "run_firing", lambda *a, **k: dict(row))
    monkeypatch.setattr(lb, "_append", lambda p, rows: captured.extend(rows))
    captured = []
    lb.one_pass(tmp_path, CLOSE, None, lambda: CLOSE, lambda s: None)
    st = json.loads((tmp_path / "data" / "loop_state" / "bar_loop_state.json").read_text())
    return captured, st


def test_plant_cl1191_a_given_up_bar_is_recorded_expired(tmp_path, monkeypatch):
    rows, st = _one_pass_with(tmp_path, monkeypatch, {
        "module": "tick", "strategy_id": KEY, "decision": None, "venue": "kraken",
        "why": "MISSING: bar not yet shown"})
    exp = [r for r in rows if r.get("module") == "expired_opportunity"]
    assert exp and exp[0]["bar_close"] == CLOSE.isoformat(), "a missed bar left no EXPIRED row"
    assert st["missed"][KEY] == CLOSE.isoformat()
    assert KEY not in (st.get("last_observed") or {})


def test_twin_cl1191_a_decided_bar_is_observed_not_expired(tmp_path, monkeypatch):
    rows, st = _one_pass_with(tmp_path, monkeypatch, {
        "module": "tick", "strategy_id": KEY, "decision": 0, "venue": "kraken", "why": "ok"})
    assert not [r for r in rows if r.get("module") == "expired_opportunity"]
    assert st["last_observed"][KEY] == CLOSE.isoformat()
