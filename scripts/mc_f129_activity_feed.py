"""Gate for F129 / CL-514 (R-CL514-1, ledger addendum 1043): the activity section reads
its records, carries no strategy figure, and is dated by the data.

    py -3.14 scripts/mc_f129_activity_feed.py                 # the gate, on a planted world
    py -3.14 scripts/mc_f129_activity_feed.py --seed N        # plus a fresh seed's canary
    py -3.14 scripts/mc_f129_activity_feed.py --plant-metric  # a plant; RED is success
    py -3.14 scripts/mc_f129_activity_feed.py --live          # also print the real section
    py -3.14 scripts/mc_f129_activity_feed.py --record        # the dated record

THE GAP (R3). The one channel Hussain reads carried nothing about what the live release
is doing, though every part of it is measured inside the estate. What the mechanism does
that no check here requires: it says how far each record is behind, so a stopped loop
reads as stopped; it names a record that is missing or unreadable in place of a count; and
it reads a period by the word that saw a bar, which the reader's own last-row reduction
loses.

PRE-REGISTERED before the first run (research note research/R-F129-activity-feed.md §7).
There is no threshold or policy to tune, so the "world" is one planted estate, and the seed
moves the canary and the planted counts, never the rule. Every invariant reads the REAL
`activity.section`, `content.render_activity`, `telegram.handle` and `loop_alerts.cycle`:
  I0 TWIN       every line READ on the full world, each carrying its planted count
  I1 REMOVED    removing ANY record a line stands on takes that line off READ, naming the
                record, and leaves every line not standing on it byte-identical
  I2 CANARY     a recognisable value planted in EVERY metric field of EVERY store (and in
                strategy_metrics.json) appears nowhere in the rendered section
  I3 DATED      each line's day is its own store's; moving the caller's day moves no line's
                day and only the "behind" words; a stale stream says so, an old act does not
  I4 CORRUPT    an unparseable record reads UNREAD on its own line, others byte-identical
  I5 PERIOD     a period whose bar was seen by an earlier cycle reads by that word though
                its last row reads WAITING
  I6 DELIVERED  one cycle sends the digest AND the section, a second cycle neither; a failed
                section retries alone; /activity answers rendered; the body passes every
                content rule and fits one message
DECISION RULE: adopt as built iff I0-I6 hold, and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import activity as A          # noqa: E402
from adaptive_apex.alerts import content as C           # noqa: E402
from adaptive_apex.alerts import outbox as OB           # noqa: E402
from adaptive_apex.alerts import telegram as TG         # noqa: E402
from adaptive_apex.runtime import durable_replace as DR  # noqa: E402
from adaptive_apex.runtime.order_event_log import OrderEventLog, SUBMIT_INTENT   # noqa: E402

OUT = REPO / "artifacts" / "f129_activity_feed"
R24 = {
    "ratchet": "I1 tightens only: a new line in SOURCES is removed record by record the day it lands",
    "triangulation": "code (the readers run), vault (R-CL514-1 as ruled), research (the note's graded table)",
}
FIXED_SEEDS = (20261104, 7)
PLANTS = ("metric", "silent-zero", "clock", "last-row")
TARGET = {"metric": "I2", "silent-zero": "I1", "clock": "I3", "last-row": "I5"}

#: The record's newest day in the planted world. Deliberately NOT near any run's own
#: today: at first this was the day of writing, and the clock plant could not fire,
#: because a line dated by the machine's clock then read the planted day.
DAY = "2026-03-16"
LATER = "2026-11-20"        # a digest day well after it
#: The keys of every store that carry a strategy figure. All planted with the canary.
METRIC_KEYS = ("dev_psr", "g2_creation_score", "g2_sharpe", "kc1_ratio", "equity", "hold_px", "running_score",
               "index", "yield_per_cell", "index_value", "pool_yield_per_cell", "entry_price", "net", "cagr",
               "pf", "maxdd", "win", "sharpe", "toll_gate_share", "pass_rate")


def _w(root, rel, text):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    DR.write_text(p, text)


def _jl(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


def world(root, seed=FIXED_SEEDS[0]):
    """A whole planted estate. Returns (canary, the counts each line must show)."""
    rng = random.Random(seed)
    canary = f"{rng.randint(100000, 999999)}.{rng.randint(1000, 9999)}"
    m = {k: float(canary) for k in METRIC_KEYS}
    n_pass, n_fail = rng.randint(2, 6), rng.randint(7, 12)
    judged = dict(m, judgement="x", g1_state="FAILED", g1_doors={"sample_sufficiency": "FAILED"})
    passes = [dict(m, batch_id=f"BG-P{i}", strategy_id=f"S-P{i}", run_on=DAY, final_pass=True,
                   route="hold-premium", family="f", instrument="AAA.US") for i in range(n_pass)]
    fails = [dict(judged, batch_id=f"BG-F{i}", strategy_id=f"S-F{i}", run_on=DAY, final_pass=False,
                  family="f", instrument="BBB.US") for i in range(n_fail)]
    _w(root, A.PASSES_REL, _jl(passes))
    _w(root, A.FAILURES_REL, _jl(fails))
    n_cells = rng.randint(11, 30)
    _w(root, A.PROGRESS_REL, _jl([dict(m, cell=f"I{i % 4}.US@1d@eodhd", outcome="ok", t=f"{DAY}T01:00:00Z")
                                  for i in range(n_cells)]))
    _w(root, A.ALLOCATION_REL, _jl([dict(m, kind="plan", run_on=DAY, phase="2026-Q4", focus=["equity@1d"],
                                         arms={"equity@1d": dict(m, looks=1, finds=0, cells=1, role="x")},
                                         shadow={"arms": ["equity@1d"]})]))
    _w(root, A.GAPS_REL, json.dumps({"as_of": DAY, "kinds": {"MORE_HISTORY": {"cells_parked": 41, "instruments_parked": 5}}}))
    _w(root, A.POOL_REL, "")
    _w(root, A.RELEASES_REL, json.dumps({"current": "r1", "previous": None, "history": [
        {"act": "adopt", "on": "2026-10-01", "release_id": "r1", "by": "x"}]}))
    _w(root, A.LIVE_STATE_REL, json.dumps({"saved_ts": 1793750400.0, "state": {
        "lifecycle": dict(m, state="FLAT", symbol="BTC-USD"), "orders": {}}}))
    os.makedirs(os.path.dirname(os.path.join(root, A.ORDER_JOURNAL_REL)), exist_ok=True)
    OrderEventLog(os.path.join(root, A.ORDER_JOURNAL_REL)).append(
        SUBMIT_INTENT, ts_origin=f"{DAY}T01:00:00Z", durable=False, client_order_id="c1")
    _w(root, A.FABRIC_REL, _jl([{"recorded_on": DAY, "instrument": "AAA.US", "kind": "look"}]))
    _w(root, A.TARGETING_REL, json.dumps({"generated_on": DAY, "mode": "shadow", "rows": [
        dict(m, instrument="AAA.US", asset_class="equity")]}))
    n_paper = rng.randint(3, 8)
    _w(root, A.REGISTRY_REL, _jl([{"strategy_id": f"S-{i}", "verified_on": "2026-10-01"} for i in range(n_paper)]))
    _w(root, A.T0_REL, _jl([{"strategy_id": f"S-{i}", "verdict": "PARITY_OK", "checked_on": DAY} for i in range(n_paper)]))
    _w(root, A.T1_REL, _jl([dict(m, strategy_id=f"S-{i}", held=True, last_date=DAY, trades_this_step=1, bar_equity=[float(canary)])
                            for i in range(n_paper)]))
    _w(root, A.T2_REL, json.dumps({"as_of": DAY, "status": {
        f"S-{i}": dict(m, state="HOLDING_AT_T1", why="w", budget={"evidence": float(canary)}) for i in range(n_paper)}}))
    # I5's shape: each strategy's period saw a bar early and ends on a later cycle's WAITING
    tel = []
    for i in range(n_paper):
        for word in ("QUIET", "WAITING"):
            tel.append(dict(m, shape="period", strategy_id=f"S-{i}", period_end=DAY, exposure={"status": word},
                            bar_returns=[float(canary)]))
    _w(root, A.TELEMETRY_REL, _jl(tel))
    _w(root, "data/tester/strategy_metrics.json", json.dumps({"S-0": m}))
    # F43 / CL-1266: the "restated" line's record (consumed returns) and the one
    # daily cache file it compares against: the vendor restated DAY's close
    # after T1 booked it (95.0 then, 97.0 now), so exactly one return reads
    # restated. The cache file is not a SOURCES record and is never held out.
    _w(root, A.CONSUMED_REL, _jl([{"series": "AAA.US|1d", "date": DAY, "prev_date": "2026-03-13",
                                   "prev_value": 100.0, "value": 95.0, "trusted": True,
                                   "consumed_on": DAY}]))
    _w(root, "data/cache/AAA_US_daily.csv", "date,value\n2026-03-13,100.0\n" + DAY + ",97.0\n")
    return canary, {"restated": "1 of 1 consumed returns restated",
                    "created": f"{n_pass} new strategies passed, {n_fail} failed",
                    "funnel": f"{n_pass} passes (hold-premium {n_pass})",
                    "record": "0 judgements registered",
                    "hunt": "focus equity@1d", "cells": f"newest {n_cells} cells",
                    "prospecting": "targeting table 1 rows", "gaps": "MORE_HISTORY 41 cells on 5 instruments",
                    "release": "release r1, adopt 2026-10-01", "live_bot": "FLAT on BTC-USD",
                    "orders": "1 events on the journal", "admitted": f"{n_paper} strategies live",
                    "t0": f"PARITY_OK {n_paper}", "t1": f"{n_paper} in a position, {n_paper} paper trades",
                    "t2": f"HOLDING_AT_T1 {n_paper}", "exposure": f"QUIET {n_paper}", "learning": ""}


def _by_name(lines):
    return {ln.name: ln for ln in lines}


def _sections(root, day=DAY):
    return A.section(root, day=day)[0]


class _Sender:
    def __init__(self, fail_after=None):
        self.sent, self.fail_after = [], fail_after

    def send(self, text, silent=False, buttons=None):
        if self.fail_after is not None and len(self.sent) >= self.fail_after:
            return {"ok": False, "error": "planted refusal"}
        self.sent.append(text)
        return {"ok": True, "message_id": len(self.sent)}


def _cycle(la, root, sender, now):
    return la.cycle(root, now=now, day=DAY, hour=9, sender=sender, configured=True, sleep=lambda s: None,
                    secrets=[], poll=False, liveness={"tester": True})


def check(root, canary, expect):
    res = {}
    base = _sections(root)
    bn = _by_name(base)
    res["I0"] = all(ln.state == A.READ for ln in base) and all(expect[n] in bn[n].text for n in expect)
    res["_I0_misses"] = [n for n in expect if bn[n].state != A.READ or expect[n] not in bn[n].text]

    misses = []
    for name, _label, _b, rels in A.SOURCES:
        for rel in rels:
            p = os.path.join(root, rel)
            hold = p + ".held"
            shutil.move(p, hold)
            try:
                now = _by_name(_sections(root))
            finally:
                shutil.move(hold, p)
            named = now[name].state == A.ABSENT and rel in now[name].text
            if name == "learning":          # one record of eight: the line stands and names the gap
                named = "no record for" in now[name].text or now[name].state == A.ABSENT
            if not named:
                misses.append((name, rel, now[name].text[:120]))
            for other, _l, _bb, others in A.SOURCES:
                if rel not in others and other not in ("learning", "prospecting") and now[other].text != bn[other].text:
                    misses.append(("moved", other, rel))
    res["I1"], res["_I1_misses"] = not misses, misses

    text = C.render_activity([ln.text for ln in base], data_day=DAY)
    whole = canary.split(".")[0]
    res["I2"] = whole not in text
    res["_I2_at"] = [ln.name for ln in base if whole in ln.text]

    later = _by_name(_sections(root, day=LATER))
    days_same = all(later[n].day == bn[n].day for n in bn)
    only_behind = all(later[n].text.split(" [")[0] == bn[n].text.split(" [")[0] for n in bn)
    res["I3"] = (days_same and only_behind and bn["t2"].day == DAY and bn["release"].day == "2026-10-01"
                 and "days behind" in later["t2"].text and "days behind" not in later["release"].text
                 and "days behind" not in bn["t2"].text)

    bad = []
    for name, rel in (("t2", A.T2_REL), ("gaps", A.GAPS_REL), ("live_bot", A.LIVE_STATE_REL)):
        p = os.path.join(root, rel)
        keep = Path(p).read_text(encoding="utf-8")
        DR.write_text(p, "{not json")
        try:
            now = _by_name(_sections(root))
        finally:
            DR.write_text(p, keep)
        if now[name].state != A.UNREAD or any(now[o].text != bn[o].text for o in bn if o != name):
            bad.append(name)
    res["I4"], res["_I4_misses"] = not bad, bad

    res["I5"] = "QUIET" in bn["exposure"].text and "WAITING" not in bn["exposure"].text

    res["I6"], res["_I6_note"] = _delivered(root, canary)
    return res


def _delivered(root, canary):
    import importlib
    la = importlib.import_module("scripts.loop_alerts")
    d = tempfile.mkdtemp(prefix="f129-")
    try:
        shutil.copytree(os.path.join(root, "data"), os.path.join(d, "data"))
        s = _Sender()
        s1 = _cycle(la, d, s, 1793800000.0)
        if not (s1.get("digest") == "sent" and s1.get("activity") == "sent"):
            return False, f"first cycle {s1.get('digest')}/{s1.get('activity')}"
        s2 = _cycle(la, d, s, 1793800100.0)
        heads = [t for t in s.sent if "AMOS activity" in t or "AMOS digest" in t]
        if s2.get("digest") is not None or s2.get("activity") is not None or len(heads) != 2:
            return False, "a second cycle sent the digest or the section again"
        d2 = tempfile.mkdtemp(prefix="f129-")
        try:
            shutil.copytree(os.path.join(root, "data"), os.path.join(d2, "data"))
            bad = _Sender(fail_after=1)
            s3 = _cycle(la, d2, bad, 1793800000.0)
            if s3.get("activity") != "failed":
                return False, f"a refused section read {s3.get('activity')}"
            again = _Sender()
            s4 = _cycle(la, d2, again, 1793800100.0)
            if s4.get("digest") is not None or s4.get("activity") != "sent" or any("AMOS digest" in t for t in again.sent):
                return False, "a retried section re-sent the digest"
        finally:
            shutil.rmtree(d2, ignore_errors=True)
        msg = {"message": {"chat": {"id": 1}, "text": "/activity"}}
        r = TG.handle(msg, root=root, now=1793800000.0, day=DAY, chat_id="1", daemon_alive=None, states={},
                      heartbeat_age_s=None)
        if not (r and r.html and "AMOS activity" in r.text):
            return False, "/activity did not answer rendered"
        if C.violations(r.text, []) or len(r.text) > C.MAX_LEN:
            return False, "the body failed a content rule or the limit"
        if "/activity" not in TG.READ_ONLY_COMMANDS:
            return False, "/activity is not listed"
        return True, "ok"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def apply_plant(plant):
    """Each plant is the defect its invariant exists for, patched into the real module."""
    if plant == "metric":                   # a line reads T1's equity
        orig = A._t1

        def leaky(root):
            text, day = orig(root)
            row = A._jsonl(root, A.T1_REL)[-1]
            return f"{text}, equity {row['equity']}", day
        A.SOURCES = tuple((n, l, leaky if n == "t1" else b, r) for n, l, b, r in A.SOURCES)
    elif plant == "silent-zero":            # a missing record reads as a count of nothing
        orig = A._t2

        def zero(root):
            try:
                return orig(root)
            except A._Absent:
                return "0 strategies", DAY
        A.SOURCES = tuple((n, l, zero if n == "t2" else b, r) for n, l, b, r in A.SOURCES)
    elif plant == "clock":                  # a line dated by the clock, not its record
        orig = A._t2

        def clocked(root):
            import datetime as dt
            return orig(root)[0], dt.date.today().isoformat()
        A.SOURCES = tuple((n, l, clocked if n == "t2" else b, r) for n, l, b, r in A.SOURCES)
    elif plant == "last-row":               # the period read by its last row
        def last_row(root):
            rows = [r for r in A._jsonl(root, A.TELEMETRY_REL) if r.get("shape") == "period"]
            return f"last word {rows[-1]['exposure']['status']}", rows[-1]["period_end"]
        A.SOURCES = tuple((n, l, last_row if n == "exposure" else b, r) for n, l, b, r in A.SOURCES)


def run(seeds, plant=None):
    if plant:
        apply_plant(plant)
    out = {"seeds": list(seeds), "per_seed": {}, "invariants": {}}
    for seed in seeds:
        d = tempfile.mkdtemp(prefix="f129-")
        try:
            canary, expect = world(d, seed)
            out["per_seed"][seed] = check(d, canary, expect)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    for k in ("I0", "I1", "I2", "I3", "I4", "I5", "I6"):
        out["invariants"][k] = all(s[k] for s in out["per_seed"].values())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--live", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is not None:
        fired = not inv[TARGET[plant]]
        print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]} ({len(seeds)} seeds ran)")
        return 0 if fired else 1
    if args.live:
        lines, data_day = A.section(str(REPO), day=args.live and DAY)
        print(C.render_activity([ln.text for ln in lines], data_day=data_day))
    green = all(inv.values())
    print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
          + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items()) + f"; {len(seeds)} seeds ran)")
    if args.record and green:
        from adaptive_apex.governance.gate_report import write_record
        tag = "_".join(str(s) for s in seeds)
        print("record:", write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                                      OUT / f"gate_seeds_{tag}.json"))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
