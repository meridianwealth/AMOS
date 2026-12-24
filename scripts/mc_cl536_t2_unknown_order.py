"""MC gate for F135 / CL-536, 2026-11-11: a T2 order whose existence is
UNKNOWN is resolved at the venue by client id, never sent twice, and booked
when it exists.

    py -3.14 scripts/mc_cl536_t2_unknown_order.py                # the gate, fixed seeds
    py -3.14 scripts/mc_cl536_t2_unknown_order.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_cl536_t2_unknown_order.py --plant-NAME   # a plant; RED is success
    py -3.14 scripts/mc_cl536_t2_unknown_order.py --arm before   # the code before the fix
    py -3.14 scripts/mc_cl536_t2_unknown_order.py --record       # the dated record

THE GAP (R3). Since CL-524 an unanswered T2 SUBMIT_INTENT holds that
strategy's next order, and nothing in T2 asks the venue whether the order
exists: the hold lifts only by hand, and an order that reached the venue is a
position T2 never books. IBKR's order carried no client id, so it could not be
asked for at all.

PRE-REGISTERED, before the first run (research/R-CL536-t2-unknown-order.md
section 6). Each world is one strategy on one venue over up to 12 hourly T2
runs, driven through the REAL `_live_order_held`, `_resolve_unknown`,
`_book_adopted`, `runtime/t2_unknown_orders` and `submit_resolution`, and on
IBKR worlds the REAL `LiveIBKRAdapter.find_order_by_client_id` over a stub of
its two reads. Drawn per world:

  venue          kraken (lookup by cl_ord_id; a server clock) or ibkr (the
                 executions' order_ref and the session's orders list; no
                 server clock)
  first send     the answer is lost (the submit raises a timeout) or the
                 process died between the intent and the send (no submit)
  existence      a lost answer reached the engine with p 0.6, arriving
                 U(0, 25) s after the send; an engine past the deadline
                 rejects it (Kraken AddOrder `deadline`)
  state          FILLED 0.8, resting OPEN 0.1, ended CANCELED unfilled 0.1
  clock skew     N(0, 0.4) s, and 5 s with p 0.1 (unverified past 1 s)
  lookup fails   p 0.15 per lookup, independently
  visibility     the venue shows an existing order U(0, 30) s after it
                 arrived (Kraken's consistency window, CL-226, is seconds);
                 runs are an hour apart
  ibkr list ref  whether the session orders list carries `order_ref` (p 0.5:
                 the 2.41.0 schema omits it), and an unreferenced order of the
                 same instrument in the session (p 0.3), which clears at a
                 session roll (p 0.25 a run)
  decisions      at each later run the strategy decides to order with p 0.7

INVARIANTS, every world of the fixed seeds and the fresh seed:
  U1 NO DOUBLE    no order of the strategy is SENT while an earlier one exists
                  at the venue unbooked
  U2 NO FALSE     no RESOLVED_ABSENT for an order that exists with a fill or
                  still resting; no RESOLVED_ADOPTED for one that does not exist
  U3 BOOKED       an order that exists with a fill is in live_orders.jsonl
                  under its venue order id by the last run, unless every
                  lookup in the world failed or could not decide (counted)
  U4 LIFTS        an order that does not exist (or ended unfilled) stops
                  holding by the run in which the venue has answered EMPTY in
                  `ABSENT_CONFIRMATIONS` distinct runs (AMENDED, see below)
  U5 UNDECIDABLE  on IBKR, no RESOLVED_ABSENT while an unreferenced order of
                  the instrument is in the session

REPORTED, not gated: runs to resolution by venue and by deadline/no deadline;
the share of worlds the exception covers.

AMENDED 2026-11-11, after the third run and BEFORE adoption (recorded in the
research note, section 7). U4 first read "by the last run, unless every lookup
failed or could not decide"; it read RED on 5 of 450 worlds, each an IBKR world
whose unreferenced session order cleared only at a late session roll, leaving
one or two empty answers by the twelfth run. Those worlds are the rule working:
absence is TAKEN on three empty answers in three runs, and fewer is not enough.
The exception was mis-stated, so U4 now reads the rule's own liveness, which
is stricter on every other world. AMENDED the same hour, also before adoption:
the `before` arm then read NOT FIRED, because U3's and U4's exceptions excused a
world in which nothing was ever asked, and nothing asking IS the fault. Both
now excuse only a world whose venue was asked and never answered; a world never
asked fails U3 (an existing order unbooked) and U4 (an absent one still held). Worlds still holding at the horizon are
counted in `held_at_horizon`, never excused silently.

DECISION RULE: adopt iff U1-U5 hold on every world, and each plant turns its
clause RED: per-lookup-count (U2, the empty-run count taken per lookup rather
than per run, under a lag of two runs on a tenth of worlds), undecidable-empty
(U5), no-book (U3), unverified-deadline (U2, the deadline proof on an
unverified clock under the lag), resend-unknown (U1, the hold removed),
ended-adopted (U2, a canceled unfilled order adopted). The `before` arm (the
code before the fix: no lookup) must read U3 and U4 RED: the fault itself.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import random
import shutil
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import t2_live_run as t2  # noqa: E402
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter  # noqa: E402
from adaptive_apex.execution.live_order_router import LiveOrderRouter  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import submit_resolution as sr  # noqa: E402
from adaptive_apex.runtime import t2_unknown_orders as tuo  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl536_t2_unknown_order"
FIXED_SEEDS = (135, 536, 1135)
N_WORLDS = 150
RUNS = 12
SID = "S-BG-0536"
PLANTS = ("per-lookup-count", "undecidable-empty", "no-book", "unverified-deadline",
          "resend-unknown", "ended-adopted")
TARGET = {"per-lookup-count": "U2", "undecidable-empty": "U5", "no-book": "U3",
          "unverified-deadline": "U2", "resend-unknown": "U1", "ended-adopted": "U2"}
#: Kraken's pair and IBKR's listing in the worlds. The session resolver
#: (CL-479) admits crypto at any hour and a US listing inside its regular
#: session, so IBKR worlds start between 14:35 and 15:59 UTC (US regular hours
#: in November); a later run past the close is refused by it and sends
#: nothing, which the worlds keep. AMENDED before the first GREEN: the first
#: draft used EURUSD.FOREX, which has no declared listing at ibkr, so every
#: IBKR first send was refused before the venue and no IBKR world tested
#: anything (found by reading 178 "unresolvable" worlds, not by the verdict).
LEG = {"kraken": ("BTC-USD.CC", None), "ibkr": ("AMD.US", "4391")}

R24 = {
    "red": ["--plant-per-lookup-count: U2 RED, an empty-run count taken per lookup",
            "--plant-undecidable-empty: U5 RED, an undecidable IBKR list read as empty",
            "--plant-no-book: U3 RED, an adopted order not booked",
            "--plant-unverified-deadline: U2 RED, the deadline proof on an unverified clock",
            "--plant-resend-unknown: U1 RED, the hold removed",
            "--plant-ended-adopted: U2 RED, a canceled unfilled order adopted",
            "--arm before: U3 and U4 RED, the code before the fix"],
    "green": ["U1-U5 hold on every world: the same worlds through the shipped resolver"],
    "same_path": "the REAL _live_order_held, _resolve_unknown and t2_unknown_orders over "
                 "the same simulated venue, the plant changing one rule",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, the run day's"},
}


class World:
    """One venue, one strategy, a clock that moves an hour a run."""

    def __init__(self, rng: random.Random, plant):
        self.rng, self.plant = rng, plant
        self.venue = rng.choice(["kraken", "ibkr"])
        self.symbol, self.conid = LEG[self.venue]
        self.skew = 5.0 if rng.random() < 0.1 else rng.gauss(0.0, 0.4)
        self.reaches = rng.random() < 0.6
        self.arrival = rng.uniform(0.0, 25.0)
        self.visible_after = rng.uniform(0.0, 30.0)
        # a stress lag of two runs on a tenth of worlds, ONLY under the two plants
        # that need it to show (a lag of hours is outside the venue's measured
        # window, so the healthy gate does not draw it)
        self.lag_runs = (2 if plant in ("per-lookup-count", "unverified-deadline")
                         and rng.random() < 0.1 else 0)
        self.state = rng.choices(["FILLED", "OPEN", "CANCELED"], [0.8, 0.1, 0.1])[0]
        self.die_before_send = rng.random() < 0.2
        self.p_fail = 0.15
        self.list_has_ref = rng.random() < 0.5
        self.other_unref = rng.random() < 0.3
        self.rolled = False                         # an IBKR brokerage-session roll
        day = rng.choice([3, 4, 5])                 # 2026-11-03..05, Tue-Thu
        hour, minute = ((rng.randint(9, 15), rng.randint(0, 59)) if self.venue == "kraken"
                        else (rng.choice([14, 15]), rng.randint(35, 59)))
        self.t0 = dt.datetime(2026, 11, day, hour, minute,
                              tzinfo=dt.timezone.utc).timestamp()
        self.now = self.t0
        self.run = 0
        self.orders = {}                            # cid -> dict (the venue's book)
        self.sent = []                              # every submit the venue saw
        self.lookups = {"asked": 0, "answered": 0, "unanswerable": 0}

    def clock(self):
        return self.now

    # --- the venue's truth -------------------------------------------------
    def exists(self, cid):
        o = self.orders.get(cid)
        return o is not None

    def visible(self, o):
        return self.now >= o["at"] + self.visible_after + self.lag_runs * 3600.0


class _Adapter:
    """The fake venue a T2 run builds. It reads the world, never the network."""

    def __init__(self, w: World, *, can_find=True):
        self.w = w
        self.symbol_to_conid = {w.symbol: w.conid} if w.conid else {}
        self.state = self
        if not can_find:
            self.find_order_by_client_id = None
        if w.venue == "kraken":
            self.server_time = lambda: w.now - w.skew

    def connect(self):
        return {"ok": True}

    # F118 / CL-1666: CL-1501 reads the venue account BEFORE the CL-524/536 hold, so a world
    # without one refused every later send there and the hold (U1) was never reached.
    def get_account_snapshot(self):
        if self.w.venue == "kraken":
            from adaptive_apex.execution import live_kraken_adapter as k
            quotes = {q for _b, q in getattr(k, "_ASSETS", {}).values() if q}
            return {"venue": "kraken", "balances": {q: WORLD_CASH for q in quotes},
                    "held": {}, "basis": "the gate's world"}
        return {"equity": WORLD_CASH, "cash": WORLD_CASH, "currency": "USD"}

    def get_open_positions(self):
        return []

    def get_latest_market_event(self, instrument):
        px = 70000.0 if self.w.venue == "kraken" else 1.08
        return {"last": px, "bid": px * 0.9999, "ask": px * 1.0001}

    def submit_order(self, order):
        w = self.w
        cid = order.get("client_order_id")
        first = not w.sent
        w.sent.append({"cid": cid, "run": w.run,
                       "unbooked_existing": _unbooked_existing(w)})
        if first:
            arrives = w.reaches
            dl = order.get("deadline_epoch")
            if arrives and dl is not None:
                # the engine compares ITS clock at arrival with the deadline
                if (w.now - w.skew) + w.arrival > float(dl):
                    arrives = False
            if arrives:
                w.orders[cid] = {"oid": str(w.rng.randint(10**6, 10**7)),
                                 "state": w.state, "at": w.now + w.arrival}
            raise TimeoutError("the submit's answer was lost")
        oid = str(w.rng.randint(10**6, 10**7))
        w.orders[cid] = {"oid": oid, "state": "FILLED", "at": w.now}
        return {"order_id": oid, "status": "CLOSED", "filled": True,
                "filled_quantity": 0.0003, "avg_fill_price": 70000.0,
                "close_time": w.now + 2}

    def get_order_status(self, oid):
        return {"status": "OPEN"}

    # --- Kraken's lookup ---------------------------------------------------
    def _kraken_find(self, client_order_id):
        w = self.w
        if w.rng.random() < w.p_fail:
            raise ConnectionError("lookup timed out")
        w.lookups["answered"] += 1
        o = w.orders.get(client_order_id)
        if o is None or not w.visible(o):
            return None
        return _status(o)

    # --- IBKR's two reads, for the REAL finder ----------------------------
    def fills_recent(self, days=None):
        w = self.w
        if w.rng.random() < w.p_fail:
            raise ConnectionError("trades read failed")
        out = []
        for cid, o in w.orders.items():
            if o["state"] == "FILLED" and w.visible(o):
                out.append({"order_id": o["oid"], "order_ref": cid, "size": "100",
                            "price": "1.08", "trade_time_r": int((o["at"] + 1) * 1000),
                            "execution_id": "E1", "side": "B"})
        return out

    def _orders(self):
        w = self.w
        rows = []
        for cid, o in w.orders.items():
            if not w.visible(o):
                continue
            if w.rolled and o["state"] != "OPEN":
                continue        # "filled/cancelled in the CURRENT brokerage session"
            r = {"orderId": int(o["oid"]), "conid": w.conid,
                 "status": {"FILLED": "Filled", "OPEN": "Submitted",
                            "CANCELED": "Cancelled"}[o["state"]],
                 "filledQuantity": "100" if o["state"] == "FILLED" else "0",
                 "totalSize": "100", "avgPrice": "1.08" if o["state"] == "FILLED" else ""}
            if w.list_has_ref:
                r["order_ref"] = cid
            rows.append(r)
        if w.other_unref:
            rows.append({"orderId": 99, "conid": w.conid, "status": "Submitted",
                         "filledQuantity": "0", "totalSize": "5"})
        return rows

    def _lookup_order(self, oid):
        for o in self.w.orders.values():
            if o["oid"] == str(oid):
                if self.w.rolled and o["state"] != "OPEN":
                    # "If orders executed on a previous day or session, queries will 503"
                    return {}, "lookup_failed: HTTP 503"
                return {"order_status": {"FILLED": "Filled", "OPEN": "Submitted",
                                         "CANCELED": "Cancelled"}[o["state"]],
                        "cum_fill": "100" if o["state"] == "FILLED" else "0",
                        "total_size": "100", "average_price": "1.08"}, "found"
        return {}, "absent"

    def find_order_by_client_id(self, client_order_id, symbol=None):
        w = self.w
        w.lookups["asked"] += 1
        if w.venue == "kraken":
            return self._kraken_find(client_order_id)
        try:
            got = LiveIBKRAdapter.find_order_by_client_id(self, client_order_id, symbol)
        except tuo.LookupUndecidable:
            w.lookups["unanswerable"] += 1
            if w.plant == "undecidable-empty":
                return None
            raise
        w.lookups["answered"] += 1
        return got


def _status(o):
    filled = 0.0003 if o["state"] == "FILLED" else 0.0
    return {"order_id": o["oid"], "status": {"FILLED": "CLOSED", "OPEN": "OPEN",
                                             "CANCELED": "CANCELED"}[o["state"]],
            "filled_quantity": filled, "avg_fill_price": 70000.0 if filled else 0.0,
            "close_time": o["at"] + 1 if filled else None}


def _booked(w, live_orders):
    if not live_orders.exists():
        return set()
    out = set()
    for line in live_orders.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            res = r.get("result") if isinstance(r.get("result"), dict) else {}
            if res.get("order_id"):
                out.add(str(res["order_id"]))
    return out


def _unbooked_existing(w):
    booked = _booked(w, t2.LIVE_ORDERS)
    return [c for c, o in w.orders.items()
            if o["state"] in ("FILLED", "OPEN") and o["oid"] not in booked]


#: F118 / CL-1666: the days of bars a world's cache holds before its first send. DERIVED from the
#: send path's own readers: the auction cap's full window (`auction_capacity.ADV_WINDOW`, 252, of
#: which it needs ADV_MIN_DAYS, 60), which covers the pilot's ADV window (20) and the decision
#: bar's last 5.
from adaptive_apex.execution import auction_capacity as _ac  # noqa: E402
CACHE_DAYS = _ac.ADV_WINDOW
#: Chosen a priori, far above a GBP 25 pilot, so the venue's cash never binds in a world. CL-1501's
#: cash check itself is tested by tests/test_f268_account_cash.py, not here.
WORLD_CASH = 10_000.0
#: Chosen a priori, the order of a liquid US name's daily share volume. With the world's 1.08 quote
#: it gives a traded value far above a GBP 25 pilot, so the auction cap admits it, as it would live.
OHLCV_VOLUME = 50_000_000


def plant_world_cache(w, folder) -> None:
    """F118 / CL-1666 (session A4, 2026-12-24): the data a send reads, planted in the WORLD's cache.

    The send runs the REAL `_live_order_held`, which since CL-1510 refuses a send with no decision
    bar (`_decision_bar`, the cache's daily file) and since CL-479 sizes an IBKR opening-auction
    order from the cache's OHLCV file (`auction_capacity`), and sizes a pilot at the cached GBP
    cross (CL-1118). The worlds held none of them, so in a tree with no live cache 367 of 450
    first sends were refused before the venue. Each file is the world's own:
      * `<held>_daily.csv`: CACHE_DAYS closed days before the first send, each at the price the
        world's venue quotes (read from `_Adapter`, the one source), so the CL-1510 band passes
        because the prices agree, and a world whose bar disagrees is still refused (the plant in
        tests/test_cl1666_t2_gate_world_cache.py);
      * `<held>_ohlcv.csv`: the same days, at OHLCV_VOLUME;
      * `GBPUSD_FOREX_daily.csv` at parity, as the gate's own unit fixture plants it (A3, CL-1118:
        "a world, not a criterion")."""
    from adaptive_apex.testing.t0_parity import held_series
    folder = pathlib.Path(folder)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    px = float(_Adapter(w).get_latest_market_event(w.symbol)["last"])
    sym = held_series(w.symbol)[0]
    safe = sym.replace("/", "-").replace(".", "_")
    first = dt.datetime.fromtimestamp(w.t0, dt.timezone.utc).date()
    days = [first - dt.timedelta(days=k) for k in range(CACHE_DAYS, 0, -1)]
    (folder / f"{safe}_daily.csv").write_text(
        "date,close\n" + "".join(f"{d.isoformat()},{px}\n" for d in days), encoding="utf-8")
    (folder / f"{safe}_ohlcv.csv").write_text(
        "date,open,high,low,close,adjusted_close,volume\n"
        + "".join(f"{d.isoformat()},{px},{px},{px},{px},{px},{OHLCV_VOLUME}\n" for d in days),
        encoding="utf-8")
    (folder / "GBPUSD_FOREX_daily.csv").write_text("date,close\n2020-01-01,1.0\n", encoding="utf-8")


def world_run(rng, tmp, plant, arm):
    w = World(rng, plant)
    jp = pathlib.Path(tmp) / "order_events.jsonl"
    lo = pathlib.Path(tmp) / "live_orders.jsonl"
    for p in (jp, lo):
        if p.exists():
            p.unlink()
    saved = (t2.LIVE_ORDERS, t2._await_fill, tuo.resolve_one, oel.unanswered_intents,
             t2._book_adopted, sr.resolve)
    # CL-1666: both cache roots a send reads are the world's for the run, and handed back after it
    from adaptive_apex.data_vendors import market_data as _md
    _caches = (t2.CACHE_DIR, _md.CACHE)
    _cache = pathlib.Path(tmp) / "cache"
    plant_world_cache(w, _cache)
    t2.CACHE_DIR, _md.CACHE = _cache, _cache
    t2.LIVE_ORDERS = lo
    t2._await_fill = lambda a, r: (None, "the gate does not wait")
    if plant == "per-lookup-count":
        _r1 = saved[2]

        def _per_lookup(intent, **k):
            k["run_id"] = f"{k['run_id']}-{rng.random()}"
            return _r1(intent, **k)
        tuo.resolve_one = _per_lookup
    if plant == "resend-unknown":
        oel.unanswered_intents = lambda rows: []
    if plant == "no-book":
        t2._book_adopted = lambda o, a: None
    if plant == "unverified-deadline":
        _sr = saved[5]
        sr.resolve = lambda **k: _sr(**{**k, "clock_verified": True})
    if plant == "ended-adopted":
        tuo.ENDED_UNFILLED, _ended = frozenset(), tuo.ENDED_UNFILLED
    verdicts = []
    try:
        def journal():
            return oel.OrderEventLog(str(jp), clock=w.clock, run_id=f"t2-run{w.run}")

        def send():
            ad = _Adapter(w, can_find=(arm != "before"))
            return t2._live_order_held(
                lambda v, c: ad, LiveOrderRouter, w.venue, w.symbol, 25.0, SID,
                dt.datetime.fromtimestamp(w.now, dt.timezone.utc).date().isoformat(),
                send_time=dt.datetime.fromtimestamp(w.now, dt.timezone.utc),
                journal=journal(), clock=w.clock)

        # run 0: the first order, whose answer is lost or never sent
        if w.die_before_send:
            j = journal()
            j.append("SUBMIT_INTENT", client_order_id="CID-DEAD", strategy_id=SID,
                     sender="t2_live_run", venue=w.venue, symbol=w.symbol,
                     deadline=None, quantity=1.0)
        else:
            send()
        for k in range(1, RUNS):
            w.run = k
            w.now = w.t0 + 3600.0 * k + rng.uniform(-60, 60)
            if w.venue == "ibkr" and rng.random() < 0.25:
                w.rolled, w.other_unref = True, False
            if arm != "before":
                ad = _Adapter(w)
                for o in t2._resolve_unknown(
                        ad, journal(),
                        dt.datetime.fromtimestamp(w.now, dt.timezone.utc).date().isoformat(),
                        clock=w.clock):
                    verdicts.append((k, o.client_order_id, o.verdict, o.basis))
            if rng.random() < 0.7:
                send()
    finally:
        (t2.LIVE_ORDERS, t2._await_fill, tuo.resolve_one, oel.unanswered_intents,
         t2._book_adopted, sr.resolve) = saved
        t2.CACHE_DIR, _md.CACHE = _caches                  # CL-1666
        if plant == "ended-adopted":
            tuo.ENDED_UNFILLED = _ended
    rows = oel.read(str(jp)).rows
    first_cid = next((r.get("client_order_id") for r in rows
                      if r.get("kind") == "SUBMIT_INTENT"), None)
    truth = w.orders.get(first_cid)
    resolved = [r for r in rows if r.get("client_order_id") == first_cid
                and r.get("kind") in (oel.RESOLVED_ABSENT, oel.RESOLVED_ADOPTED)]
    # excused only where the venue was ASKED and never answered; a world in
    # which nothing asked is the fault itself (the before arm), never excused
    unresolvable = w.lookups["asked"] > 0 and w.lookups["answered"] == 0
    never_asked = w.lookups["asked"] == 0
    ok = {k: True for k in ("U1", "U2", "U3", "U4", "U5")}
    # U1: no later send while an earlier order existed unbooked
    for s in w.sent[1:]:
        if s["unbooked_existing"]:
            ok["U1"] = False
    # U2
    for r in resolved:
        if r["kind"] == oel.RESOLVED_ABSENT and truth and truth["state"] in ("FILLED", "OPEN"):
            ok["U2"] = False
        if r["kind"] == oel.RESOLVED_ADOPTED and (truth is None or (
                truth["state"] == "CANCELED")):
            ok["U2"] = False
    # U3
    if truth and truth["state"] in ("FILLED", "OPEN") and not unresolvable:
        if truth["oid"] not in _booked(w, lo):
            ok["U3"] = False
    # U4: the rule's own liveness
    empty_runs = {r.get("run_id") for r in rows if r.get("kind") == oel.LOOKUP
                  and r.get("client_order_id") == first_cid and r.get("outcome") == "empty"}
    if truth is None or truth["state"] == "CANCELED":
        if not resolved and (len(empty_runs) >= sr.ABSENT_CONFIRMATIONS or never_asked):
            ok["U4"] = False
    # U5
    if w.venue == "ibkr" and w.other_unref and not w.list_has_ref:
        if any(r["kind"] == oel.RESOLVED_ABSENT for r in resolved):
            ok["U5"] = False
    first_run = min((k for k, c, v, b in verdicts if v != sr.UNKNOWN and c == first_cid),
                    default=None)
    had_deadline = any(r.get("kind") == "SUBMIT_INTENT" and r.get("deadline") is not None
                       and r.get("client_order_id") == first_cid for r in rows)
    return ok, {"venue": w.venue, "deadline": had_deadline, "runs_to_verdict": first_run,
                "first_reached_venue": bool(w.sent) or w.die_before_send,
                "unresolvable": unresolvable, "held": not resolved,
                "truth": (truth or {}).get("state", "ABSENT")}


def run(seeds, plant=None, arm="built", n=N_WORLDS):
    inv = {k: True for k in ("U1", "U2", "U3", "U4", "U5")}
    fails = {k: 0 for k in inv}
    lat = {}
    unres = unsent = held = 0
    tmp = tempfile.mkdtemp(prefix="mc_cl536_")
    try:
        for seed in seeds:
            rng = random.Random(seed)
            for _ in range(n):
                got, info = world_run(rng, tmp, plant, arm)
                unres += info["unresolvable"]
                unsent += not info["first_reached_venue"]
                held += info["held"]
                key = f"{info['venue']}|{'deadline' if info['deadline'] else 'none'}"
                if info["runs_to_verdict"] is not None:
                    lat.setdefault(key, []).append(info["runs_to_verdict"])
                for k, v in got.items():
                    if not v:
                        inv[k] = False
                        fails[k] += 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    summary = {k: {"n": len(v), "median_runs": sorted(v)[len(v) // 2],
                   "max_runs": max(v), "in_one_run": sum(1 for x in v if x == 1)}
               for k, v in sorted(lat.items())}
    return {"gate": "mc_cl536_t2_unknown_order", "seeds": list(seeds), "plant": plant,
            "arm": arm, "worlds": n * len(seeds), "invariants": inv,
            "failing_worlds": fails, "unresolvable_worlds": unres,
            "first_send_refused_before_venue": unsent, "held_at_horizon": held,
            "runs_to_verdict": summary}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--arm", choices=["built", "before"], default="built")
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.arm)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if args.arm == "before":
        fired = not inv["U3"] and not inv["U4"]
        print(f"ARM before: {'RED' if fired else 'NOT FIRED'} on U3 and U4 (the fault)")
        return 0 if fired else 1
    if plant is None:
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds)")
        if args.record and green:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    fired = not inv[TARGET[plant]]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
