"""F153 / CL-521 (RULED): the bar loop's ORDER module. A live sub-day order is
a marketable IOC with a 10 s engine deadline; every order passes the preflight
before any adapter request; all due orders are sent, then polled together; a
lost answer is resolved by client id, never re-sent."""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.runtime import bar_orders as bo
from adaptive_apex.runtime import submit_resolution as sr

UTC = dt.timezone.utc
T = dt.datetime(2026, 11, 11, 15, 15, 3, tzinfo=UTC)


def _dec(sid, target, venue="kraken", sym="BTC-USD.CC"):
    return {"module": "shadow_decision", "strategy_id": sid, "decision": target,
            "venue": venue, "symbol": sym, "decided": T.isoformat(),
            "bar_close": (T - dt.timedelta(seconds=3)).isoformat()}


def test_only_a_decision_change_is_an_order_and_an_untaken_decision_moves_nothing():
    got = bo.intents([_dec("A|X", 1), _dec("B|X", 1), _dec("C|X", 0), _dec("D|X", None)],
                     {"B|X": 1, "C|X": 1})
    assert [(i.strategy_id, i.kind) for i in got] == [("A|X", bo.ENTRY), ("C|X", bo.EXIT)]


GOOD = dict(live_act=True, t2_status={"status": {"A": {"state": bo.T2_READY}}},
            kill_switch={"enabled": True, "status": "OK"}, live_root={"ok": True})
# F28 / CL-1085 (2026-12-23, A9): a live ENTRY now also needs the bar loop's live stop switch ON and a
# stop rule (R-CL1085-1 A1 + F1, ledger addendum 1911); GOOD carries both, so every gate passes.
from adaptive_apex.runtime import live_stops as _ls  # noqa: E402
GOOD = dict(GOOD, stop_switch=_ls.Switch(_ls.BAR_LOOP, True, "test: ON, validated"),
            t2_status={"status": {"A": {"state": bo.T2_READY, "stop_bps": 200.0}}})


def test_preflight_passes_only_when_every_gate_passes():
    it = bo.intents([_dec("A|X", 1)], {})[0]
    assert bo.preflight(it, **GOOD).ok


@pytest.mark.parametrize("change,word", [
    ({"live_act": False}, "SHADOW"),
    ({"t2_status": {"status": {"A": {"state": "HOLDING_AT_T1"}}}}, "T2 gate"),
    ({"kill_switch": {"enabled": False, "status": "STOPPED"}}, "kill switch"),
    ({"kill_switch": None}, "kill switch"),
    ({"live_root": {"ok": False, "reason": "not the live root"}}, "F105"),
])
def test_plant_any_one_failing_gate_holds_the_order_and_is_named(change, word):
    it = bo.intents([_dec("A|X", 1)], {})[0]
    pf = bo.preflight(it, **dict(GOOD, **change))
    assert not pf.ok and any(word in r for r in pf.reasons)


class _Session:
    session, reason, order_type, tif = "OPEN", "continuous venue", None, None

    def fields(self):
        return {"session": self.session, "session_reason": self.reason}


class _OPG(_Session):
    session, tif = "AUCTION", "OPG"

    def fields(self):
        return {"session": self.session, "session_reason": "after the close", "tif": "OPG"}


def test_the_ruled_tif_and_deadline_are_on_both_legs():
    it_in, it_out = bo.intents([_dec("A|X", 1), _dec("B|X", 0)], {"B|X": 1})
    for it in (it_in, it_out):
        req = bo.order_request(it, 0.0005, _Session())
        assert req["tif"] == "IOC" and req["order_type"] == "MKT"
        assert req["deadline_epoch"] == pytest.approx(T.timestamp() + 10.0)


def test_an_explicit_tif_never_overrides_a_market_on_open_session():
    it = bo.intents([_dec("A|X", 1)], {})[0]
    with pytest.raises(ValueError, match="market-on-open"):
        bo.order_request(it, 1.0, _OPG())


class _Journal:
    def __init__(self, fail=False):
        self.rows, self.fail = [], fail

    def append(self, kind, **f):
        if self.fail and kind == "SUBMIT_INTENT":
            raise OSError("disk full")
        self.rows.append((kind, f))


class _Adapter:
    def __init__(self, lose=()):
        self.calls, self.lose, self.n = [], set(lose), 0

    def submit_order(self, req):
        self.calls.append(("submit", req["client_order_id"]))
        if req["client_order_id"] in self.lose:
            raise TimeoutError("read timed out")
        self.n += 1
        return {"order_id": f"O{self.n}"}

    def get_order_status(self, oid):
        self.calls.append(("status", oid))
        return {"status": "FILLED", "order_id": oid}

    def find_order_by_client_id(self, cid):
        self.calls.append(("find", cid))
        return {"order_id": "O-adopted", "status": "FILLED"}


class _Clock:
    def __init__(self):
        self.t = T.timestamp()

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def _reqs(n=2):
    its = bo.intents([_dec(f"S{k}|X", 1) for k in range(n)], {})
    return [(it, bo.order_request(it, 0.0005, _Session())) for it in its]


def test_every_order_is_sent_before_any_is_polled_and_each_intent_is_journaled_first():
    a, j, c = _Adapter(), _Journal(), _Clock()
    outs = bo.send_all_then_poll(_reqs(3), a, j, clock=c, sleep=c.sleep,
                                 client_id_of=lambda it: "c" + it.strategy_id[:2])
    kinds = [k for k, _ in a.calls]
    assert kinds[:3] == ["submit"] * 3 and set(kinds[3:]) == {"status"}
    assert [k for k, _ in j.rows][:2] == ["SUBMIT_INTENT", "SUBMIT_ACK"]
    assert all(o.state == "FILLED" for o in outs)


def test_plant_an_unwritable_intent_refuses_the_order_before_the_venue_sees_it():
    a = _Adapter()
    c = _Clock()
    outs = bo.send_all_then_poll(_reqs(1), a, _Journal(fail=True), clock=c, sleep=c.sleep,
                                 client_id_of=lambda it: "c1")
    assert outs[0].state == "REFUSED" and a.calls == []


def test_plant_a_lost_answer_is_resolved_by_client_id_and_never_sent_twice():
    a, c = _Adapter(lose={"cS0"}), _Clock()
    outs = bo.send_all_then_poll(_reqs(1), a, _Journal(), clock=c, sleep=c.sleep,
                                 client_id_of=lambda it: "c" + it.strategy_id[:2])
    assert [k for k, _ in a.calls].count("submit") == 1
    assert ("find", "cS0") in a.calls and outs[0].resolution == sr.ADOPT


def test_kraken_sends_timeinforce_ioc_and_refuses_a_tif_it_does_not_send(monkeypatch):
    from adaptive_apex.execution import live_kraken_adapter as lk
    sent = {}
    ad = lk.LiveKrakenAdapter.__new__(lk.LiveKrakenAdapter)
    monkeypatch.setattr(ad, "_private_request", lambda name, payload: sent.update(payload) or
                        {"txid": ["T1"], "descr": {}}, raising=False)
    monkeypatch.setattr(ad, "_to_kraken_pair", lambda s: "XBTUSD", raising=False)
    try:
        ad.submit_order({"symbol": "BTC-USD.CC", "side": "BUY", "order_type": "MKT",
                         "quantity": 0.0005, "tif": "IOC", "deadline_epoch": T.timestamp() + 10,
                         "client_order_id": "c" * 32})
    except Exception:
        pass                         # the answer's parsing is not under test
    assert sent.get("timeinforce") == "IOC" and "deadline" in sent
    with pytest.raises(ValueError, match="timeinforce"):
        ad.submit_order({"symbol": "BTC-USD.CC", "side": "BUY", "order_type": "MKT",
                         "quantity": 0.0005, "tif": "DAY"})


def test_t2_live_refuses_a_sub_day_strategy_and_keeps_daily_on_its_order_edge():
    # R-CL521-1 (vi): T2's hourly --live is retired for SUB-DAY strategies only
    # (R-CL629-1 keeps daily unchanged); read from main's own source
    import ast
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    main = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "main")
    body = ast.get_source_segment(src, main)
    i = body.index('if args.live and (s.get("interval") or "1d") != "1d":')
    j = body.index("elif args.live:")
    assert i < j and "_live_order(" not in body[i:j] and "_live_order(" in body[j:j + 200]
    assert "bar loop's order module" in body[i:j]
