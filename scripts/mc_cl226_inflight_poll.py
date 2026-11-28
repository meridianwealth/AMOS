"""CL-226's gate: when does the live lifecycle LEARN of a fill — through the REAL
bot, at the runner's cadence, against a venue that ENFORCES its call counter?

Cluster F28-LIVE-PATH-RESIDUE, row CL-226; research
`research/R-CL226-inflight-order-poll.md`; pre-registration in its §3.

THE ARENA. W worlds x T ticks then a settle. Each tick is the runner's cycle
(`adaptive_apex/run_live_loop.py`): `process_symbol`, and `reconcile()` every
`RECONCILE_EVERY_CYCLES`-th. No harness POLL — the order-race harness and
F23's arenas sync every order themselves each tick, a poller production does
not have. The venue is F23's `KrakenVenue` given Kraken's call counter as
TRUTH: every private call is charged by endpoint exactly as
`live_kraken_adapter` makes it (`ENDPOINTS`, pinned to the adapter's source by
`tests/test_cl226_inflight_poll.py`), and a call that would take the counter
over its ceiling is REFUSED with Kraken's own "EAPI:Rate limit exceeded". The
bot's MODEL of that counter is the production `VenueCallCounter`, charged at
the same calls, saturated on a refusal — as the adapter does.

DESIGNS (pre-registered, research §3; same worlds, same seeds):
  head     no poll; HEAD's adapter (`sync_order` queries twice and raises
           KeyError inside the consistency window)
  static   the poll on a FIXED partition of the counter (the first build,
           preserved as crash residue): decay 0.33-0.2-0.033, ceiling 15-7
  live     the poll on the live counter, reserve 8 (PRODUCTION)
  yield    `live` + yields while a pending-unknown order exists — the
           pre-registered favourite, MEASURED unnecessary and not adopted
           (research §5); kept as a design row so the finding re-runs

PROFILES (a priori): market (fill 0.90/tick), resting (0.15/tick), each with
short ends, venue cancels and 10% lagged reads; lost = resting + 30% of
submits lost after the venue accepted them. Rates are stresses, not
frequencies: the MC ranks designs on the same worlds and predicts nothing.

INVARIANTS (the production design, every profile):
  I1  discovery lag p90 <= LAG_BOUND_S
  I2  QUARANTINE rows per fill <= QUARANTINE_BOUND
  I3  0 venue rate-limit refusals
  I4  0 stalled entries, 0 fills never discovered after the settle
  I5  0 ticks with a PENDING_LOOKUP non-answer held in the book
  I6  0 double exposure; every ERROR is the RULED halt (3 consecutive entries
      the venue ended with nothing executed — `live_lifecycle`'s
      HALT_AFTER_UNFILLED), checked against the venue's own records
  I7  same seed, same numbers (run twice)
PLANTS (each breaks an invariant on the same worlds; `yield` is the twin —
one guard differs):
  no_poll         HEAD                                   -> I1, I2, I4
  book_only       the poll over the book's open orders   -> I4
  adopt_reread    the adopt reads the order again after the lookup found it
                  (HEAD's `_adopt_unknown`)              -> I3 (lost)
  (`static`, the fixed partition, was a plant until the lookup deferral
  landed; with the deferral it is refused on one seed of three, so it is
  reported as a design row, never counted as a plant — research §5)
  no_reserve      the live counter with no reserve       -> I3 (lost)
  trust_one_read  a non-answer applied as an answer      -> I5
  double_query    HEAD's two-QueryOrders sync            -> I3

Usage:  py -3.14 scripts/mc_cl226_inflight_poll.py [--seed N] [--quick] [--record]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import statistics
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_f23_testing_engine as f23  # noqa: E402
from adaptive_apex.execution import venue_call_counter as vcc  # noqa: E402
from adaptive_apex.execution.venue_errors import READ, kraken_error  # noqa: E402
from adaptive_apex.runtime import inflight_poll as ip  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import order_race_harness as h  # noqa: E402
from adaptive_apex.runtime.live_lifecycle import HALT_AFTER_UNFILLED  # noqa: E402

QTY = h.QUANTITY
TICK_S = 5.0                       # `run_live_loop.py`: time.sleep(5)
RECONCILE_EVERY = 12               # `run_live_loop.RECONCILE_EVERY_CYCLES`
TERMINAL = frozenset({"FILLED", "CANCELLED", "CANCELED", "REJECTED", "EXPIRED"})
#: Ticks after the last venue event, so a fill in a world's last tick is not
#: counted as missed: two reconciles (K_MISSES = 2) fit, 2 x 12 + 1. A priori.
SETTLE_TICKS = 25

#: I1. In steady state the poll gets the counter's decay less the dead-man's
#: re-arm and the reconcile: 0.33 - 0.2 - 2/60 = 0.097/s, one read per ~10.3 s
#: = within 3 ticks of a fill; one lagged read adds a tick. (3 + 1) x 5 s.
#: Derived from the counter's documented decay, a priori.
LAG_BOUND_S = 20.0
#: I2: at most one QUARANTINE row per hundred fills. A priori.
QUARANTINE_BOUND = 0.01

PROFILES = {
    "market":  {"fill": 0.90, "short": 0.03, "cancel": 0.02, "lag": 0.10, "lost": 0.0},
    "resting": {"fill": 0.15, "short": 0.02, "cancel": 0.03, "lag": 0.10, "lost": 0.0},
    "lost":    {"fill": 0.15, "short": 0.02, "cancel": 0.03, "lag": 0.10, "lost": 0.30},
}
#: Per tick, a held position is closed by the harness's hand (the bot builds
#: no exit — 447's OCO), so a world sees many entries. A priori.
EXIT_P = 0.10

DESIGNS = ("head", "static", "live", "yield")
PRODUCTION = "live"
PLANTS = ("no_poll", "book_only", "adopt_reread", "no_reserve", "trust_one_read",
          "double_query")
PLANT_DESIGN = {"no_poll": "head"}

#: The private endpoints each adapter method calls, in order, as
#: `live_kraken_adapter.LiveKrakenAdapter` makes them AFTER this fix. A
#: lagged read adds the ClosedOrders fallback where the method has one.
#: Pinned to the adapter's source by the test suite.
ENDPOINTS = {
    "poll_order": ("QueryOrders",),
    "sync_order": ("QueryOrders",),                       # + ClosedOrders if lagged
    "find_order_by_client_id": ("OpenOrders", "ClosedOrders"),  # ClosedOrders only if not open
    "list_open_orders": ("OpenOrders",),
    "get_open_positions": ("BalanceEx",),
    "cancel_all_orders_after": ("CancelAllOrdersAfter",),
    "submit_order": ("AddOrder",),
    "cancel_order": ("CancelOrder",),
}

R24 = {
    "red": [
        "--plant no_poll: HEAD, the reconcile the only follow-up — lag, quarantine rows and stalled entries",
        "--plant book_only: the poll over the book's open orders only — a SHORT or unfilled end is read once and never confirmed",
        "--plant adopt_reread: the adopt reads the order again after the client-id lookup found it (HEAD) — the venue refuses for rate",
        "--plant no_reserve: the live counter with no reserve for the rest of the cycle — the reconcile and the dead-man are refused",
        "--plant trust_one_read: a PENDING_LOOKUP non-answer applied as an answer — the book holds a non-answer",
        "--plant double_query: HEAD's sync_order, two QueryOrders and two fallbacks — the venue refuses for rate",
    ],
    "green": [
        "the production design (live) on market, resting and lost: lag p90 <= 20 s, quarantine <= 0.01 per fill, 0 rate-limit refusals, 0 stalled, 0 undiscovered, 0 non-answers booked, 0 double exposure, every ERROR the ruled halt",
        "each plant's twin is the production design on the same two-stream seeded worlds",
    ],
    "same_path": "the real LiveBot (live_bot.py) with its book, lifecycle, PerIdentityReconciler and journal, on F23's KrakenVenue charging Kraken's counter per endpoint, driven at run_live_loop's cadence; the production InFlightPoller and VenueCallCounter; each plant changes one guard",
    "seeds": {"fixed": [20261014, 20260930], "fresh": "the run day"},
}


class StaticShare:
    """The first build's budget, kept as a plant: a private bucket holding a
    FIXED partition of the venue counter, charged only by the poll."""

    def __init__(self, clock):
        self.clock = clock
        self.level, self.last = 0.0, None
        self.decay = vcc.KRAKEN_DECAY_PER_S - (1.0 / TICK_S + 2.0 / 60.0)
        self.limit = vcc.KRAKEN_LIMIT - 7.0

    def cost_of(self, endpoint):
        return vcc.KRAKEN_COSTS[endpoint]

    def affordable(self, cost, reserve=0.0):
        now = self.clock()
        if self.last is not None:
            self.level = max(0.0, self.level - self.decay * (now - self.last))
        self.last = now
        if self.level + cost > self.limit + 1e-9:
            return False
        self.level += cost
        return True


class YieldingPoller(ip.InFlightPoller):
    """The pre-registered favourite (research §3, D3): the production poll,
    asking nothing while a pending-unknown order exists."""

    def poll(self, bot):
        if getattr(bot, "pending_unknown", None) and ip.in_flight(bot):
            out = ip.PollResult()
            out.deferred.extend(ip.in_flight(bot))
            return out
        return super().poll(bot)


class CountingVenue(f23.KrakenVenue):
    """`KrakenVenue` with Kraken's call counter as truth, refusing over it."""

    def __init__(self, lag_rng: random.Random, lag_p: float, *, head_sync: bool):
        super().__init__()
        self.truth = vcc.kraken_counter(clock=self.server_time)
        self.call_counter = vcc.kraken_counter(clock=self.server_time)
        self.lag_rng, self.lag_p = lag_rng, float(lag_p)
        self.head_sync = head_sync
        self.refused = 0

    def _charge(self, endpoint: str) -> None:
        cost = self.truth.cost_of(endpoint)
        if cost > 0 and self.truth.level() + cost > self.truth.limit + 1e-9:
            self.refused += 1
            self.call_counter.saturate()      # the adapter's own response
            raise kraken_error([vcc.RATE_LIMIT_CODE], READ, endpoint)
        self.truth.charge(endpoint)
        self.call_counter.charge(endpoint)

    def _status(self, order_id, *, fallback: bool):
        self._charge("QueryOrders")
        if self.lag_rng.random() < self.lag_p:
            if fallback:
                self._charge("ClosedOrders")
            self._lag_next_poll = True
        try:
            return f23.KrakenVenue.get_order_status(self, order_id)
        finally:
            self._lag_next_poll = False

    def get_order_status(self, order_id):
        return self._status(order_id, fallback=True)

    def _sync(self, order_id, *, fallback: bool):
        st = self._status(order_id, fallback=fallback)
        fq = st.get("filled_quantity", 0.0) or 0.0
        fills = ([{"order_id": order_id, "symbol": st.get("symbol"),
                   "quantity": fq, "price": st.get("avg_fill_price")}] if fq > 0 else [])
        return {"order_id": order_id, "broker": "kraken", "status": st, "fills": fills}

    def sync_order(self, order_id):
        if self.head_sync:
            # HEAD: `status` and `fills` each call get_order_status, and
            # get_order_fills reads status["filled_quantity"] — KeyError on
            # the PENDING_LOOKUP answer.
            st = self._status(order_id, fallback=True)
            st2 = self._status(order_id, fallback=True)
            if "filled_quantity" not in st2:
                raise KeyError("filled_quantity")
            return {"order_id": order_id, "broker": "kraken", "status": st,
                    "fills": ([{"order_id": order_id, "quantity": st2["filled_quantity"]}]
                              if st2["filled_quantity"] > 0 else [])}
        return self._sync(order_id, fallback=True)

    def poll_order(self, order_id):
        return self._sync(order_id, fallback=False)

    def list_open_orders(self, symbol=None):
        self._charge("OpenOrders")
        return super().list_open_orders(symbol)

    def get_open_positions(self):
        self._charge("BalanceEx")
        return super().get_open_positions()

    def find_order_by_client_id(self, cid):
        """As the adapter does since CL-226: OpenOrders, then ClosedOrders
        only when the order is not open, the listing's own row normalized —
        an answer, never a lagged second read. HEAD's adapter (head_sync)
        queried the order again, with its fallback."""
        match = [oid for oid, c in self.cl.items() if c == cid]
        self._charge("OpenOrders")
        if match and self.orders[match[0]]["status"] == "OPEN":
            oid = match[0]
        else:
            self._charge("ClosedOrders")
            if not match:
                return None
            oid = match[0]
        if self.head_sync:
            return self.get_order_status(oid)
        st = f23.KrakenVenue.get_order_status(self, oid)
        if getattr(self, "adopt_reread", False):
            # the plant: an answer the bot cannot recognise as one, so the
            # adopt falls back to reading the order again (HEAD's path)
            st = {k: v for k, v in st.items() if k != "filled_quantity"}
        return st

    def cancel_all_orders_after(self, timeout_s):
        self._charge("CancelAllOrdersAfter")
        return super().cancel_all_orders_after(timeout_s)

    def short_end(self, oid) -> None:
        o = self.orders[oid]
        o["vol_exec"] = round(o["vol"] * 0.5, 12)
        o["price"] = 100.0
        o["status"] = "CANCELLED"
        self.position_qty += o["vol_exec"]


def _poller(design: str, plant: str | None, venue: CountingVenue):
    if design == "head":
        return None
    if design == "static":
        p = ip.InFlightPoller(counter=StaticShare(venue.server_time), reserve=0.0)
    elif design == "yield":
        p = YieldingPoller(counter=venue.call_counter)
    else:
        p = ip.InFlightPoller(counter=venue.call_counter,
                              reserve=0.0 if plant == "no_reserve" else ip.RESERVE_AFTER_POLL,
                              trust_one_read=(plant == "trust_one_read"))
    if plant == "book_only":
        def book_only(bot, _p=p):
            saved = ip.in_flight
            ip.in_flight = lambda b: [str(ip._field(o, "order_id"))
                                      for o in b.order_book.open_orders()]
            try:
                return ip.InFlightPoller.poll(_p, bot)
            finally:
                ip.in_flight = saved
        p.poll = book_only
    return p


def _status(bot, oid):
    o = bot.order_book.get(oid)
    return None if o is None else ip._field(o, "status")


def _ruled_halt(bot, v: CountingVenue) -> bool:
    """An ERROR is the ruled halt when the lifecycle says so AND the venue's
    own records show the last HALT_AFTER_UNFILLED entries ended unfilled."""
    err = str(bot.lifecycle.position.metadata.get("last_error")
              or getattr(bot.lifecycle.position, "last_error", "") or "")
    if "consecutive entries ended unfilled" not in err:
        return False
    ended = [o for o in v.orders.values() if o["status"] not in ("OPEN",)]
    last = ended[-HALT_AFTER_UNFILLED:]
    return len(last) == HALT_AFTER_UNFILLED and all(
        o["vol_exec"] == 0.0 and o["status"] == "CANCELLED" for o in last)


def cadence(worlds: int, ticks: int, seed: int, *, design: str, profile: str,
            plant: str | None = None) -> dict:
    pr = PROFILES[profile]
    head_sync = design == "head" or plant == "double_query"
    lags, quarantine_rows, fills = [], 0, 0
    wrong_ticks = total_ticks = 0
    doubles = unended = stalled = booked = refused = pending_ticks = 0
    error_ticks = unruled_error_ticks = halts = 0
    peak = 0.0
    tmp = tempfile.mkdtemp(prefix="mc_cl226_")
    try:
        for w in range(worlds):
            ev = random.Random(f"{seed}:{profile}:{w}:events")
            lag = random.Random(f"{seed}:{profile}:{w}:lags")
            v = CountingVenue(lag, pr["lag"], head_sync=head_sync)
            if plant == "double_query":
                v.poll_order = None              # the poll falls back to sync_order
            if plant == "adopt_reread":
                v.adopt_reread = True
            path = os.path.join(tmp, f"w{w}.jsonl")
            log = oel.OrderEventLog(path, clock=v.server_time)
            bot = f23._bot(v, event_log=log, clock=v.server_time,
                           order_poll=_poller(design, plant, v))
            filled_at, halted = {}, False
            for t in range(ticks + SETTLE_TICKS):
                live = t < ticks
                v.tick += 1
                pos = bot.lifecycle.position
                if live and pos.state == "OPEN" and ev.random() < EXIT_P:
                    v.position_qty = 0.0
                    pos.set_state("FLAT")
                    pos.quantity = 0.0
                    pos.entry_order_id = None
                    for o in v.orders.values():
                        if o["status"] in ("FILLED", "CANCELLED") and o["vol_exec"] > 0:
                            o["status"] = "SETTLED"
                if live and pr["lost"] and pos.state == "FLAT" and ev.random() < pr["lost"]:
                    v.fault = "timeout_after_accept"
                oid = v.newest_open()
                if live and oid is not None:
                    u = ev.random()
                    if u < pr["fill"]:
                        v.fill_newest()
                        filled_at[oid] = v.tick
                    elif u < pr["fill"] + pr["short"]:
                        v.short_end(oid)
                        filled_at[oid] = v.tick
                    elif u < pr["fill"] + pr["short"] + pr["cancel"]:
                        v.cancel_newest()
                bot.process_symbol(h._INSTRUMENT)
                if t % RECONCILE_EVERY == RECONCILE_EVERY - 1:
                    bot.reconcile()
                v.fault = None
                pos = bot.lifecycle.position
                for o, at in list(filled_at.items()):
                    if (pos.entry_order_id == o and pos.state != "ENTRY_SUBMITTED") or (
                            pos.entry_order_id != o and _status(bot, o) in TERMINAL):
                        lags.append(v.tick - at)
                        fills += 1
                        del filled_at[o]
                local = float(pos.quantity or 0.0) if pos.state == "OPEN" else 0.0
                total_ticks += 1
                pending_ticks += int(bool(bot.pending_unknown))
                wrong_ticks += int(abs(v.position_qty - local) > 1e-12)
                doubles += int(v.position_qty > QTY + 1e-12)
                if pos.state == "ERROR":
                    error_ticks += 1
                    ruled = _ruled_halt(bot, v)
                    unruled_error_ticks += int(not ruled)
                    if not halted:
                        halts += int(ruled)
                        halted = True
                booked += int(any(_status(bot, ip._field(o, "order_id")) in ip.NOT_AN_ANSWER
                                  for o in bot.order_book.all_orders()))
            unended += len(filled_at)
            pos = bot.lifecycle.position
            eo = pos.entry_order_id
            stalled += int(pos.state == "ENTRY_SUBMITTED" and eo in v.orders
                           and v.orders[eo]["status"] != "OPEN")
            peak = max(peak, v.truth.peak)
            refused += v.refused
            quarantine_rows += sum(1 for r in oel.read(path).rows
                                   if r["kind"] == oel.QUARANTINE)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    lag_s = sorted(x * TICK_S for x in lags)
    q = (lambda p: lag_s[min(len(lag_s) - 1, int(p * len(lag_s)))] if lag_s else None)
    return {"design": design, "plant": plant, "profile": profile, "worlds": worlds,
            "ticks": ticks, "fills_discovered": fills,
            "fills_never_discovered": unended, "stalled_entries": stalled,
            "lag_s_median": statistics.median(lag_s) if lag_s else None,
            "lag_s_p90": q(0.90), "lag_s_max": lag_s[-1] if lag_s else None,
            "quarantine_rows": quarantine_rows,
            "quarantine_rows_per_fill": round(quarantine_rows / max(fills, 1), 4),
            "wrong_picture_share": round(wrong_ticks / max(total_ticks, 1), 4),
            "double_exposure_ticks": doubles, "error_ticks": error_ticks,
            "unruled_error_ticks": unruled_error_ticks, "ruled_halts": halts,
            "booked_non_answer_ticks": booked,
            "rate_limit_refusals": refused, "counter_peak": round(peak, 3),
            # the price of a deferred lookup: ticks blocked on an unknown order
            "pending_unknown_ticks": pending_ticks}


def invariants(row: dict) -> dict:
    return {
        "I1_lag": row["lag_s_p90"] is not None and row["lag_s_p90"] <= LAG_BOUND_S,
        "I2_quarantine": row["quarantine_rows_per_fill"] <= QUARANTINE_BOUND,
        "I3_counter": row["rate_limit_refusals"] == 0,
        "I4_settled": row["stalled_entries"] == 0 and row["fills_never_discovered"] == 0,
        "I5_no_non_answer": row["booked_non_answer_ticks"] == 0,
        "I6_exposure": row["double_exposure_ticks"] == 0 and row["unruled_error_ticks"] == 0,
    }


def run(seed: int, worlds: int, ticks: int) -> dict:
    out = {"seed": seed, "worlds": worlds, "ticks": ticks, "profiles": {}}
    production_green, plants_red = True, {}
    for prof in PROFILES:
        designs = {d: cadence(worlds, ticks, seed, design=d, profile=prof) for d in DESIGNS}
        inv = {d: invariants(r) for d, r in designs.items()}
        production_green &= all(inv[PRODUCTION].values())
        planted = {}
        for p in PLANTS:
            if p in PLANT_DESIGN:
                r = designs[PLANT_DESIGN[p]]
            else:
                r = cadence(worlds, ticks, seed, design=PRODUCTION, profile=prof, plant=p)
            broken = sorted(k for k, ok in invariants(r).items() if not ok)
            planted[p] = {"row": r, "broken": broken}
            plants_red[p] = plants_red.get(p, False) or bool(broken)
        out["profiles"][prof] = {"designs": designs, "invariants": inv, "plants": planted}
    out["production_green"] = production_green
    out["plants_red"] = plants_red
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    worlds, ticks = (20, 120) if a.quick else (60, 240)
    first = run(a.seed, worlds, ticks)
    again = run(a.seed, worlds, ticks)
    deterministic = json.dumps(first, sort_keys=True) == json.dumps(again, sort_keys=True)
    ran = len(first["plants_red"])
    red = sum(first["plants_red"].values())
    green = first["production_green"] and deterministic and red == len(PLANTS)
    verdict = (f"{'GREEN' if green else 'RED'}: production design ({PRODUCTION}) "
               f"{'holds' if first['production_green'] else 'BREAKS'} I1-I6 on "
               f"{len(PROFILES)} profiles; {red} of {len(PLANTS)} plants RED "
               f"({ran} plants ran); I7 determinism {'holds' if deterministic else 'BROKEN'}")
    for prof, blk in first["profiles"].items():
        for d, r in blk["designs"].items():
            print(f"{prof:8s} {d:7s} lag p50/p90/max {r['lag_s_median']}/{r['lag_s_p90']}/"
                  f"{r['lag_s_max']}  q/fill {r['quarantine_rows_per_fill']}  "
                  f"wrong {r['wrong_picture_share']}  stalled {r['stalled_entries']}  "
                  f"undisc {r['fills_never_discovered']}  refused {r['rate_limit_refusals']}  "
                  f"peak {r['counter_peak']}  halts {r['ruled_halts']}  "
                  f"unruled_err {r['unruled_error_ticks']}  pending {r['pending_unknown_ticks']}  "
                  f"fills {r['fills_discovered']}")
        for p, r in blk["plants"].items():
            print(f"{prof:8s}   plant {p:15s} broken {r['broken']}")
    print("VERDICT:", verdict)
    report = {"gate": "mc_cl226_inflight_poll", "verdict": verdict,
              "I7_deterministic": deterministic, "result": first,
              "lag_bound_s": LAG_BOUND_S, "quarantine_bound": QUARANTINE_BOUND,
              "counter": {"limit": vcc.KRAKEN_LIMIT, "decay_per_s": vcc.KRAKEN_DECAY_PER_S,
                          "reserve": ip.RESERVE_AFTER_POLL}}
    from adaptive_apex.governance import gate_report
    rec = (os.path.join("artifacts", f"mc_cl226_inflight_poll_seed{a.seed}_w{worlds}.json")
           if a.record else None)
    print("report:", gate_report.write_report(report, f"mc_cl226_inflight_poll_{a.seed}.json",
                                              record=rec))
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
