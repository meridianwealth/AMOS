"""The F28 gate — `L23 CR-LIVE-PATH-RESIDUE` (faults CL-121, CL-122).

Two arenas, each through the REAL code:

  short      CL-121. The order-race alphabet (`order_race_harness.EVENTS`)
             EXTENDED, in this process only, by three short-fill events, run
             through the real `LiveBot` on F23's Kraken-faithful venue with
             production's K=2 settle:
               PARTIAL     the venue executes half the newest open order's
                           remaining quantity; it stays OPEN (FIX OrdStatus 1)
               CLOSE_SHORT the venue executes half and reports it CLOSED, i.e.
                           FILLED below the request (Kraken's short end; its
                           closed-vs-canceled reading is undocumented)
               STALE_POLL  a poll the venue answers with HALF the executed
                           volume (eventual consistency understating vol_exec)
             A later VENUE_CANCEL of a PARTIAL is a cancel WITH executions.
             The harness's own alphabet is NOT changed: adding events there
             would move every exhaustive count other gates pin.
  lock       CL-122. Real processes against `runtime/account_lock.py`.

THE BEFORE, measured on this tree before any build (2026-10-07, length 5,
Kraken-faithful venue, K=2): 4,749 of 17,448 short-fill orderings latched
lifecycle ERROR holding the venue's quantity as zero — 3,982 at
`sync_order_into_lifecycle` (FILLED short) and 767 at `on_entry_ended`
(cancelled with a fill). The `--plant-policy-error` run must reproduce a
latch count of the same kind: it IS the before, by one word.

Usage:  python scripts/mc_f28_live_path.py [--max-len 5] [--seed N] [--worlds N]
Writes `artifacts/mc_f28_live_path.json`. Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.runtime import order_race_harness as h      # noqa: E402
from adaptive_apex.runtime import live_lifecycle as ll         # noqa: E402
from adaptive_apex.runtime import account_lock as al           # noqa: E402
import mc_f23_testing_engine as f23                            # noqa: E402

R24 = {
    "red": [
        "--plant-policy-error: PARTIAL_ENTRY_POLICY='ERROR' (the ratified R-F16-2 fill clause) — every confirmed short entry latches ERROR again",
        "--plant-no-confirm: a short end adopted on its FIRST read — a stale read that understates vol_exec opens a position smaller than the venue holds",
        "--plant-no-dust: the venue's minimum ignored — a residue no order can exit is opened as a managed position",
        "--plant-no-reread: a re-read of the applied entry treated as before the build — a stale read reporting a full fill short latches ERROR over a correct position",
        "--plant-no-lock: the runner takes no account lock — a second runner starts on one account",
        "--plant-pidfile: a pid-FILE guard in place of the OS lock — a crashed holder's record refuses its own legitimate restart",
    ],
    "green": [
        "S1 Kraken-faithful venue, K=2: 0 short entries latched ERROR above the dust floor",
        "S2 every short ordering whose orders all ended: 0 DIVERGED, 0 DOUBLE_SEND, 0 CRASHED",
        "S3 dust world (floor above half an order): 0 OPEN positions below the floor; every short end below it reads DUST and KEEPS that reason on re-read",
        "S4 orderings with NO short fill: outcome tally identical under ADOPT and ERROR (the build reaches nothing else)",
        "S5 a short entry is adopted at the venue's true executed volume unless two consecutive reads were stale (K=2's stated limit), and every such adoption is raised to the truth by the next true read",
        "L1-L3 a second runner is refused naming the holder; a killed holder's lock is re-taken inside ACQUIRE_TIMEOUT_S; a stale holder record alone refuses nothing",
        "L4 every module building an order-sending LiveBot from build_live_adapter takes the account lock",
    ],
    "same_path": "plants and twins run the same schedules through the same LiveBot, lifecycle and venue, or the same lock path with the same real processes; each plant changes one rule",
    "seeds": {"fixed": [20261007, 20260930], "fresh": "the run day"},
}

PARTIAL, CLOSE_SHORT, STALE_POLL = "PARTIAL", "CLOSE_SHORT", "STALE_POLL"
SHORT_EVENTS = (PARTIAL, CLOSE_SHORT, STALE_POLL)
ALPHABET = h.EVENTS + SHORT_EVENTS
QTY = h.QUANTITY
ART = os.path.join(REPO, "artifacts", "mc_f28_live_path.json")


# ============================================================ arena: short
class ShortVenue(f23.KrakenVenue):
    """F23's Kraken-faithful venue, able to fill SHORT. The per-run event
    modes are class-level queues because `run_schedule` builds the venue."""
    fill_modes: list = []
    lag_modes: list = []
    floor = None

    current = None

    def __init__(self):
        self._stale_next = False
        self.reads: dict = {}           # order id -> [served stale?, ...]
        super().__init__()
        ShortVenue.current = self

    # the harness clears `_lag_next_poll` after every poll; the stale read
    # ends with that same poll, so it rides the same reset
    @property
    def _lag_next_poll(self):
        return self.__dict__.get("_lag", False)

    @_lag_next_poll.setter
    def _lag_next_poll(self, v):
        self.__dict__["_lag"] = v
        if not v:
            self._stale_next = False

    def _execute_half(self):
        oid = self.newest_open()
        if oid is None:
            return None
        o = self.orders[oid]
        half = (o["vol"] - o["vol_exec"]) / 2.0
        o["vol_exec"] += half
        o["price"] = 100.0
        self.position_qty += half
        return oid

    def fill_newest(self):
        mode = ShortVenue.fill_modes.pop(0) if ShortVenue.fill_modes else h.FILL
        if mode == PARTIAL:
            return self._execute_half()
        if mode == CLOSE_SHORT:
            oid = self._execute_half()
            if oid is not None:
                self.orders[oid]["status"] = "FILLED"
            return oid
        oid = self.newest_open()
        if oid is None:
            return None
        o = self.orders[oid]
        self.position_qty += o["vol"] - o["vol_exec"]
        o["status"], o["vol_exec"], o["price"] = "FILLED", o["vol"], 100.0
        return oid

    def arm_lag(self):
        mode = ShortVenue.lag_modes.pop(0) if ShortVenue.lag_modes else h.LAG_POLL
        if mode == STALE_POLL:
            self._stale_next = True
        else:
            super().arm_lag()

    def get_order_status(self, order_id):
        st = super().get_order_status(order_id)
        if "filled_quantity" in st:
            self.reads.setdefault(order_id, []).append(bool(self._stale_next))
        if self._stale_next and "filled_quantity" in st:
            st = dict(st)
            st["filled_quantity"] = st["filled_quantity"] / 2.0
            st["remaining_quantity"] = st["requested_quantity"] - st["filled_quantity"]
        return st

    def dust_floor(self, symbol):
        return ShortVenue.floor


def run_short(schedule, *, floor=None, venue_cls=ShortVenue):
    """One ordering with the extended alphabet, translated onto the
    harness's own events (PARTIAL/CLOSE_SHORT ride FILL, STALE_POLL rides
    LAG_POLL) with the mode queued for the venue to read."""
    seq, fills, lags = [], [], []
    for e in schedule:
        if e in (PARTIAL, CLOSE_SHORT):
            seq.append(h.FILL); fills.append(e)
        elif e == h.FILL:
            seq.append(h.FILL); fills.append(h.FILL)
        elif e == STALE_POLL:
            seq.append(h.LAG_POLL); lags.append(STALE_POLL)
        elif e == h.LAG_POLL:
            seq.append(h.LAG_POLL); lags.append(h.LAG_POLL)
        else:
            seq.append(e)
    ShortVenue.fill_modes, ShortVenue.lag_modes, ShortVenue.floor = fills, lags, floor
    cap = {}
    orig_classify, orig_venue = h._classify, h.ScriptedVenue

    def classify(**kw):
        cap["venue"], cap["bot"] = kw["venue"], kw["bot"]
        return orig_classify(**kw)

    h._classify, h.ScriptedVenue = classify, venue_cls
    try:
        r = h.run_schedule(tuple(seq) + f23.SETTLE_K2, h.Plants(), settle=False)
    finally:
        h._classify, h.ScriptedVenue = orig_classify, orig_venue
    return r, cap["venue"], cap["bot"]


def _kind(r, venue, bot, floor):
    pos = bot.lifecycle.position
    err = pos.last_error or ""
    working = any(o["status"] == "OPEN" and o["vol_exec"] > 0 for o in venue.orders.values())
    if pos.state == "ERROR" and err.startswith("DUST"):
        return "DUST"
    if pos.state == "ERROR" and ("partial_fill" in err or "holds a partial" in err):
        return "LATCHED"
    if working:
        return "WORKING:" + r.outcome
    if pos.state == "OPEN" and floor is not None and float(pos.quantity or 0) < floor:
        return "OPEN_BELOW_FLOOR"
    return r.outcome


@contextlib.contextmanager
def _patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def _plant_ctx(plant):
    if plant == "policy_error":
        return _patched(ll, "PARTIAL_ENTRY_POLICY", "ERROR")
    orig = ll.LiveLifecycleManager.on_entry_short
    if plant == "no_confirm":
        def f(self, order_id, status, filled, price, **kw):
            self.position.metadata["entry_end_observed"] = [
                order_id, status, float(filled), float(price or 0.0)]
            return orig(self, order_id, status, filled, price, **kw)
    elif plant == "no_dust":
        def f(self, order_id, status, filled, price, **kw):
            kw["dust_floor"] = None
            return orig(self, order_id, status, filled, price, **kw)
    elif plant == "no_reread":
        def g(self, order_id, filled, price):
            self.mark_error("partial_fill_not_supported_yet")
            return ll.REREAD_STALE
        return _patched(ll.LiveLifecycleManager, "on_entry_reread", g)
    else:
        return contextlib.nullcontext()
    return _patched(ll.LiveLifecycleManager, "on_entry_short", f)


def short_arena(schedules, *, floor=None, plant=None):
    """Runs every ordering; also records each ADOPTION against the venue's
    true executed volume at that moment (instrumentation on the real
    method, not a plant)."""
    t = Counter()
    first = {}
    #: wrong_qty_not_k2_limit: an adoption at a quantity the venue does not
    #: hold, where the LAST TWO reads the venue served for that order were not
    #: both stale — i.e. NOT the K=2 confirmation's own stated limit.
    wrong = {"adoptions": 0, "wrong_qty": 0, "wrong_qty_not_k2_limit": 0,
             "wrong_qty_final_diverged": 0}
    with _plant_ctx(plant):
        inner = ll.LiveLifecycleManager.on_entry_short

        def rec(self, order_id, *a, **kw):
            out = inner(self, order_id, *a, **kw)
            if out == ll.ENDED_PARTIAL_OPEN:
                v = ShortVenue.current
                truth = v.orders[order_id]["vol_exec"] if v and order_id in v.orders else None
                cur["adopted"] += 1
                if truth is not None and abs(float(self.position.quantity) - truth) > 1e-12:
                    cur["wrong"] += 1
                    served = v.reads.get(order_id, [])
                    if not (len(served) >= 2 and served[-1] and served[-2]):
                        cur["not_k2"] += 1
            return out
        with _patched(ll.LiveLifecycleManager, "on_entry_short", rec):
            for s in schedules:
                cur = {"adopted": 0, "wrong": 0, "not_k2": 0}
                r, venue, bot = run_short(s, floor=floor)
                k = _kind(r, venue, bot, floor)
                t[k] += 1
                first.setdefault(k, " ".join(s))
                wrong["adoptions"] += cur["adopted"]
                if cur["wrong"]:
                    wrong["wrong_qty"] += 1
                    if cur["not_k2"]:
                        wrong["wrong_qty_not_k2_limit"] += 1
                        first.setdefault("WRONG_QTY_NOT_K2_LIMIT", " ".join(s))
                    if r.outcome == "DIVERGED":
                        wrong["wrong_qty_final_diverged"] += 1
    return {"n": sum(t.values()), "classes": dict(sorted(t.items())), "first": first,
            "adoption": wrong}


def _short_orderings(max_len):
    return [tuple(s) for s in h.enumerate_schedules(max_len, alphabet=ALPHABET)
            if any(e in (PARTIAL, CLOSE_SHORT) for e in s)]


def _plain_orderings(max_len):
    return [tuple(s) for s in h.enumerate_schedules(max_len, alphabet=h.EVENTS)]


# ============================================================ arena: lock
_CHILD = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from adaptive_apex.runtime import account_lock as al
lk = al.AccountLock("kraken", lock_dir=sys.argv[2], timeout=float(sys.argv[3]))
try:
    rec = lk.acquire(started="child", entry_point="mc_f28_child")
except al.AccountLockHeld as e:
    print("REFUSED", e, flush=True); sys.exit(3)
print("HELD", rec["pid"], flush=True)
if sys.argv[4] == "hold":
    time.sleep(600)
lk.release()
'''

_PIDFILE_CHILD = r'''
import json, os, sys, time
p = os.path.join(sys.argv[2], "live-kraken.pidfile.json")
if os.path.exists(p):
    print("REFUSED pidfile", open(p).read(), flush=True); sys.exit(3)
json.dump({"pid": os.getpid()}, open(p, "w"))
print("HELD", os.getpid(), flush=True)
if sys.argv[4] == "hold":
    time.sleep(600)
os.remove(p)
'''


def _spawn(src, d, mode, timeout=1.0):
    return subprocess.Popen([sys.executable, "-c", src, REPO, d, str(timeout), mode],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def _kill(p):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/F"], capture_output=True)
    else:
        p.kill()
    p.wait()


def lock_arena(trials: int, *, plant=None) -> dict:
    """L1 a second runner refused; L2 a killed holder's lock re-taken inside
    ACQUIRE_TIMEOUT_S; L3 a stale holder record alone refuses nothing."""
    child = _PIDFILE_CHILD if plant == "pidfile" else _CHILD
    out = {"second_started": 0, "second_refused_naming_pid": 0,
           "restart_after_kill_refused": 0, "restart_after_kill_s": [],
           "stale_record_refused": 0, "trials": trials}
    for _ in range(trials):
        with tempfile.TemporaryDirectory() as d:
            first = _spawn(child, d, "hold")
            assert first.stdout.readline().startswith("HELD")
            if plant == "no_lock":
                second = subprocess.run([sys.executable, "-c", "print('HELD')"],
                                        capture_output=True, text=True)
                started = second.stdout.startswith("HELD")
                msg = second.stdout
            else:
                second = _spawn(child, d, "exit", timeout=0.3)
                msg = second.stdout.read()
                second.wait()
                started = msg.startswith("HELD")
            out["second_started"] += int(started)
            out["second_refused_naming_pid"] += int(
                (not started) and f"pid {first.pid}" in msg)
            _kill(first)
            t0 = time.perf_counter()
            third = _spawn(child, d, "exit", timeout=al.ACQUIRE_TIMEOUT_S)
            msg3 = third.stdout.read()
            third.wait()
            if msg3.startswith("HELD"):
                out["restart_after_kill_s"].append(round(time.perf_counter() - t0, 3))
            else:
                out["restart_after_kill_refused"] += 1
        if plant is None:
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "live-kraken.holder.json"), "w") as fh:
                    json.dump({"pid": 999999, "entry_point": "dead", "started": "x"}, fh)
                p = _spawn(_CHILD, d, "exit")
                m = p.stdout.read(); p.wait()
                out["stale_record_refused"] += int(not m.startswith("HELD"))
    out["restart_after_kill_s_max"] = max(out["restart_after_kill_s"] or [0.0])
    return out


#: F26 / CL-810 (e): what BUILDS a real venue adapter, and what SENDS an
#: order through one. The adapter classes are the live ones under
#: `adaptive_apex/execution/` (`live_*_adapter.py`); the senders are the bot,
#: the adapter's own submit, and the bar loop's send (`bar_orders`).
LIVE_ADAPTER_BUILDERS = frozenset({"build_live_adapter", "LiveKrakenAdapter",
                                   "LiveIBKRAdapter", "LiveBinanceAdapter"})
ORDER_SENDERS = frozenset({"LiveBot", "submit_order", "send_all_then_poll"})


def order_sending_entry_points() -> dict:
    """L4. Every non-test module that BUILDS a live venue adapter
    (`LIVE_ADAPTER_BUILDERS`) and SENDS an order (`ORDER_SENDERS`) must
    construct an `AccountLock`. Read from the AST; the order-race harness and
    the mc gates build fakes and are out of scope by construction, and the
    adapter modules themselves are where a send is DEFINED, not an entry.

    [Dated correction, 2026-12-03, F26 / CL-810 (e), research/R-CL810-order-
    race-residue.md 1.2 and 3.3: the net was "calls BOTH `build_live_adapter(`
    and `LiveBot(`", which saw 2 of the 6 senders on HEAD; the bar loop, T2,
    the crypto probe and the post-only probes build an adapter and submit
    without a `LiveBot`. All held the lock; a seventh would not have been
    seen. The net is now builder AND sender, so it reads behaviour, not one
    pairing of names.]"""
    found = {}
    for top in ("adaptive_apex", "scripts", "tools"):
        for root, _dirs, files in os.walk(os.path.join(REPO, top)):
            if "__pycache__" in root:
                continue
            for fn in files:
                if not fn.endswith(".py"):
                    continue
                p = os.path.join(root, fn)
                try:
                    tree = ast.parse(open(p, encoding="utf-8").read())
                except (SyntaxError, UnicodeDecodeError):
                    continue
                names = set()
                for n in ast.walk(tree):
                    if isinstance(n, ast.Call):
                        f = n.func
                        names.add(f.id if isinstance(f, ast.Name) else
                                  f.attr if isinstance(f, ast.Attribute) else "")
                if names & LIVE_ADAPTER_BUILDERS and names & ORDER_SENDERS:
                    rel = os.path.relpath(p, REPO).replace(os.sep, "/")
                    found[rel] = "AccountLock" in names
    return found


# ============================================================ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-len", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--worlds", type=int, default=3000)
    ap.add_argument("--lock-trials", type=int, default=3)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)

    short = _short_orderings(a.max_len)
    sampled = [tuple(s) for s in h.sample_schedules(a.worlds, seed=a.seed, alphabet=ALPHABET)
               if any(e in (PARTIAL, CLOSE_SHORT) for e in s)]
    plain = _plain_orderings(a.max_len)
    DUST = 0.6 * QTY      # chosen a priori: above half an order, so a half fill is dust

    res = {"max_len": a.max_len, "seed": a.seed, "worlds": a.worlds,
           "short_orderings": len(short), "sampled_short_worlds": len(sampled)}
    res["S_exhaustive"] = short_arena(short)
    res["S_sampled"] = short_arena(sampled)
    res["S_dust"] = short_arena(short, floor=DUST)

    def plain_tally(policy):
        with _patched(ll, "PARTIAL_ENTRY_POLICY", policy):
            t = Counter(h.run_schedule(s).outcome for s in plain)
        return dict(sorted(t.items()))
    res["S4_plain"] = {"ADOPT": plain_tally("ADOPT"), "ERROR": plain_tally("ERROR"),
                       "n": len(plain)}

    plants = {}
    plants["policy_error"] = short_arena(short, plant="policy_error")
    plants["no_confirm"] = short_arena(short, plant="no_confirm")
    plants["no_dust"] = short_arena(short, floor=DUST, plant="no_dust")
    plants["no_reread"] = short_arena(short, plant="no_reread")
    res["lock"] = lock_arena(a.lock_trials)
    plants["no_lock"] = lock_arena(1, plant="no_lock")
    plants["pidfile"] = lock_arena(1, plant="pidfile")
    res["L4_entry_points"] = order_sending_entry_points()
    res["plants"] = plants

    def bad(c):
        return sum(v for k, v in c.items() if k in ("DIVERGED", "DOUBLE_SEND", "CRASHED"))
    ex, sm, du = res["S_exhaustive"]["classes"], res["S_sampled"]["classes"], res["S_dust"]["classes"]
    lk = res["lock"]
    inv = {
        "S1_no_latch": ex.get("LATCHED", 0) == 0 and sm.get("LATCHED", 0) == 0,
        "S2_ended_clean": bad(ex) == 0 and bad(sm) == 0,
        # every short end in the dust world is DUST (its reason intact) or
        # an OPEN position at or above the floor — never a generic latch
        "S3_dust": (du.get("OPEN_BELOW_FLOOR", 0) == 0 and du.get("DUST", 0) > 0
                    and du.get("LATCHED", 0) == 0),
        "S4_unreached": res["S4_plain"]["ADOPT"] == res["S4_plain"]["ERROR"],
        "S5_adopted_true": all(res[k]["adoption"]["wrong_qty_not_k2_limit"] == 0
                               and res[k]["adoption"]["wrong_qty_final_diverged"] == 0
                               and res[k]["adoption"]["adoptions"] > 0
                               for k in ("S_exhaustive", "S_sampled")),
        "L1_refused": lk["second_started"] == 0 and lk["second_refused_naming_pid"] == lk["trials"],
        "L2_retaken": lk["restart_after_kill_refused"] == 0
                      and lk["restart_after_kill_s_max"] < al.ACQUIRE_TIMEOUT_S,
        "L3_stale_record": lk["stale_record_refused"] == 0,
        "L4_wired": bool(res["L4_entry_points"]) and all(res["L4_entry_points"].values()),
    }
    red = {
        "policy_error": plants["policy_error"]["classes"].get("LATCHED", 0) > 0,
        "no_confirm": plants["no_confirm"]["adoption"]["wrong_qty_not_k2_limit"] > 0,
        "no_dust": plants["no_dust"]["classes"].get("OPEN_BELOW_FLOOR", 0) > 0,
        "no_reread": plants["no_reread"]["classes"].get("LATCHED", 0) > 0,
        "no_lock": plants["no_lock"]["second_started"] > 0,
        "pidfile": plants["pidfile"]["restart_after_kill_refused"] > 0,
    }
    green = all(inv.values()) and all(red.values())
    res["invariants"], res["plants_red"] = inv, red
    res["verdict"] = (f"{'GREEN' if green else 'RED'}: {sum(inv.values())} of {len(inv)} "
                      f"invariants, {sum(red.values())} of {len(red)} plants RED "
                      f"({len(red)} plants ran)")
    print(json.dumps({k: res[k] for k in ("verdict", "invariants", "plants_red")}, indent=1))
    if not a.no_write:
        os.makedirs(os.path.dirname(ART), exist_ok=True)
        # wall-clock timings are measurements of this machine, not state:
        # printed, never written, so two runs on one seed are byte-identical
        # (the first draft stripped them from the arena but not the plants)
        timing = ("restart_after_kill_s", "restart_after_kill_s_max")

        def untimed(d):
            return {k: v for k, v in d.items() if k not in timing}
        stable = {k: v for k, v in res.items() if k not in ("lock", "plants")}
        stable["lock"] = untimed(res["lock"])
        stable["plants"] = {k: (untimed(v) if k in ("no_lock", "pidfile") else v)
                            for k, v in res["plants"].items()}
        print(json.dumps({"lock_restart_after_kill_s_max":
                          res["lock"]["restart_after_kill_s_max"]}))
        with open(ART, "w", encoding="utf-8") as fh:
            json.dump(stable, fh, indent=1, sort_keys=True)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
