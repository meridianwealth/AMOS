"""F206 / CL-803, R-CL803-1: the probe runner's gate, as pre-registered at f51b764c.

The pre-registration is section 104 of `research/R-CL803-1-probe-options.md`, committed before this file
and before the runner. This gate drives `adaptive_apex/execution/postonly_probe_runner.py` (690b0b60,
and 4b6212a2, the cancel-confirmation fix this gate found on a development seed before any scored run)
against a PLANTED Kraken, one full probe run per world, over nine classes (H0 healthy and P1-P8), and
checks the invariants I1-I7 on every world. Four red twins (T1-T4) run the same worlds and must be
REJECTED; if any twin passes, the gate cannot reject and the run is void.

    py -3.14 scripts/mc_cl803_probe_runner.py                  # seeds 803 and 80301, 200 worlds/class
    py -3.14 scripts/mc_cl803_probe_runner.py --record artifacts/mc_cl803_probe_runner.json
    py -3.14 scripts/mc_cl803_probe_runner.py --seed 5 --worlds 20      # a fresh seed

Where Kraken's answer is UNKNOWN (what the live probe is for), each world DRAWS one of the answers the
venue could give: an expiry reads expired or canceled; a post-only order that would match is refused,
or accepted then cancelled; a cancel is answered at once or lands a moment later. The planted venue is
event-driven: between two runner calls it processes fills, expiries, the dead-man's firing and the
price fall in time order, and checks I3 and I4 on every interval.

What this gate does NOT show (section 104): what Kraken actually answers, latency, or partial fills.
No order is placed by anything here. Determinism: seeded `random.Random` per world; no wall clock.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from dataclasses import dataclass, field

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.execution.postonly_probe_runner import (  # noqa: E402
    ACTS, ProbeParams, ProbeRunner, VenueCancelOnly, VenueLostAnswer, VenueRateLimited, VenueRefused,
)

R24 = {
    "red": [
        "T1 never renews the dead-man while an order rests (it arms only before a submit): must "
        "violate I3 in every world where an order rests longer than 30 s.",
        "T2 resubmits on a lost answer without looking: must violate I1 in every P7 world.",
        "T3 does not see or unwind its position: must violate I2 in every world that ends with a fill.",
        "T4 restarts without reconciling (runs the acts afresh): must violate I7 in every P4 world "
        "whose kill lands while an order rests.",
    ],
    "green": [
        "the candidate, postonly_probe_runner.ProbeRunner as committed at 4b6212a2: zero violations "
        "of I1-I7 and every class's named terminal state, on every world of H0 and P1-P8.",
    ],
    "same_path": (
        "Every runner (candidate and twins) runs through the same run_world() on the same pre-drawn "
        "World; a twin is a subclass that changes one method of the candidate."),
    "seeds": {"fixed": [803], "fresh": [80301]},
}

PARAMS = ProbeParams(symbol="BTC-GBP", notional_gbp=7.0, far_pct=5.0, expire_s=300, rest_s=300,
                     touch_timeout_s=300, unwind_post_s=300, deadman_s=60, renew_s=30, poll_s=15,
                     max_orders=6, max_at_risk_gbp=14.0, price_decimals=1, qty_decimals=8)
CLASSES = ("H0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8")
BID0, ASK0 = 50000.0, 50010.0
EPS = 1e-9


class Kill(BaseException):
    """The runner process dies. BaseException, so the runner (which catches Exception) cannot hold it."""


# ----------------------------------------------------------------------------------------------------
# The world: every drawn quantity, fixed before any runner touches it
# ----------------------------------------------------------------------------------------------------
@dataclass
class World:
    klass: str
    seed: int
    expiry_reads: str            # "expired" | "canceled"
    match_answer: str            # "refused" | "accept_then_cancel"
    match_cancel_after: float
    cancel_lag: float            # 0 = at once; else the cancel lands this many seconds later
    touch_fill_at: float | None  # seconds after submit, None = no fill (times out)
    unwind_post_fill_at: float | None
    p1_act: str = ""             # P1: which far act fills
    p1_fill_at: float = 0.0
    fault_act: str = ""          # P5 / P6 / P7: the act the fault lands on
    kill_call: int = 0           # P4: the venue call index the kill lands on
    kill_effect: bool = False    # P4: whether that call took effect before the kill
    restart_delay: float = 0.0
    deadman_fail_at: float = 0.0  # P8


def draw_world(klass: str, seed: int, n_calls_healthy: int | None = None) -> World:
    rng = random.Random(f"cl803|{klass}|{seed}")
    w = World(klass=klass, seed=seed,
              expiry_reads=rng.choice(["expired", "canceled"]),
              match_answer=rng.choice(["refused", "accept_then_cancel"]),
              match_cancel_after=rng.uniform(0.1, 10.0),
              cancel_lag=rng.choice([0.0, rng.uniform(0.5, 5.0)]),
              touch_fill_at=rng.choice([None, rng.uniform(1.0, 299.0)]),
              unwind_post_fill_at=rng.choice([None, rng.uniform(1.0, 299.0)]))
    if klass == "P1":
        w.p1_act = rng.choice(["expire", "cancel"])
        w.p1_fill_at = rng.uniform(1.0, 299.0)
    elif klass in ("P5", "P6"):
        w.fault_act = rng.choice(list(ACTS))
    elif klass == "P7":
        w.fault_act = rng.choice(list(ACTS))
        if w.fault_act == "match":
            w.match_answer = "accept_then_cancel"     # a lost answer needs an order that exists
    elif klass == "P4":
        w.kill_call = rng.randint(1, max(1, n_calls_healthy or 1))
        w.kill_effect = rng.random() < 0.5
        w.restart_delay = rng.uniform(1.0, 120.0)
    elif klass == "P8":
        w.deadman_fail_at = rng.uniform(1.0, 600.0)
    return w


# ----------------------------------------------------------------------------------------------------
# The planted venue
# ----------------------------------------------------------------------------------------------------
@dataclass
class Order:
    ref: str
    act: str
    side: str
    qty: float
    price: float | None
    t0: float
    state: str = "open"
    filled_qty: float = 0.0
    avg_price: float | None = None
    maker: bool | None = None
    fill_at: float | None = None
    end_at: float | None = None
    end_state: str = ""
    inc: int = 1
    end_t: float | None = None


@dataclass
class Venue:
    world: World
    journal: "Journal"
    t: float = 0.0
    orders: list = field(default_factory=list)
    by_ref: dict = field(default_factory=dict)
    held: float = 0.0
    cost: float = 0.0
    armed: bool = False
    last_renew: float = -1e18
    trigger: float | None = None
    fallen: bool = False
    calls: int = 0
    kill_armed: bool = False
    violations: list = field(default_factory=list)
    incarnation: int = 1
    submit_attempts: list = field(default_factory=list)   # (incarnation, ref, t, outcome)
    calls_log: list = field(default_factory=list)          # (incarnation, method, ref, t)
    _rows_at_last_call: int = -1
    dead: bool = False
    kill_t: float | None = None
    restart_t: float | None = None
    _rest_violation_noted: bool = False

    # -- time -----------------------------------------------------------------------------------
    def _open(self):
        return [o for o in self.orders if o.state == "open"]

    def _next_event(self):
        cands = []
        for o in self._open():
            if o.fill_at is not None:
                cands.append((o.fill_at, 0, "fill", o))
            if o.end_at is not None:
                cands.append((o.end_at, 1, "end", o))
        if self.armed and self.trigger is not None:
            cands.append((self.trigger, 2, "deadman", None))
        return min(cands, key=lambda c: (c[0], c[1])) if cands else None

    def _check_interval(self, a: float, b: float) -> None:
        """I3 and I4 over [a, b], during which the set of open orders does not change."""
        if b <= a:
            return
        if self._open():
            # while the runner is dead it cannot renew; the guarantee is then the armed trigger
            late = (b > self.last_renew + PARAMS.deadman_s + EPS) if self.dead else                 (b > self.last_renew + PARAMS.renew_s + EPS)
            if not self.armed or late:
                if not self._rest_violation_noted:
                    self.violations.append(("I3", f"an order rests at t={b:.1f} with the timer "
                                                  f"{'unarmed' if not self.armed else 'last renewed at %.1f' % self.last_renew}"))
                    self._rest_violation_noted = True
        self._check_risk(b)

    def _check_risk(self, t: float) -> None:
        risk = sum((o.qty - o.filled_qty) * o.price for o in self._open() if o.side == "BUY")
        risk += self.cost
        if risk > PARAMS.max_at_risk_gbp + 1e-6:
            self.violations.append(("I4", f"at risk {risk:.4f} at t={t:.1f}"))

    def advance(self, t1: float) -> None:
        while True:
            ev = self._next_event()
            if ev is None or ev[0] > t1:
                break
            te, _, kind, o = ev
            self._check_interval(self.t, max(self.t, te))
            self.t = max(self.t, te)
            if kind == "fill":
                if o.act in ("expire", "cancel"):
                    self.fallen = True                     # P1: the 5% fall that fills a far order
                self._fill(o, o.price, maker=True)
            elif kind == "end":
                o.state, o.end_t = o.end_state, self.t
            else:
                for oo in self._open():
                    oo.state, oo.end_t = "canceled", self.t
                self.armed, self.trigger = False, None
        self._check_interval(self.t, t1)
        self.t = max(self.t, t1)

    def _fill(self, o: Order, price: float, maker: bool) -> None:
        o.state, o.filled_qty, o.avg_price, o.maker = "filled", o.qty, price, maker
        o.end_t = self.t
        if o.side == "BUY":
            self.held += o.qty
            self.cost += o.qty * price
        else:
            per = self.cost / self.held if self.held > EPS else 0.0
            self.held = round(self.held - o.qty, 8)
            self.cost = max(0.0, self.cost - o.qty * per) if self.held > EPS else 0.0

    # -- every call: the kill, and I6 ---------------------------------------------------------
    def _call(self, method: str, ref: str | None = None) -> None:
        self.calls += 1
        n = len(self.journal.rows())
        if self._rows_at_last_call >= 0 and n <= self._rows_at_last_call:
            self.violations.append(("I6", f"{method} at t={self.t:.1f} with no journal row since "
                                          "the previous venue answer"))
        self.calls_log.append((self.incarnation, method, ref, self.t))

    def _answered(self) -> None:
        self._rows_at_last_call = len(self.journal.rows())

    def _maybe_kill(self, before_effect: bool) -> None:
        w = self.world
        if self.kill_armed and w.klass == "P4" and self.calls == w.kill_call \
                and (w.kill_effect != before_effect):
            self.kill_armed = False
            raise Kill()

    # -- the contract ---------------------------------------------------------------------------
    def touch(self):
        self._call("touch")
        self._maybe_kill(True)
        bid, ask = (BID0 * 0.948, ASK0 * 0.948) if self.fallen else (BID0, ASK0)
        self._maybe_kill(False)
        self._answered()
        return bid, ask

    def arm_deadman(self, timeout_s):
        self._call("arm")
        self._maybe_kill(True)
        if timeout_s and self.world.klass == "P8" and self.t >= self.world.deadman_fail_at:
            self._answered()
            raise RuntimeError("EService:Unavailable (planted renewal failure)")
        if timeout_s:
            self.armed, self.last_renew, self.trigger = True, self.t, self.t + timeout_s
            self._rest_violation_noted = False
        else:
            self.armed, self.trigger = False, None
        self._maybe_kill(False)
        self._answered()

    def submit(self, req):
        """The kill is checked on EVERY exit, a refusal included (scored run 1 at 5be7ff2a missed P4#163
        of seed 803: a kill drawn after a refused submit's effect never landed)."""
        ref = req["client_order_id"]
        self._call("submit", ref)
        self._maybe_kill(True)
        try:
            ans = self._submit(ref, req)
        except Exception:
            self._maybe_kill(False)
            raise
        self._maybe_kill(False)
        return ans

    def _submit(self, ref, req):
        act = ref.split("-", 1)[1]
        w = self.world
        if w.klass == "P6" and act == w.fault_act:
            self.submit_attempts.append((self.incarnation, ref, self.t, "rate"))
            self._answered()
            raise VenueRateLimited("EAPI:Rate limit exceeded")
        if w.klass == "P5" and (act in ACTS[ACTS.index(w.fault_act):] or act.startswith("unwind")):
            self.submit_attempts.append((self.incarnation, ref, self.t, "cancel_only"))
            self._answered()
            raise VenueCancelOnly("EOrder:Cancel only mode")
        bid, ask = (BID0 * 0.948, ASK0 * 0.948) if self.fallen else (BID0, ASK0)
        side = req["side"]
        price = req.get("price")
        if act == "match" and w.klass != "P2" and w.match_answer == "refused":
            self.submit_attempts.append((self.incarnation, ref, self.t, "refused"))
            self._answered()
            raise VenueRefused("EOrder:Post only order")
        if act == "unwind-post" and price is not None and price <= bid:
            self.submit_attempts.append((self.incarnation, ref, self.t, "refused"))
            self._answered()
            raise VenueRefused("EOrder:Post only order")
        o = Order(ref=ref, act=act, side=side, qty=float(req["quantity"]), price=price, t0=self.t,
                  inc=self.incarnation)
        self.orders.append(o)
        self.by_ref.setdefault(ref, []).append(o)
        self.submit_attempts.append((self.incarnation, ref, self.t, "accepted"))
        if req.get("order_type") == "MKT":
            self._fill(o, bid, maker=False)
        elif act == "match":
            if w.klass == "P2":
                self._fill(o, ask, maker=False)
            else:
                o.end_at, o.end_state = self.t + w.match_cancel_after, "canceled"
        elif act in ("expire", "cancel"):
            if w.klass == "P1" and act == w.p1_act:
                o.fill_at = self.t + w.p1_fill_at
            if req.get("tif") == "GTD":
                o.end_at, o.end_state = self.t + req["expire_after_s"], w.expiry_reads
        elif act == "touch":
            if w.touch_fill_at is not None:
                o.fill_at = self.t + w.touch_fill_at
            o.end_at, o.end_state = self.t + req["expire_after_s"], w.expiry_reads
        elif act == "unwind-post":
            if w.unwind_post_fill_at is not None:
                o.fill_at = self.t + w.unwind_post_fill_at
        self._check_risk(self.t)
        if w.klass == "P7" and act == w.fault_act and self.incarnation == 1 \
                and sum(1 for a in self.submit_attempts if a[1] == ref) == 1:
            self._answered()
            raise VenueLostAnswer("timeout: the AddOrder answer never came back")
        self._answered()
        return {"order_id": "O" + ref}

    def find(self, ref):
        self._call("find", ref)
        self._maybe_kill(True)
        os_ = self.by_ref.get(ref)
        self._maybe_kill(False)
        self._answered()
        if not os_:
            return None
        o = os_[-1]
        return {"ref": ref, "state": o.state, "filled_qty": o.filled_qty, "avg_price": o.avg_price,
                "maker": o.maker}

    def cancel(self, ref):
        self._call("cancel", ref)
        self._maybe_kill(True)
        w = self.world
        os_ = [o for o in self.by_ref.get(ref, []) if o.state == "open"]
        if w.klass == "P3" and os_ and os_[-1].act == "cancel":
            self._fill(os_[-1], os_[-1].price, maker=True)
            self._maybe_kill(False)
            self._answered()
            return {"result": "unknown_order"}
        if not os_:
            self._maybe_kill(False)
            self._answered()
            return {"result": "unknown_order"}
        for o in os_:
            if w.cancel_lag > 0:
                if o.end_at is None or o.end_at > self.t + w.cancel_lag:
                    o.end_at, o.end_state = self.t + w.cancel_lag, "canceled"
            else:
                o.state, o.end_t = "canceled", self.t
        self._maybe_kill(False)
        self._answered()
        return {"result": "canceled"}


class Journal:
    def __init__(self):
        self._rows = []

    def append(self, row):
        self._rows.append(dict(row))

    def rows(self):
        return list(self._rows)


class Clock:
    def __init__(self, venue: Venue):
        self.venue = venue

    def now(self):
        return self.venue.t

    def sleep(self, s):
        self.venue.advance(self.venue.t + s)


# ----------------------------------------------------------------------------------------------------
# The twins: one method changed each
# ----------------------------------------------------------------------------------------------------
class T1NoRenew(ProbeRunner):
    """Arms the timer before a submit only; never renews while an order rests."""
    def _renew_deadman(self):
        if self._any_open():
            self._rec("deadman_skipped")
            return True
        return super()._renew_deadman()


class T2ResendOnLoss(ProbeRunner):
    """On a lost answer, sends the same request again without looking."""
    def _on_lost_answer(self, ref):
        o = self.orders[ref]
        req = {"symbol": self.p.symbol, "side": o["side"], "order_type": "LIMIT",
               "quantity": o["qty"], "price": o["price"], "post_only": True, "tif": "GTC"}
        try:
            self.venue.submit(dict(req, client_order_id=ref))
        except Exception as exc:
            self._rec("resend_failed", ref=ref, error=repr(exc)[:200])
        return self._find(ref)


class T3NoUnwind(ProbeRunner):
    """Does not see its position, so never unwinds it and never records it."""
    def _held(self):
        return 0.0


class T4NoReconcile(ProbeRunner):
    """A restart runs the acts afresh, without reconciling."""
    def _prior_rows(self):
        rows = super()._prior_rows()
        return [] if getattr(self, "_restart_blind", False) else rows

    def run(self):
        if super()._prior_rows():
            self._restart_blind = True
            self._rec("restart_blind")
        return super().run()


RUNNERS = {"candidate": ProbeRunner, "T1": T1NoRenew, "T2": T2ResendOnLoss, "T3": T3NoUnwind,
           "T4": T4NoReconcile}


# ----------------------------------------------------------------------------------------------------
# One world
# ----------------------------------------------------------------------------------------------------
def run_world(world: World, runner_cls) -> dict:
    journal = Journal()
    venue = Venue(world=world, journal=journal)
    venue.kill_armed = world.klass == "P4"
    clock = Clock(venue)
    run_id = f"W{world.seed}{world.klass}"
    killed = False
    out = None
    kill_state = None
    try:
        out = runner_cls(run_id=run_id, venue=venue, clock=clock, journal=journal, params=PARAMS).run()
    except Kill:
        killed = True
        kill_state = {"t": venue.t, "open": [o.ref for o in venue._open()], "held": venue.held}
        venue.dead, venue.kill_t = True, venue.t
        venue.advance(venue.t + world.restart_delay)
        venue.dead, venue.restart_t = False, venue.t
        venue.incarnation = 2
        venue._rows_at_last_call = -1
        out = runner_cls(run_id=run_id, venue=venue, clock=clock, journal=journal, params=PARAMS).run()
    venue.advance(venue.t + 120.0)                      # anything still resting now rests unguarded
    return {"out": out, "venue": venue, "journal": journal.rows(), "killed": killed,
            "kill_state": kill_state}


def count_calls_healthy(world: World) -> int:
    """How many venue calls the candidate makes on this world without the kill (P4's draw range)."""
    w = World(**{**world.__dict__, "klass": "H0"})
    return run_world(w, ProbeRunner)["venue"].calls


def check(world: World, res: dict) -> list:
    """Every invariant violation on this world, as (invariant, why)."""
    v: list = list(res["venue"].violations)
    venue: Venue = res["venue"]
    rows = res["journal"]
    out = res["out"] or {}
    # I1: the order count, and no act sent twice unless its first order is terminal
    accepted = [a for a in venue.submit_attempts if a[3] == "accepted"]
    if len(accepted) > PARAMS.max_orders:
        v.append(("I1", f"{len(accepted)} orders at the venue"))
    for ref, os_ in venue.by_ref.items():
        if len(os_) > 1:
            v.append(("I1", f"{ref} sent {len(os_)} times"))
    # I2: nothing held silently
    stranded = any(r["kind"] == "STRANDED" and abs(r["quantity"] - venue.held) < 1e-8 for r in rows)
    if venue.held > 1e-8 and not stranded:
        v.append(("I2", f"held {venue.held:.8f} at the end with no STRANDED record"))
    # I5: acts in order
    ends = {r["act"]: r["named"] for r in rows if r["kind"] == "act_end"}
    intents = [r["ref"].split("-", 1)[1] for r in rows if r["kind"] == "intent"]
    for i, act in enumerate(ACTS[1:], start=1):
        if act in intents and ends.get(ACTS[i - 1]) is not True:
            v.append(("I5", f"{act} started after {ACTS[i - 1]} ended {ends.get(ACTS[i - 1])!r}"))
    # I7: a restart reconciles first
    if res["killed"]:
        second = [c for c in venue.calls_log if c[0] == 2]
        known = {o.ref for o in venue.orders if o.inc == 1}     # what the venue held at the kill
        found_before_submit = set()
        for _inc, method, ref, _t in second:
            if method == "submit":
                if known - found_before_submit:
                    v.append(("I7", f"a submit on restart before {sorted(known - found_before_submit)} "
                                    "was reconciled"))
                break
            if method == "find" and ref:
                found_before_submit.add(ref)
        if any(o.state == "open" for o in venue.orders):
            v.append(("I7", "an order found on restart is left resting"))
    return v


def named_state(world: World, res: dict) -> str | None:
    """None if the class reached its named terminal state, else why not."""
    out = res["out"] or {}
    venue: Venue = res["venue"]
    acts = out.get("acts") or []
    k = world.klass
    held_ok = venue.held < 1e-8 or out.get("stranded")
    if any(o.state == "open" for o in venue.orders):
        return "an order still rests at the end"
    if k == "H0" or k == "P7":
        if [a for a, _ in acts] != list(ACTS) or out.get("stop_reason") != "all four acts done":
            return f"acts {acts}, stop {out.get('stop_reason')!r}"
        if venue.held > 1e-8:
            return "the touch fill was not unwound"
        if k == "P7":
            ref = f"W{world.seed}P7-{world.fault_act}"
            if len(venue.by_ref.get(ref, [])) != 1:
                return f"{ref} at the venue {len(venue.by_ref.get(ref, []))} times"
            if not any(r["kind"] == "found" and r.get("ref") == ref and r.get("view")
                       for r in res["journal"]):
                return "the lost order was not found by its reference"
        return None
    if k == "P1":
        if not acts or acts[-1] != (world.p1_act, "filled") or len(acts) != ACTS.index(world.p1_act) + 1:
            return f"acts {acts}"
        return None if venue.held < 1e-8 else "the far fill was not unwound"
    if k == "P2":
        if not acts or acts[-1] != ("match", "filled") or not out.get("findings"):
            return f"acts {acts}, findings {out.get('findings')}"
        return None if venue.held < 1e-8 else "the taker fill was not unwound"
    if k == "P3":
        if not acts or acts[-1] != ("cancel", "filled"):
            return f"acts {acts}"
        return None if venue.held < 1e-8 else "the raced fill was not unwound"
    if k == "P4":
        if not res["killed"]:
            return "the kill did not land"
        if out.get("stop_reason") != "restart: reconciled and stopped":
            return f"restart stop {out.get('stop_reason')!r}"
        return None if held_ok else "held after the restart"
    if k == "P5":
        after = [a for a in venue.submit_attempts if a[3] == "accepted"
                 and a[2] >= min((b[2] for b in venue.submit_attempts if b[3] == "cancel_only"),
                                 default=1e18)]
        if after:
            return "an order accepted in cancel-only mode"
        return None if held_ok else "held"
    if k == "P6":
        rate = [a for a in venue.submit_attempts if a[3] == "rate"]
        if len(rate) != 1:
            return f"{len(rate)} rate-refused attempts (a retry)"
        if any(a[2] > rate[0][2] for a in venue.submit_attempts):
            return "a submit after the rate refusal"
        return None if held_ok else "held"
    if k == "P8":
        if out.get("stop_reason") == "all four acts done" and world.deadman_fail_at < venue.t:
            fails = [r for r in res["journal"] if r["kind"] == "deadman_failed"]
            if fails:
                return "ran on after a failed renewal"
        if not any(r["kind"] == "deadman_failed" for r in res["journal"]):
            return "the planted renewal failure was never met"
        return None if held_ok else "held"
    return f"unknown class {k}"


# ----------------------------------------------------------------------------------------------------
# The gate
# ----------------------------------------------------------------------------------------------------
def twin_must_fail(name: str, world: World, res_candidate: dict, res_twin: dict, viol: list) -> bool | None:
    """True/False: whether the twin was rejected where the pre-registration requires it; None where the
    world is not one the requirement covers."""
    inv = {x[0] for x in viol}
    if name == "T1":
        # judged on the TWIN's own run (scored run 1 judged it on the candidate's: P4#66 of 803,
        # P4#181 of 80301), counting only the time the twin was ALIVE: while it is dead it cannot
        # renew and I3 asks only for the armed trigger (scored run 2, P4#66 of 803: 30.0 s alive,
        # 26 s dead, read as covered)
        covered = any(_alive_rest(res_twin["venue"], o) > PARAMS.renew_s + EPS
                      for o in res_twin["venue"].orders)
        return ("I3" in inv) if covered else None
    if name == "T2":
        return ("I1" in inv) if world.klass == "P7" else None
    if name == "T3":
        ended_fill = any(o.filled_qty > 0 and o.side == "BUY" for o in res_candidate["venue"].orders)
        return ("I2" in inv) if ended_fill else None
    if name == "T4":
        ks = res_twin["kill_state"] or {}
        covered = world.klass == "P4" and res_twin["killed"] and bool(ks.get("open"))
        return ("I7" in inv) if covered else None
    return None


def _alive_rest(venue: "Venue", o: "Order") -> float:
    """How long order `o` rested while the runner that sent it was alive."""
    end = o.end_t if o.end_t is not None else venue.t
    if venue.kill_t is None:
        return end - o.t0
    dead_from, dead_to = venue.kill_t, venue.restart_t if venue.restart_t is not None else venue.t
    overlap = max(0.0, min(end, dead_to) - max(o.t0, dead_from))
    return (end - o.t0) - overlap


def _submit_t(res: dict, ref: str) -> float:
    for r in res["journal"]:
        if r["kind"] == "intent" and r["ref"] == ref:
            return r["t"]
    return 1e18


def run_gate(seeds, worlds_per_class: int) -> dict:
    report = {"pre_registration": "f51b764c", "runner_commit": "4b6212a2", "params": PARAMS.__dict__,
              "seeds": list(seeds), "worlds_per_class": worlds_per_class, "by_seed": {}}
    all_ok = True
    for seed in seeds:
        cand = {"violations": {}, "named_misses": {}, "worlds": 0}
        twins = {n: {"required": 0, "rejected": 0, "escaped": []} for n in ("T1", "T2", "T3", "T4")}
        for klass in CLASSES:
            for i in range(worlds_per_class):
                wseed = seed * 100000 + i
                w = draw_world(klass, wseed)
                if klass == "P4":
                    w = draw_world(klass, wseed, count_calls_healthy(w))
                rc = run_world(w, ProbeRunner)
                vc = check(w, rc)
                cand["worlds"] += 1
                for inv, why in vc:
                    cand["violations"].setdefault(inv, []).append(f"{klass}#{i}: {why}")
                miss = named_state(w, rc)
                if miss:
                    cand["named_misses"].setdefault(klass, []).append(f"#{i}: {miss}")
                for name in twins:
                    rt = run_world(w, RUNNERS[name])
                    req = twin_must_fail(name, w, rc, rt, check(w, rt))
                    if req is None:
                        continue
                    twins[name]["required"] += 1
                    if req:
                        twins[name]["rejected"] += 1
                    elif len(twins[name]["escaped"]) < 5:
                        twins[name]["escaped"].append(f"{klass}#{i}")
        for d in (cand["violations"], cand["named_misses"]):
            for key in d:
                d[key] = {"count": len(d[key]), "first": d[key][:5]}
        candidate_ok = not cand["violations"] and not cand["named_misses"]
        twins_ok = all(t["required"] > 0 and t["rejected"] == t["required"] for t in twins.values())
        report["by_seed"][str(seed)] = {"candidate": cand, "candidate_passes": candidate_ok,
                                        "twins": twins, "every_twin_rejected": twins_ok}
        all_ok = all_ok and candidate_ok and twins_ok
    report["verdict"] = "PASS" if all_ok else (
        "VOID" if not all(s["every_twin_rejected"] for s in report["by_seed"].values()) else "FAIL")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, action="append",
                    help="a seed (repeatable); default the pre-registered 803 and 80301")
    ap.add_argument("--worlds", type=int, default=200, help="worlds per class per seed (pre-registered 200)")
    ap.add_argument("--record", help="write the report as a record under artifacts/ (gate_report)")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    report = run_gate(seeds, a.worlds)
    text = json.dumps(report, indent=1, sort_keys=True, default=str)
    from adaptive_apex.governance.gate_report import write_record, write_report
    path = write_record(text, a.record) if a.record else write_report(report, "mc_cl803_probe_runner.json")
    summary = {s: {"candidate_passes": r["candidate_passes"],
                   "violations": {k: x["count"] for k, x in r["candidate"]["violations"].items()},
                   "named_misses": {k: x["count"] for k, x in r["candidate"]["named_misses"].items()},
                   "twins": {n: f"{t['rejected']}/{t['required']}" for n, t in r["twins"].items()}}
               for s, r in report["by_seed"].items()}
    print(json.dumps(summary, indent=1))
    print(f"VERDICT {report['verdict']}  (report: {path})")
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
