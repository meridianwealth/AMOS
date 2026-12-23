"""F23's gate: the testing engine's live order path, measured through the REAL bot.

Cluster F23-TESTING-ENGINE-LOG (CL-64, CL-67, CL-68, CL-70, CL-71, CL-73);
research `research/R-F23-testing-engine-log.md`. Five arenas, each the
MECHANISM'S claim measured against the estate's own prior figure (the
addendum that measured the estate), with plants that must go RED and healthy
twins that must stay quiet on the same path.

  races      the order-race alphabet (`order_race_harness.EVENTS`) through the
             real `LiveBot`, exhaustively to length 6, on two venues: the
             harness's `ScriptedVenue` (which cannot be asked by client id)
             and `KrakenVenue` below — the scripted venue given the surface
             Kraken DOCUMENTS (client ids echoed and looked up; `cl_ord_id`
             unique over OPEN orders only). Settled with the production
             cadence's TWO reconciles (K = 2), and with the harness's own one.
  faults     addendum 449's fault mix at submit, as Kraken's own error
             strings, 300 worlds x 200 ticks: stall share, orphaned venue
             quantity, double sends, adoptions, refusals without a latch.
  dark       links that drop while an entry rests: the venue fills a resting
             order unattended unless its dead-man's timer has cancelled it.
             Mode windows: maintenance / cancel_only refuse with no latch.
  journal    the five troubleshooting questions (addendum 450) asked of the
             new order-event log, the crash between intent and reply, and a
             torn last line.
  precision  CL-68: the tester's re-read precision gate, stopped at z=1.96
             (the estate) against z=2.576 (`promotion_judge.STOP_Z`).

The rates are a priori and stated (addendum 449's, reused so the arms are
comparable); the MC ranks policies, it predicts no live frequency.

DETERMINISM: every world from `random.Random(seed)`; run twice and diff.
Writes only `artifacts/mc_f23_testing_engine.json` and files inside a
temporary directory it deletes.

Usage:  py -3.14 scripts/mc_f23_testing_engine.py [--seed N] [--quick]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution.venue_errors import kraken_error, SUBMIT  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import order_race_harness as h  # noqa: E402
from adaptive_apex.runtime.live_bot import LiveBot  # noqa: E402
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager  # noqa: E402
from adaptive_apex.runtime.live_position_state import LivePositionState  # noqa: E402
from adaptive_apex.runtime.live_risk import LiveRiskManager  # noqa: E402
from adaptive_apex.runtime.reconciler import PerIdentityReconciler  # noqa: E402
from adaptive_apex.testing.promotion_judge import STOP_Z  # noqa: E402

OUT = os.path.join(REPO, "artifacts", "mc_f23_testing_engine.json")

R24 = {
    "red": [
        "--plant-retry-same-id: an AMBIGUOUS submit resent at once under the same cl_ord_id (449's arm) — Kraken dedupes OPEN orders only, so a filled first order is doubled",
        "--plant-consulted-is-agreed: the gate cleared on any completed reconcile (447 F3) — a second order goes out over the one the venue kept",
        "--plant-no-deadman: the venue's dead-man timer never armed — resting entries fill while the link is dark",
        "--plant-stop-at-95: the precision gate stopped at z=1.96 — the certified claim is premature in most worlds",
        "--plant-no-journal: the in-memory journal (DecisionJournal) — a crash between intent and reply loses the decision",
    ],
    "green": [
        "races on KrakenVenue with K=2 settle: 0 strict double sends, 0 STUCK, 0 REWOUND",
        "faults arena: 0 orphaned venue quantity, 0 double sends, permanent refusals latch nothing",
        "dark arena with the dead-man armed: unattended fills only inside the 60 s window",
        "precision at z=2.576: certified claim holds >= 0.95 on normal, t3 and skewed shortfalls",
        "journal: all five questions answerable for every incident; crash between intent and reply recovered",
    ],
    "same_path": "the real LiveBot (live_bot.py) and the real order book, lifecycle, reconciler and journal on the same seeded worlds; plants change one guard each",
    "seeds": {"fixed": [20261007, 20260930], "fresh": "the run day"},
}

QTY = h.QUANTITY


# ============================================================ the Kraken venue
class KrakenVenue(h.ScriptedVenue):
    """`ScriptedVenue` given what Kraken DOCUMENTS: the client id is stored
    and echoed, OpenOrders/ClosedOrders filter by it, and it is unique over
    OPEN orders only ("Kraken verifies `cl_ord_id` uniqueness across open
    orders for each client")."""

    def __init__(self):
        super().__init__()
        self.cl = {}                    # venue order id -> cl_ord_id
        self.dedupe_refused = 0
        self.fault = None               # set per submit by the faults arena
        self.mode = "online"
        self.last_heartbeat = None
        self.deadman_timeout_ticks = None
        self.status_calls = 0

    def submit_order(self, order_request):
        cid = order_request.get("client_order_id")
        if cid and any(self.cl.get(o) == cid and self.orders[o]["status"] == "OPEN"
                       for o in self.orders):
            self.dedupe_refused += 1
            raise kraken_error(["EOrder:Duplicate order"], SUBMIT)
        f, self.fault = self.fault, None
        if f in ("rate_limit", "funds", "malformed", "unavailable_refused"):
            code = {"rate_limit": "EAPI:Rate limit exceeded",
                    "funds": "EOrder:Insufficient funds",
                    "malformed": "EGeneral:Invalid arguments",
                    "unavailable_refused": "EService:Unavailable"}[f]
            raise kraken_error([code], SUBMIT)
        lose = f in ("timeout_after_accept", "unavailable_after_accept")
        if lose:
            self._lose_next_submit = True
        try:
            r = super().submit_order(order_request)
        except RuntimeError:
            oid = f"V{self._seq}"
            self.cl[oid] = cid
            code = "TRANSPORT:Timeout" if f == "timeout_after_accept" else "EService:Unavailable"
            raise kraken_error([code], SUBMIT)
        self.cl[r["order_id"]] = cid
        return r

    def get_order_status(self, order_id):
        st = super().get_order_status(order_id)
        st["client_order_id"] = self.cl.get(order_id)
        return st

    def list_open_orders(self, symbol=None):
        rows = super().list_open_orders(symbol)
        for r in rows:
            r["client_order_id"] = self.cl.get(r["order_id"])
        return rows

    def find_order_by_client_id(self, cid):
        for oid, c in self.cl.items():
            if c == cid:
                return self.get_order_status(oid)
        return None

    def system_status(self):
        self.status_calls += 1
        return {"status": self.mode}

    def server_time(self):
        """The venue's clock: 5 s a tick (the runner's poll), the SAME clock
        the bot is given — a verified skew of zero, so the deadline proof is
        exercised as production would exercise it."""
        return 1_000_000.0 + 5.0 * self.tick

    def cancel_all_orders_after(self, timeout_s):
        self.last_heartbeat = self.tick
        self.deadman_timeout_ticks = (timeout_s // 5) if timeout_s else None
        return {}

    def deadman_fires(self):
        if self.deadman_timeout_ticks is None or self.last_heartbeat is None:
            return 0
        if self.tick - self.last_heartbeat > self.deadman_timeout_ticks:
            n = 0
            for o in self.orders.values():
                if o["status"] == "OPEN":
                    o["status"] = "CANCELLED"
                    n += 1
            self.deadman_timeout_ticks = None
            return n
        return 0


# ============================================================ arena: races
SETTLE_K2 = (h.POLL, h.RECONCILE, h.POLL, h.RECONCILE, h.POLL)


def _strict_double(r) -> bool:
    return r.venue_qty > QTY + 1e-12


def races(max_len: int, plants: dict) -> dict:
    out = {}
    original = h.ScriptedVenue
    try:
        for venue_name, cls in (("scripted", original), ("kraken", KrakenVenue)):
            h.ScriptedVenue = cls
            for settle_name, settle in (("harness_K1", None), ("production_K2", SETTLE_K2)):
                counts, strict = {}, 0
                first = {}
                for s in h.enumerate_schedules(max_len):
                    sched = tuple(s) + (settle or ())
                    r = h.run_schedule(sched, h.Plants(), settle=settle is None)
                    counts[r.outcome] = counts.get(r.outcome, 0) + 1
                    first.setdefault(r.outcome, " ".join(s))
                    if _strict_double(r):
                        strict += 1
                out[f"{venue_name}/{settle_name}"] = {
                    "counts": counts, "strict_double_send": strict, "first": first}
    finally:
        h.ScriptedVenue = original
    # plant: the gate cleared on any reconcile (447 F3). Run on the harness's
    # OWN venue, which cannot be asked by client id: on the Kraken-faithful
    # venue the id lookup answers the lost order before any reconcile, so the
    # plant found nothing to clear there (its first full run read RED for
    # that reason, 2026-10-07). The held gate is the guard a venue WITHOUT
    # id lookup depends on — plant and twin both on that venue.
    sched = (h.LOST_SUBMIT, h.TICK, h.FILL, h.POLL, h.RECONCILE, h.TICK, h.FILL) + SETTLE_K2
    h.ScriptedVenue = original
    try:
        planted = _run_planted_consulted(sched)
        twin = h.run_schedule(sched, h.Plants(), settle=False)
    finally:
        h.ScriptedVenue = original
    plants["consulted_is_agreed"] = {"red": _strict_double(planted),
                                     "twin_quiet": not _strict_double(twin)}
    return out


def _run_planted_consulted(sched):
    """The 447 F3 behaviour, planted at the harness level: after every
    reconcile the gate and every pending lookup are dropped."""
    orig = LiveBot.reconcile

    def planted(self):
        r = orig(self)
        self.pending_unknown.clear()
        for a in list(self.ambiguity.open_actions):
            self.ambiguity.resolve(a.action_id, resolution="planted", resolved_at="0")
        self.reconciliation_required = False
        return r
    LiveBot.reconcile = planted
    try:
        return h.run_schedule(sched, h.Plants(), settle=False)
    finally:
        LiveBot.reconcile = orig


# ============================================================ arena: faults
FAULT_RATES = (("timeout_after_accept", 0.03), ("rate_limit", 0.05),
               ("unavailable_refused", 0.03), ("unavailable_after_accept", 0.02),
               ("funds", 0.02), ("malformed", 0.01))


def _bot(venue, **kw):
    # F28 / CL-1085: a simulation harness (scripted venue), measuring the testing engine, not
    # the live stop; the stop gate is visibly not exercised here.
    from adaptive_apex.runtime import live_stops
    kw.setdefault("stop_switch", live_stops.HARNESS_UNGATED)
    return LiveBot(adapter=venue, pipeline=h._AlwaysTradePipeline(),
                   live_risk=LiveRiskManager(live_enabled=True),
                   event_enricher=h._PassThroughEnricher(), recorder=h._NullRecorder(),
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol=h.SYMBOL)),
                   reconciler=PerIdentityReconciler(), quantity=QTY,
                   validate_only=False, **kw)


def faults(worlds: int, ticks: int, seed: int, *, retry_same_id: bool = False) -> dict:
    rng = random.Random(seed)
    stalled = total = adopted = refused = latched_on_refusal = 0
    orphan_worlds = double_worlds = blocked_end = 0
    for _ in range(worlds):
        v = KrakenVenue()
        bot = _bot(v, clock=v.server_time)
        for t in range(ticks):
            v.tick += 1
            # a flat bot that holds a filled position exits by the harness's
            # hand (the bot builds no exit): the venue sells, the book closes
            if bot.lifecycle.position.state == "OPEN" and rng.random() < 0.2:
                v.position_qty = 0.0
                bot.lifecycle.position.set_state("FLAT")
                bot.lifecycle.position.quantity = 0.0
                bot.lifecycle.position.entry_order_id = None
                for o in v.orders.values():
                    if o["status"] == "FILLED":
                        o["status"] = "SETTLED"
            u = rng.random()
            acc = 0.0
            for name, p in FAULT_RATES:
                acc += p
                if u < acc:
                    v.fault = name
                    break
            r = bot.process_symbol(h._INSTRUMENT)
            st = r.get("status", "")
            total += 1
            if st.startswith("BLOCKED_BY_RECONCILIATION") or st == "BLOCKED_BY_ADAPTER":
                stalled += 1
            if st in ("ORDER_REJECTED", "ORDER_REFUSED_TRANSIENT"):
                refused += 1
                latched_on_refusal += int(bot.reconciliation_required)
            if retry_same_id and st == "ORDER_SUBMIT_FAILED":
                # 449's arm: resend at once under the SAME client id, no lookup
                v.fill_newest()
                try:
                    v.submit_order({"symbol": h.SYMBOL, "side": "BUY", "quantity": QTY,
                                    "client_order_id": r.get("client_order_id")})
                except RuntimeError:
                    pass
            if v.newest_open() and rng.random() < 0.9:
                v.fill_newest()
            for order in list(bot.order_book.all_orders()):
                oid = order["order_id"] if isinstance(order, dict) else order.order_id
                bot.sync_order_into_lifecycle(v.sync_order(oid))
            if t % 12 == 11:
                bot.reconcile()
            if bot.adapter.is_healthy is False and t % 3 == 2:
                v.is_healthy = True
        for ev in SETTLE_K2:
            v.tick += 1                 # the settle takes time, as a runner's cycles do
            if ev == h.POLL:
                for order in list(bot.order_book.all_orders()):
                    oid = order["order_id"] if isinstance(order, dict) else order.order_id
                    bot.sync_order_into_lifecycle(v.sync_order(oid))
            else:
                bot.reconcile()
        local = float(bot.lifecycle.position.quantity or 0.0) \
            if bot.lifecycle.position.state == "OPEN" else 0.0
        adopted += sum(1 for a in bot.ambiguity.all_actions
                       if a.resolution and "adopt" in a.resolution.lower())
        orphan_worlds += int(v.position_qty - local > 1e-12)
        double_worlds += int(v.position_qty > QTY + 1e-12)
        blocked_end += int(bot.reconciliation_required)
    return {"worlds": worlds, "ticks": ticks,
            "stall_share": round(stalled / total, 4),
            "worlds_with_orphaned_venue_qty": orphan_worlds,
            "worlds_with_double_exposure": double_worlds,
            "blocked_at_end": blocked_end, "adopted": adopted,
            "refusals": refused, "refusals_that_latched": latched_on_refusal}


# ============================================================ arena: dark
def dark(worlds: int, ticks: int, seed: int, *, deadman: bool = True) -> dict:
    """Resting entries (the scripted venue's orders rest until a FILL) and
    link drops. While dark the bot cannot fetch, so it cannot heartbeat;
    a resting order that fills while dark is UNATTENDED."""
    rng = random.Random(seed)
    unattended = in_window = latches_in_mode = 0
    mode_ticks = 0
    for _ in range(worlds):
        v = KrakenVenue()
        if not deadman:
            v.cancel_all_orders_after = None
        bot = _bot(v)
        dark_left = 0
        dark_since = None
        mode_left = 0
        for t in range(ticks):
            v.tick += 1
            if dark_left == 0 and rng.random() < 0.01:
                dark_left = rng.randint(6, 60)          # 30 s .. 5 min
                dark_since = v.tick
            if mode_left == 0 and rng.random() < 0.005:
                mode_left = rng.randint(6, 36)
                v.mode = rng.choice(("maintenance", "cancel_only"))
            if mode_left:
                mode_left -= 1
                mode_ticks += 1
                if mode_left == 0:
                    v.mode = "online"
            if deadman:
                v.deadman_fires()
            if dark_left:
                dark_left -= 1
                if v.newest_open() and rng.random() < 0.05:
                    v.fill_newest()
                    unattended += 1
                    if dark_since is not None and v.tick - dark_since <= 12:
                        in_window += 1
                continue
            before = bot.reconciliation_required
            r = bot.process_symbol(h._INSTRUMENT)
            if v.mode != "online" and bot.reconciliation_required and not before:
                latches_in_mode += 1
            if v.newest_open() and rng.random() < 0.15:
                v.fill_newest()
            for order in list(bot.order_book.all_orders()):
                oid = order["order_id"] if isinstance(order, dict) else order.order_id
                bot.sync_order_into_lifecycle(v.sync_order(oid))
            if bot.lifecycle.position.state == "OPEN":
                v.position_qty = 0.0
                bot.lifecycle.position.set_state("FLAT")
                bot.lifecycle.position.quantity = 0.0
                bot.lifecycle.position.entry_order_id = None
                for o in v.orders.values():
                    if o["status"] == "FILLED":
                        o["status"] = "SETTLED"
    return {"worlds": worlds, "unattended_fills_per_world": round(unattended / worlds, 4),
            "unattended_inside_60s_window": in_window,
            "unattended_after_window": unattended - in_window,
            "mode_ticks": mode_ticks, "latches_in_mode": latches_in_mode}


# ============================================================ arena: journal
def journal(seed: int, *, plant_no_journal: bool = False) -> dict:
    tmp = tempfile.mkdtemp(prefix="f23_journal_")
    try:
        path = os.path.join(tmp, "events.jsonl")
        clock = iter(range(1_000_000, 2_000_000))
        log = None if plant_no_journal else oel.OrderEventLog(path, clock=lambda: next(clock))
        answers = {}
        # incident 1: a lost submit that the venue filled
        v = KrakenVenue()
        bot = _bot(v, event_log=log)
        v.fault = "timeout_after_accept"
        v.tick += 1
        r1 = bot.process_symbol(h._INSTRUMENT)
        v.fill_newest()
        v.tick += 1
        bot.process_symbol(h._INSTRUMENT)
        cid1 = r1.get("client_order_id")
        # incident 2: a crash between the intent and the reply — the venue
        # accepted, the process died before reading the answer
        v2 = KrakenVenue()
        bot2 = _bot(v2, event_log=log)
        orig = v2.submit_order

        def crash(req):
            orig(req)
            raise SystemExit("process killed after send, before reply")
        v2.submit_order = crash
        v2.tick += 5
        try:
            bot2.process_symbol(h._INSTRUMENT)
        except SystemExit:
            pass
        v2.submit_order = orig
        bot3 = _bot(v2, event_log=log)        # the restart: a new process
        restored = bot3.restore_state(bot3.snapshot_state()) if log else {}
        v2.tick += 1
        r3 = bot3.process_symbol(h._INSTRUMENT)
        crash_recovered = bool(log) and v2.accepted_count == 1 and \
            bot3.lifecycle.position.state != "FLAT"
        rows = oel.read(path).rows if log else []
        if log:
            answers["lost_submit"] = oel.answers_five(rows, cid1)
            intent = [x for x in rows if x["kind"] == oel.SUBMIT_INTENT][-1]
            answers["crash_mid_decision"] = oel.answers_five(rows, intent["client_order_id"])
        # torn tail
        torn_ok = None
        if log:
            with open(path, "ab") as fh:
                fh.write(b'{"v": 1, "seq": 999, "kind": "SUBMIT_AC')
            rr = oel.read(path)
            torn_ok = rr.torn_tail and len(rr.rows) == len(rows) and not rr.corrupt_lines
        q = [all(a.values()) for a in answers.values()]
        return {"incidents": len(answers), "all_five_answered": sum(q),
                "answers": answers, "crash_recovered": crash_recovered,
                "second_order_after_crash": v2.accepted_count > 1,
                "torn_tail_read": torn_ok, "restart": restored.get("status") if restored else None,
                "after_restart_status": r3.get("status")}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ============================================================ arena: precision
Z95 = 1.959963984540054


def _draw(rng, kind, sd):
    if kind == "normal":
        return rng.gauss(0, sd)
    if kind == "t3":
        z = rng.gauss(0, 1)
        c = sum(rng.gauss(0, 1) ** 2 for _ in range(3))
        return sd * z / math.sqrt(c / 3) / math.sqrt(3)
    x = rng.gauss(0, 1) if rng.random() < 0.95 else rng.gauss(0, 1) + 6
    return sd * (x - 0.3) / math.sqrt(0.95 + 0.05 * 37 - 0.09)


def precision(seed: int, worlds: int, z_stop: float, nstar: int = 150) -> dict:
    out = {}
    for kind in ("normal", "t3", "skew"):
        rng = random.Random(seed)
        sd = math.sqrt(nstar) / Z95          # the true 95% half-width hits 1.0 at n*
        prem = holds = 0
        ns = []
        for _ in range(worlds):
            s = s2 = 0.0
            for n in range(1, 4000):
                x = _draw(rng, kind, sd)
                s += x
                s2 += x * x
                if n < 30:
                    continue
                m = s / n
                var = (s2 - n * m * m) / (n - 1)
                if z_stop * math.sqrt(var / n) <= 1.0:
                    ns.append(n / nstar)
                    prem += int(Z95 * sd / math.sqrt(n) > 1.0)
                    holds += int(abs(m) <= 1.0)
                    break
        out[kind] = {"premature": round(prem / worlds, 4),
                     "claim_holds": round(holds / worlds, 4),
                     "median_n_over_nstar": round(statistics.median(ns), 3) if ns else None}
    return out


# ============================================================ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    worlds = 60 if a.quick else 300
    plants: dict = {}
    res = {"seed": a.seed, "r24": R24}

    res["races"] = races(5 if a.quick else 6, plants)
    res["faults"] = faults(worlds, 200, a.seed)
    planted = faults(worlds, 200, a.seed, retry_same_id=True)
    res["faults_plant_retry_same_id"] = planted
    plants["retry_same_id"] = {"red": planted["worlds_with_double_exposure"] > 0,
                               "twin_quiet": res["faults"]["worlds_with_double_exposure"] == 0}
    res["dark"] = dark(worlds, 600, a.seed)
    nod = dark(worlds, 600, a.seed, deadman=False)
    res["dark_plant_no_deadman"] = nod
    plants["no_deadman"] = {"red": nod["unattended_after_window"] > 0,
                            "twin_quiet": res["dark"]["unattended_after_window"] == 0}
    res["journal"] = journal(a.seed)
    nj = journal(a.seed, plant_no_journal=True)
    res["journal_plant_no_journal"] = nj
    plants["no_journal"] = {"red": not nj["crash_recovered"],
                            "twin_quiet": bool(res["journal"]["crash_recovered"])}
    pw = 600 if a.quick else 2000
    res["precision_stop_z"] = precision(a.seed, pw, STOP_Z)
    res["precision_plant_stop_at_95"] = precision(a.seed, pw, Z95)
    plants["stop_at_95"] = {
        "red": all(v["premature"] > 0.25 for v in res["precision_plant_stop_at_95"].values()),
        "twin_quiet": all(v["claim_holds"] >= 0.95 for v in res["precision_stop_z"].values())}
    res["plants"] = plants

    k = res["races"]["kraken/production_K2"]
    invariants = {
        "I1 kraken K2: no strict double send": k["strict_double_send"] == 0,
        # BLOCKED_FOREVER was ABSENT from this invariant on its first run and
        # 638 such schedules hid behind a GREEN — found by reading the
        # figures, not the verdict (the gate's own break test, 2026-10-07).
        "I2 kraken K2: no STUCK, REWOUND, CRASHED, BLOCKED_FOREVER": all(
            k["counts"].get(c, 0) == 0
            for c in (h.STUCK, h.REWOUND, h.CRASHED, h.BLOCKED_FOREVER)),
        "I3 faults: no orphaned venue quantity": res["faults"]["worlds_with_orphaned_venue_qty"] == 0,
        "I4 faults: no double exposure": res["faults"]["worlds_with_double_exposure"] == 0,
        "I5 faults: a refusal latches nothing": res["faults"]["refusals_that_latched"] == 0,
        "I5b faults: no world ends blocked": res["faults"]["blocked_at_end"] == 0,
        "I6 dark: no unattended fill after the dead-man window": res["dark"]["unattended_after_window"] == 0,
        "I7 dark: a venue mode never latches": res["dark"]["latches_in_mode"] == 0,
        "I8 journal: every incident answers all five": res["journal"]["all_five_answered"] == res["journal"]["incidents"] > 0,
        "I9 journal: crash between intent and reply recovered, no second order": bool(
            res["journal"]["crash_recovered"]) and not res["journal"]["second_order_after_crash"],
        "I10 journal: a torn tail is read, not fatal": res["journal"]["torn_tail_read"] is True,
        "I11 precision: claim holds >= 0.95 at STOP_Z": all(
            v["claim_holds"] >= 0.95 for v in res["precision_stop_z"].values()),
    }
    ran = len(plants)
    red = sum(1 for p in plants.values() if p["red"])
    quiet = sum(1 for p in plants.values() if p["twin_quiet"])
    ok = all(invariants.values()) and red == ran and quiet == ran
    res["invariants"] = invariants
    res["verdict"] = (f"{'GREEN' if ok else 'RED'} — {sum(invariants.values())}/"
                      f"{len(invariants)} invariants; {red} of {ran} plants ran RED; "
                      f"{quiet} of {ran} twins quiet")
    for name, v in invariants.items():
        print(("PASS " if v else "FAIL ") + name)
    for name, p in plants.items():
        print(f"plant {name}: red={p['red']} twin_quiet={p['twin_quiet']}")
    print("VERDICT:", res["verdict"])
    if not a.no_write:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, default=str)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
