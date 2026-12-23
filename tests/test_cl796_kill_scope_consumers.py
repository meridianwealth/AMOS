"""F204 / CL-796, CL-886, CL-887, CL-889: every order sender consults the
kill switch's GLOBAL, VENUE, INSTRUMENT and STRATEGY scopes for THAT order,
read beside the GLOBAL file under the sender's own root.

Plants (the fault) and twins (same path, healthy); the research is
`research/R-CL796-kill-scope-consumers.md`.
"""

from __future__ import annotations

import ast
import datetime as dt
import json
from pathlib import Path

import pytest

import scripts.loop_bars as lb
from adaptive_apex.runtime import kill_switch as ksm

REPO = Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc
CLOSE = dt.datetime(2026, 11, 11, 15, 15, tzinfo=UTC)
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


def _root(tmp_path, *, enabled=True, name="root"):
    root = tmp_path / name
    (root / "data").mkdir(parents=True)
    (root / "data" / "kill_switch.json").write_text(json.dumps({"enabled": enabled}))
    # Dated note, 2026-12-21 (F268 / CL-1168, session A3, research/R-F268-pilot-book.md):
    # a live entry now reads the ruled pilot envelope under its root, and refuses
    # when it is absent; the world carries the ruled file, as a real root does.
    (root / "data" / "tester").mkdir()
    (root / "data" / "tester" / "t2_envelope_v1.json").write_text(json.dumps(
        {"pilot_notional_gbp": 25.0, "max_concurrent_pilots": 40,
         "pilot_capital_ceiling_gbp": 1000.0}))
    return root


def _stop(root, scope, sid):
    p = ksm.scoped_path(root / "data" / "kill_switch.json", scope, sid)
    p.write_text(json.dumps({"enabled": False, "by": "operator"}))
    return p


def _dec(sid="S-X|BTC-USD.CC", venue="kraken", symbol="BTC-USD.CC"):
    return {"module": "shadow_decision", "strategy_id": sid, "decision": 1,
            "venue": venue, "symbol": symbol, "decided": CLOSE.isoformat(),
            "bar_close": CLOSE.isoformat(), "broker_close": 74000.0}


def _order(root, decisions=None):
    sent = []
    rows = lb.order_step(root, decisions or [_dec()], {}, live_act=True,
                         t2_status=READY, kill_switch=lb._kill_switch(root),
                         live_root_verdict={"ok": True},
                         send=lambda p: sent.append(p) or [])
    return rows, sent


# ------------------------------------------------------------ the bar loop

def test_twin_bar_loop_sends_when_no_scope_is_stopped(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    rows, sent = _order(_root(tmp_path))
    assert rows[0]["state"] == "PREFLIGHT_PASSED", rows[0]["reasons"]
    assert len(sent) == 1


@pytest.mark.parametrize("scope,sid", [
    ("INSTRUMENT", "BTC-USD"),          # the bare spelling the live loop uses
    ("INSTRUMENT", "BTC-USD.CC"),       # the spelling the order carries
    ("VENUE", "Kraken"),                # a writer's capitalisation
    ("STRATEGY", "S-X"),                # the bare strategy id
])
def test_plant_bar_loop_holds_an_order_whose_scope_is_stopped(tmp_path, monkeypatch, scope, sid):
    monkeypatch.chdir(tmp_path)
    root = _root(tmp_path)
    _stop(root, scope, sid)
    rows, sent = _order(root)
    assert sent == [] and rows[0]["state"] == "HELD"
    assert any(scope in r for r in rows[0]["reasons"]), rows[0]["reasons"]


def test_plant_a_stopped_scope_holds_only_its_own_orders(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = _root(tmp_path)
    _stop(root, "STRATEGY", "S-X")
    ready = {"status": {k: READY["status"]["S-X"] for k in ("S-X", "S-Y")}}
    sent = []
    rows = lb.order_step(root, [_dec(), _dec("S-Y|BTC-USD.CC")], {}, live_act=True,
                         t2_status=ready, kill_switch=lb._kill_switch(root),
                         live_root_verdict={"ok": True},
                         send=lambda p: sent.append(p) or [])
    states = {r["strategy_id"]: r["state"] for r in rows}
    assert states == {"S-X|BTC-USD.CC": "HELD", "S-Y|BTC-USD.CC": "PREFLIGHT_PASSED"}
    assert [it.strategy_id for it, _ in sent[0]] == ["S-Y|BTC-USD.CC"]


def test_plant_cl886_bar_loop_reads_its_root_not_its_cwd(tmp_path, monkeypatch):
    cwd = _root(tmp_path, enabled=False, name="cwd")       # a stray stop in the cwd
    monkeypatch.chdir(cwd)
    rows, sent = _order(_root(tmp_path, enabled=True))
    assert rows[0]["state"] == "PREFLIGHT_PASSED", rows[0]["reasons"]
    monkeypatch.chdir(_root(tmp_path, enabled=True, name="cwd2"))
    rows, sent = _order(_root(tmp_path, enabled=False, name="stopped"))
    assert rows[0]["state"] == "HELD" and sent == []


# ------------------------------------------------------------ the reading

def test_order_reading_global_stop_keeps_its_own_status(tmp_path):
    root = _root(tmp_path, enabled=False)
    r = ksm.order_reading(root / "data" / "kill_switch.json", venue="kraken",
                          instrument="BTC-USD", strategy_id="S-X")
    assert r["enabled"] is False and r["scope"] == "GLOBAL" and r["status"] == "OK"


def test_order_reading_missing_scoped_files_are_never_fired_and_not_reread(tmp_path):
    root = _root(tmp_path)
    slept = []
    r = ksm.order_reading(root / "data" / "kill_switch.json", venue="kraken",
                          instrument="BTC-USD.CC", strategy_id="S-X|BTC-USD.CC",
                          sleep=slept.append)
    assert r["enabled"] is True and r["fail_closed"] is False and slept == []
    assert [x["scope"] for x in r["readings"]] == [
        "GLOBAL", "VENUE", "INSTRUMENT", "INSTRUMENT", "STRATEGY"]


def test_order_reading_a_corrupted_scoped_file_stops_after_one_reread(tmp_path):
    root = _root(tmp_path)
    ksm.scoped_path(root / "data" / "kill_switch.json", "VENUE", "kraken").write_text("{oops")
    slept = []
    r = ksm.order_reading(root / "data" / "kill_switch.json", venue="KRAKEN",
                          sleep=slept.append)
    assert r["enabled"] is False and r["status"] == "CORRUPTED_FILE"
    assert r["scope"] == "VENUE" and slept == [ksm.REREAD_AFTER_S]


def test_scoped_states_lists_a_tripped_scope_no_order_has_met(tmp_path):
    root = _root(tmp_path)
    _stop(root, "INSTRUMENT", "ETH-USD")
    states = ksm.scoped_states(root / "data" / "kill_switch.json")
    assert [(s["scope"], s["scope_id"], s["state"]) for s in states] == [
        ("INSTRUMENT", "ETH-USD", "TRIPPED")]


# ------------------------------------------------------------ CL-887, the IBKR probe

def _probe(kill_reading):
    from tests.test_execution_probe import FakeAdapter, _probe as make
    adapter = FakeAdapter()
    return adapter, make(adapter, kill_reading=kill_reading)


def test_plant_cl887_probe_refuses_and_submits_nothing_while_a_switch_stops(tmp_path):
    from tests.test_execution_probe import OPEN_FRIDAY
    root = _root(tmp_path)
    _stop(root, "INSTRUMENT", "ISUS")
    gp = root / "data" / "kill_switch.json"
    adapter, probe = _probe(lambda: ksm.order_reading(gp, venue="ibkr", instrument="ISUS"))
    pre = probe.preflight(OPEN_FRIDAY)
    assert not pre.ok and any("KILL_SWITCH" in r for r in pre.refusals())
    probe.run(OPEN_FRIDAY, confirm=True)
    assert adapter.submitted == []


def test_twin_cl887_probe_proceeds_when_no_switch_stops(tmp_path):
    from tests.test_execution_probe import OPEN_FRIDAY
    gp = _root(tmp_path) / "data" / "kill_switch.json"
    adapter, probe = _probe(lambda: ksm.order_reading(gp, venue="ibkr", instrument="ISUS"))
    assert probe.preflight(OPEN_FRIDAY).ok


# ------------------------------------------------------------ CL-889, run_live_bot

def test_plant_cl889_live_bot_kill_follows_the_switch_file_not_only_config(tmp_path):
    import adaptive_apex.run_live_bot as rlb
    root = _root(tmp_path, enabled=False)
    inst = rlb.build_instrument()
    assert rlb.kill_switch_engaged({"kill_switch": False},
                                   root / "data" / "kill_switch.json", inst) is True
    ok = _root(tmp_path, enabled=True, name="ok")
    assert rlb.kill_switch_engaged({"kill_switch": False},
                                   ok / "data" / "kill_switch.json", inst) is False
    assert rlb.kill_switch_engaged({"kill_switch": True},
                                   ok / "data" / "kill_switch.json", inst) is True
    _stop(ok, "VENUE", "kraken")
    assert rlb.kill_switch_engaged({"kill_switch": False},
                                   ok / "data" / "kill_switch.json", inst) is True


# ------------------------------------------------------------ the live loop

def test_live_loop_verdict_holds_on_a_scope_and_stops_on_global(tmp_path):
    import adaptive_apex.run_live_loop as rll
    gp = _root(tmp_path) / "data" / "kill_switch.json"
    no_sleep = lambda s: None                                     # noqa: E731

    def verdict():
        g = ksm.KillSwitch(str(gp)).check_settled(sleep=no_sleep)
        s = ksm.order_reading(gp, venue="kraken", instrument="BTC-USD",
                              include_global=False, sleep=no_sleep)
        return rll.switch_verdict(g, s)

    assert verdict() == "RUN"
    _stop(gp.parents[1], "INSTRUMENT", "BTC-USD")
    assert verdict() == "HOLD_SCOPE"
    gp.write_text(json.dumps({"enabled": False}))
    assert verdict() == "STOP"
    gp.write_text("{oops")                  # before: `not enabled` -> break, kept
    assert verdict() == "STOP"
    gp.unlink()
    assert verdict() == "STOP"


def test_live_loop_keeps_its_cl268_global_read_and_adds_the_scoped_one():
    src = (REPO / "adaptive_apex" / "run_live_loop.py").read_text(encoding="utf-8")
    assert "ks = kill_switch.check_settled()" in src
    assert "include_global=False" in src and "instrument=instrument.symbol" in src


# ------------------------------------------------------------ the census

#: Every entry point that can put an order (or a validate-only order) on a
#: venue, and must read the order reading before it. CL-885 (T2's
#: `_live_order`) joins this list when its fix lands.
SENDERS = ("adaptive_apex/run_live_loop.py", "adaptive_apex/run_live_bot.py",
           "scripts/loop_bars.py", "scripts/run_execution_probe.py")


@pytest.mark.parametrize("path", SENDERS)
def test_census_every_order_sender_reads_the_order_reading(path):
    tree = ast.parse((REPO / path).read_text(encoding="utf-8"))
    names = {n.attr if isinstance(n, ast.Attribute) else n.id
             for n in ast.walk(tree) if isinstance(n, (ast.Attribute, ast.Name))}
    assert "order_reading" in names, f"{path} sends orders and never reads order_reading"


# ------------------------------------------------------------ CL-885, T2's daily live edge

def _t2_world(tmp_path, monkeypatch):
    import scripts.t2_live_run as t2
    from adaptive_apex.runtime import money_path
    root = _root(tmp_path)
    real_paths = money_path.paths
    monkeypatch.setattr(money_path, "paths",
                        lambda mode="live", root_=None, **k: real_paths(mode, root=root))
    monkeypatch.setattr(money_path, "live_root_verdict", lambda *a, **k: {"ok": True})
    calls = []
    monkeypatch.setattr(t2, "_live_order_held",
                        lambda *a, **k: calls.append(a) or {"state": "SENT_STUB"})
    cls = next(iter(t2.VENUE_BY_CLASS))
    return t2, root, calls, cls, t2.VENUE_BY_CLASS[cls]


def test_twin_cl885_t2_sends_when_no_switch_stops(tmp_path, monkeypatch):
    t2, root, calls, cls, venue = _t2_world(tmp_path, monkeypatch)
    # F28 / CL-1085 (2026-12-23, A9): the strategy declares a stop rule (R-CL1085-1 F1); the switch is ON
    # by this file's fixture, so only the kill switch is being tested here.
    out = t2._live_order("ISUS", cls, 25.0, "S-X", "2026-11-19", stop_bps=200.0)
    assert out == {"state": "SENT_STUB"} and len(calls) == 1


@pytest.mark.parametrize("scope,sid", [("GLOBAL", None), ("VENUE", "VENUE"),
                                       ("INSTRUMENT", "ISUS"), ("STRATEGY", "S-X")])
def test_plant_cl885_t2_refuses_before_the_send_while_a_switch_stops(tmp_path, monkeypatch, scope, sid):
    t2, root, calls, cls, venue = _t2_world(tmp_path, monkeypatch)
    if scope == "GLOBAL":
        (root / "data" / "kill_switch.json").write_text(json.dumps({"enabled": False}))
    else:
        _stop(root, scope, venue if sid == "VENUE" else sid)
    out = t2._live_order("ISUS", cls, 25.0, "S-X", "2026-11-19")
    assert out["state"] == "REFUSED" and "kill switch" in out["why"].lower(), out
    assert scope in out["why"] or scope == "GLOBAL"
    assert calls == []


def test_census_t2_live_edge_reads_the_order_reading():
    test_census_every_order_sender_reads_the_order_reading("scripts/t2_live_run.py")
    test_census_every_order_sender_reads_the_order_reading("scripts/crypto_probe_run.py")
