"""R-CL1085-1, step 1: what the stores and the shipped code say about wiring E3 and H3 into the
live order path. Read-only; prints to stdout (a research script may not write a file).

Usage:  py -3.14 research/cl1085/measure_step1.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
"""
from __future__ import annotations

import argparse
import ast
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)


def _src(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def stores(live):
    print("== M1. Exposure on the live stores ==")
    j = os.path.join(live, "data", "live", "order_events.jsonl")
    print(f"order journal {j}: {'EXISTS' if os.path.exists(j) else 'ABSENT (no live order ever journaled)'}")
    st = json.load(open(os.path.join(live, "data", "live_state.json"), encoding="utf-8"))
    lc = st["state"]["lifecycle"]
    import datetime as dt
    saved = dt.datetime.fromtimestamp(st["saved_ts"], dt.timezone.utc).date()
    print(f"LiveBot state: saved {saved}, lifecycle {lc['state']}, quantity {lc['quantity']}, "
          f"stop_price {lc['stop_price']}, symbol {lc['symbol']}")
    t2 = json.load(open(os.path.join(live, "data", "tester", "t2_status.json"), encoding="utf-8"))
    c = collections.Counter(v.get("state") for v in t2["status"].values())
    print(f"T2 status as_of {t2['as_of']}: {dict(c)} (n={sum(c.values())})")
    ks = json.load(open(os.path.join(live, "data", "kill_switch.json"), encoding="utf-8"))
    print(f"kill_switch.json: {ks}")


def code():
    print("\n== M2. The live code today ==")
    lb = _src("adaptive_apex/runtime/live_bot.py")
    tree = ast.parse(lb)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "attr", "") == "on_entry_filled"]
    for n in calls:
        kws = sorted(k.arg for k in n.keywords)
        print(f"live_bot.py:{n.lineno} on_entry_filled keywords {kws} -> stop_bps passed: {'stop_bps' in kws}")
    for mod in ("exit_plan", "operator_flatten"):
        users = []
        for base in ("adaptive_apex", "scripts", "tools"):
            for dp, _, fs in os.walk(os.path.join(ROOT, base)):
                for f in fs:
                    if f.endswith(".py") and f != f"{mod}.py":
                        p = os.path.join(dp, f)
                        if f"runtime.{mod}" in open(p, encoding="utf-8", errors="replace").read():
                            users.append(os.path.relpath(p, ROOT).replace("\\", "/"))
        print(f"importers of runtime/{mod}.py in adaptive_apex/scripts/tools: {users or 'NONE'}")
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    for t in ("MKT", "LIMIT", "STOP_LOSS", "stop-loss"):
        try:
            r = LiveKrakenAdapter._to_kraken_order_type(None, t)
            print(f"Kraken adapter order type {t!r} -> {r!r}")
        except ValueError as exc:
            print(f"Kraken adapter order type {t!r} -> REFUSED ({str(exc)[:70]}...)")
    from adaptive_apex.runtime import bar_orders
    import dataclasses
    print(f"bar_orders.Intent fields: {[f.name for f in dataclasses.fields(bar_orders.Intent)]} "
          f"(no stop level field)")
    t2 = _src("scripts/t2_live_run.py")
    print(f"t2_live_run.py: build_exit_order calls {t2.count('build_exit_order(')}, "
          f"'stop_bps' mentions {t2.count('stop_bps')}")


def stop_rules():
    print("\n== M3. Which live alphas carry a stop rule (0.0 is the NO-TRADE branch in trend_breakout and mean_reversion, and ema_regime_v3 says stops are 'not meaningful') ==")
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config", "system.yaml"), encoding="utf-8"))
    print(f"config strategy.active = {cfg['strategy']['active']}; available = {cfg['strategy']['available']}")
    from adaptive_apex.alpha.registry import get_strategy_class
    for name in cfg["strategy"]["available"]:
        cls = get_strategy_class(name)
        f = sys.modules[cls.__module__].__file__
        s = open(f, encoding="utf-8").read()
        print(f"  {name}: {os.path.basename(f)}: 'stop_bps=0.0' x{s.count('stop_bps=0.0')}, "
              f"'stop_bps=self.stop_bps' x{s.count('stop_bps=self.stop_bps')}, "
              f"'min_stop_bps' x{s.count('min_stop_bps')}")
    from adaptive_apex.runtime import exit_plan
    print(f"exit_plan.entry_permitted(None) = {exit_plan.entry_permitted(None)[0]}; "
          f"(0.0) = {exit_plan.entry_permitted(0.0)[0]}")
    from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager  # noqa: F401
    ep = 100.0
    print(f"live_lifecycle: stop_bps=0.0 at entry {ep} gives stop_price {ep * (1 - 0.0 / 1e4)} "
          f"(= the entry price, a positive level that entry_permitted would accept)")


def cancel_paths():
    print("\n== M4. The cancel-everything paths, run on a booked protective stop ==")
    from adaptive_apex.runtime.tradeability import orders_to_cancel
    stop = {"order_id": "STOP-1", "symbol": "BTC-USD", "status": "WORKING", "side": "SELL",
            "order_type": "STOP_LOSS"}
    entry = {"order_id": "ENT-1", "symbol": "BTC-USD", "status": "WORKING", "side": "BUY"}
    v = orders_to_cancel([stop, entry], "BTC-USD", "halt:kill")
    print(f"tradeability.orders_to_cancel (used by halt_and_cancel and the suspension response): "
          f"cancels {[x.order_id for x in v]}")
    from adaptive_apex.runtime.venue_guard import DeadMan
    from adaptive_apex.runtime import exit_plan
    dm = DeadMan()
    print(f"venue_guard.DeadMan.plan(entry_resting=True) = {dm.plan(entry_resting=True)} "
          f"(LiveBot.venue_heartbeat passes resting = any open order in the book, so a BOOKED stop arms it)")
    print(f"exit_plan.deadman_timeout(entry_resting=False, stop_resting=True, armed=False) = "
          f"{exit_plan.deadman_timeout(entry_resting=False, stop_resting=True, armed=False)}")
    lb = _src("adaptive_apex/runtime/live_bot.py")
    print(f"venue_heartbeat reads 'resting = bool(self.order_book.open_orders())': "
          f"{'resting = bool(self.order_book.open_orders())' in lb}")
    rl = _src("adaptive_apex/run_live_loop.py")
    print(f"run_live_loop: halt_and_cancel on every non-RUN verdict: {'bot.halt_and_cancel(' in rl}")
    from adaptive_apex.runtime import operator_flatten as of
    p = of.plan_operator_flatten(kill_engaged=True, operator="op", reason="r", symbol="BTC-USD",
                                 venue_positions={"BTC-USD": 0.01})
    print(f"operator_flatten needs kill_engaged=True: ok={p.ok}; with False: "
          f"{of.plan_operator_flatten(kill_engaged=False, operator='op', reason='r', symbol='BTC-USD', venue_positions={'BTC-USD': 0.01}).refused}")
    print("=> on today's code, the H3 door's precondition (kill engaged) is the state in which "
          "halt_and_cancel has already pulled the protective stop")


def restart():
    print("\n== M5. What a restart carries ==")
    lb = _src("adaptive_apex/runtime/live_bot.py")
    for key in ("stop_price", "exit_order_id", "_mark_non_terminal_orders_unknown"):
        print(f"live_bot.py mentions {key!r}: {lb.count(key)}")
    print("snapshot_state carries lifecycle.stop_price (a level) and the order book; no stop ORDER "
          "state (RESTING/CANCEL_SENT) exists to carry, since no stop is ever sent")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    a = ap.parse_args()
    stores(a.live)
    code()
    stop_rules()
    cancel_paths()
    restart()
