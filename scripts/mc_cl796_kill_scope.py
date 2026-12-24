"""MC gate for F204 / CL-796 and CL-886: does the bar loop's per-order kill
reading hold EXACTLY the orders a stop names, and would each earlier shape
have failed?

Pre-registered in research/R-CL796-kill-scope-consumers.md, section
"Pre-registration (step 13)", before this file was written. In short:

A world is a fresh root: a GLOBAL switch (enabled 0.85, else written false,
missing or corrupted), 4 strategies, 3 venues, 5 instruments, and per scope id
a switch file with probability 0.25 (stopped 0.6, re-armed 0.25, corrupted
0.15) written under a random WRITER spelling; then 6 intents. Truth: held iff
GLOBAL stops or a switch matching the intent's identity stops or is corrupted.

ARMS, on the same world:
  SHIP  the shipped path: scripts/loop_bars.py `_kill_switch(root)` read per
        intent by `order_step`, into `bar_orders.preflight`
  P1    the HEAD shape: GLOBAL only, read from the root
  P2    CL-886's shape: GLOBAL only, read from the cwd (a different switch)
  P3    the reading with no key spelling (venue, instrument and strategy keys
        exactly as the order carries them)

  H1  SHIP false-pass = 0 in every world.
  H2  SHIP false-hold = 0 in every world.
  H3  P1 and P3 false-pass rates > 0.02; P2 error rate > 0.02 (each plant RED).

Run: py -3.14 scripts/mc_cl796_kill_scope.py [--seed N ...]

Dated note, 2026-12-24 (F204 / CL-1667, session A6, research/R-CL1667-kill-gate-world.md):
three order-path gates ruled after this gate was written hold an order for reasons of their
own, and the world gave none of them its precondition, so every arm read 0.4406 false-hold and
0 false-pass (H2 RED, H3's plants blinded): the bar loop's live stop switch (F28 / CL-1085,
R-CL1085-1, addendum 1911: OFF, every live ENTRY refused), an exit's filled quantity (F268 /
CL-1180) and the pilot envelope (F268 / CL-1168). The world now carries each precondition
exactly as the consumer tests do (tests/test_cl796_kill_scope_consumers.py: the switch read ON,
a stop declared, the ruled envelope file under the root) plus a filled quantity per open
position; H1-H3, their thresholds and the seeds are unchanged. W0 (new): a hold whose reasons
name any gate other than the kill switch makes the world INVALID and the gate fails naming
that gate, so the next ruled gate on this path reads as itself, never as kill over-blocking.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import scripts.loop_bars as lb  # noqa: E402
from adaptive_apex.runtime import bar_orders as bo  # noqa: E402
from adaptive_apex.runtime import kill_switch as ksm  # noqa: E402

R24 = {
    "red": [
        "P1: GLOBAL only from the root (HEAD's shape) sends orders a scoped stop names; H3 needs > 0.02.",
        "P2: GLOBAL only from the cwd (CL-886) holds or sends by the wrong file; H3 needs > 0.02.",
        "P3: scoped reads with raw keys miss a stop written under another spelling; H3 needs > 0.02.",
    ],
    "green": [
        "SHIP on the same worlds: H1 no false pass and H2 no false hold, in every world of every seed.",
    ],
    "same_path": (
        "One root per world; SHIP is the shipped order_step with lb._kill_switch(root); the plants differ only "
        "in the reading handed to the same order_step."),
    "seeds": {
        "fixed": [796, 20261119],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: All chosen a priori (pre-registration): they put every combination in every seed.
P_GLOBAL_OK = 0.85
P_FILE = 0.25
P_STATE = (("stopped", 0.6), ("rearmed", 0.25), ("corrupted", 0.15))
STRATEGIES = ("S-A", "S-B", "S-C", "S-D")
VENUES = ("kraken", "ibkr", "binance")
INSTRUMENTS = ("BTC-USD.CC", "ETH-USD.CC", "AMD.US", "EURUSD.FOREX", "ISUS")
INTENTS = 6
#: CL-1667: each strategy's declared stop and dry order, as a READY T2 record carries them, and the
#: ruled pilot envelope (the CL-796 consumer tests' values); chosen a priori, they only satisfy the
#: gates W0 names and are never compared with anything.
STOP_BPS = 150.0
NOTIONAL_GBP = 10.0
FILLED_QTY = 0.001
ENVELOPE = {"pilot_notional_gbp": 25.0, "max_concurrent_pilots": 40, "pilot_capital_ceiling_gbp": 1000.0}
KILL_REASON = "kill switch:"
WORLDS = 600
CLOSE = dt.datetime(2026, 11, 19, 15, 0, tzinfo=dt.timezone.utc)


def _pick(rng, pairs):
    x, acc = rng.random(), 0.0
    for v, p in pairs:
        acc += p
        if x < acc:
            return v
    return pairs[-1][0]


def _write(path: Path, state: str) -> None:
    path.write_text({"stopped": '{"enabled": false}', "rearmed": '{"enabled": true}',
                     "corrupted": "{oops"}[state], encoding="utf-8")


def _writer_spelling(rng, scope, sid):
    if scope == "VENUE":
        return rng.choice((sid, sid.upper(), sid.capitalize()))
    if scope == "INSTRUMENT":
        return rng.choice((sid, sid.rsplit(".", 1)[0])) if "." in sid else sid
    return sid


def world(rng, root: Path):
    data = root / "data"
    data.mkdir(parents=True)
    # CL-1667 / CL-1168: the ruled pilot envelope, as a real root carries it
    (data / "tester").mkdir()
    (data / "tester" / "t2_envelope_v1.json").write_text(json.dumps(ENVELOPE), encoding="utf-8")
    gp = data / "kill_switch.json"
    g = "ok" if rng.random() < P_GLOBAL_OK else rng.choice(("false", "missing", "corrupted"))
    if g == "ok":
        gp.write_text('{"enabled": true}', encoding="utf-8")
    elif g == "false":
        gp.write_text('{"enabled": false}', encoding="utf-8")
    elif g == "corrupted":
        gp.write_text("{oops", encoding="utf-8")
    stops = {}                                    # (scope, identity) -> state
    for scope, ids in (("VENUE", VENUES), ("INSTRUMENT", INSTRUMENTS), ("STRATEGY", STRATEGIES)):
        for sid in ids:
            if rng.random() < P_FILE:
                st = _pick(rng, P_STATE)
                spelled = _writer_spelling(rng, scope, sid)
                # a writer builds the switch as KillSwitch names it, beside GLOBAL,
                # WITHOUT the reader's normalisation (the plant P3 reads the same way)
                key = f"{scope}_{spelled}"
                _write(data / f"kill_switch_{ksm._sanitize_scope_key(key)}.json", st)
                stops[(scope, sid)] = st
    decs = []
    for k in range(INTENTS):
        sid, venue, inst = rng.choice(STRATEGIES), rng.choice(VENUES), rng.choice(INSTRUMENTS)
        decs.append({"module": "shadow_decision", "strategy_id": f"{sid}|{inst}#{k}",
                     "decision": rng.choice((0, 1)) ^ 1, "venue": venue, "symbol": inst,
                     "decided": CLOSE.isoformat(), "bar_close": CLOSE.isoformat(),
                     "broker_close": 1.0})
    held_prior = {d["strategy_id"]: (1 - d["decision"]) for d in decs}
    truth = {}
    for d in decs:
        s = d["strategy_id"].split("|", 1)[0]
        named = [stops.get(("VENUE", d["venue"])), stops.get(("INSTRUMENT", d["symbol"])),
                 stops.get(("STRATEGY", s))]
        truth[d["strategy_id"]] = g != "ok" or any(x in ("stopped", "corrupted") for x in named)
    return gp, decs, held_prior, truth


def _raw_reading(gp):
    """P3: the scoped reads with the order's keys exactly as carried."""
    def reading(it):
        targets = [ksm.KillSwitch(str(gp))]
        for scope, sid in (("VENUE", it.venue), ("INSTRUMENT", it.symbol),
                           ("STRATEGY", it.strategy_id)):
            targets.append(ksm.KillSwitch(str(gp.parent / f"kill_switch_{ksm._sanitize_scope_key(scope + '_' + sid)}.json"),
                                          scope=scope, scope_id=sid))
        for t in targets:
            r = t.check_settled(sleep=lambda s: None)
            if not r["enabled"] or r["fail_closed"]:
                return r
        return {"enabled": True, "fail_closed": False, "status": "OK"}
    return reading


def _held(root, decs, prior, reading):
    # CL-1667: a READY record declares its stop (CL-1085) and dry order; an open position
    # carries the quantity its entry filled (CL-1180)
    ready = {"status": {d["strategy_id"].split("|", 1)[0]: {
        "state": bo.T2_READY, "stop_bps": STOP_BPS, "dry_order": {"notional_gbp": NOTIONAL_GBP}}
        for d in decs}}
    qty = {k: FILLED_QTY for k, v in prior.items() if v == 1}
    rows = lb.order_step(root, decs, {"position": dict(prior), "live_qty": qty}, live_act=True,
                         t2_status=ready, kill_switch=reading,
                         live_root_verdict={"ok": True}, send=lambda p: [])
    held = {r["strategy_id"]: r["state"] == bo.HELD for r in rows if r["module"] == "order"}
    foreign = [x for r in rows if r["module"] == "order" and r["state"] == bo.HELD
               for x in r["reasons"] if not str(x).startswith(KILL_REASON)]
    return held, foreign


def _switch_on(sender, path=None):
    """CL-1667: the bar loop's live stop switch read ON for the gate's worlds, as the consumer
    tests read it; the switch itself is tested in tests/test_cl1085_live_stops.py."""
    from adaptive_apex.runtime import live_stops
    return live_stops.Switch(sender, True, "gate: ON (mc_cl796, CL-1667)")


def run(seed: int, worlds=None) -> dict:
    worlds = WORLDS if worlds is None else int(worlds)   # read at call time, so a test may shrink it
    rng = random.Random(seed)
    tally = {a: {"n": 0, "false_pass": 0, "false_hold": 0} for a in ("SHIP", "P1", "P2", "P3")}
    fails = []
    foreign_n, foreign_why = 0, {}
    here = os.getcwd()
    from adaptive_apex.runtime import live_stops
    real_switch = live_stops.read_switch
    live_stops.read_switch = _switch_on
    # the ruled 0.3 s re-read (CL-268) is SLEPT by `kill_switch.time.sleep`;
    # the gate keeps the re-read and skips only the wait, for every arm alike
    real_time = ksm.time
    ksm.time = types.SimpleNamespace(sleep=lambda s: None)
    with tempfile.TemporaryDirectory() as td:
        cwd = Path(td) / "cwd"
        (cwd / "data").mkdir(parents=True)
        try:
            for w in range(worlds):
                root = Path(td) / f"w{w}"
                gp, decs, prior, truth = world(rng, root)
                # P2's cwd switch: the opposite of the root's GLOBAL reading
                g_ok = ksm.KillSwitch(str(gp)).check()["enabled"]
                (cwd / "data" / "kill_switch.json").write_text(
                    '{"enabled": %s}' % ("false" if g_ok else "true"), encoding="utf-8")
                os.chdir(cwd)
                sleep0 = lambda s: None                            # noqa: E731
                arms = {
                    "SHIP": lb._kill_switch(root),
                    "P1": ksm.KillSwitch(str(gp)).check_settled(sleep=sleep0),
                    "P2": ksm.KillSwitch().check_settled(sleep=sleep0),
                    "P3": _raw_reading(gp),
                }
                for arm, reading in arms.items():
                    held, foreign = _held(root, decs, prior, reading)
                    foreign_n += len(foreign)
                    for x in foreign:
                        foreign_why[str(x)[:100]] = foreign_why.get(str(x)[:100], 0) + 1
                    for sid, want in truth.items():
                        got = held[sid]
                        t = tally[arm]
                        t["n"] += 1
                        t["false_pass"] += int(want and not got)
                        t["false_hold"] += int(got and not want)
                        if arm == "SHIP" and got != want:
                            fails.append(f"world {w} {sid}: truth held={want}, SHIP held={got}")
        finally:
            os.chdir(here)
            ksm.time = real_time
            live_stops.read_switch = real_switch
    rate = {a: {"false_pass": t["false_pass"] / t["n"], "false_hold": t["false_hold"] / t["n"]}
            for a, t in tally.items()}
    head = []
    if foreign_n:
        top = sorted(foreign_why.items(), key=lambda kv: -kv[1])[:3]
        head.append(f"W0: world INVALID: {foreign_n} hold reason(s) name a gate other than the kill "
                    f"switch, so H1-H3 do not measure the kill reading: {top}")
    if tally["SHIP"]["false_pass"]:
        head.append(f"H1: SHIP sent {tally['SHIP']['false_pass']} held order(s)")
    if tally["SHIP"]["false_hold"]:
        head.append(f"H2: SHIP held {tally['SHIP']['false_hold']} order(s) no stop names")
    for arm in ("P1", "P3"):
        if not rate[arm]["false_pass"] > 0.02:
            head.append(f"H3: plant {arm} false-pass {rate[arm]['false_pass']:.4f}, not RED")
    p2 = rate["P2"]["false_pass"] + rate["P2"]["false_hold"]
    if not p2 > 0.02:
        head.append(f"H3: plant P2 error {p2:.4f}, not RED")
    # CL-1667: the invariant lines first, so a long world list never cuts them off
    fails = head + fails
    return {"seed": seed, "worlds": worlds, "foreign_holds": foreign_n, "intents": tally["SHIP"]["n"],
            "tally": tally, "rates": {a: {k: round(v, 4) for k, v in r.items()}
                                      for a, r in rate.items()},
            "fails": fails[:20], "PASS": not fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        v = run(s)
        print(json.dumps(v, sort_keys=True))
        ok &= v["PASS"]
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
