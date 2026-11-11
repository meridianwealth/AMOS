"""CL-557 gate: does the tester's own refresher keep every stepped leg current,
at a bounded vendor cost, where the arrangement before it did not?

    py -3.14 scripts/mc_cl557_tester_bar_refresh.py [--seed N] [--plant P] [--out PATH]

Every world runs the SHIPPED `adaptive_apex.testing.bar_refresh.refresh_due`
(the same reading T1's cache read meets, R-TB-4's trusted reading on real
sidecars written by `market_data._completeness_sidecar`) against a planted
vendor, on the shipped venue clocks, in a temporary cache. Nothing live is
read or written and no vendor is asked.

THE WORLD. Five legs, one per clock the tester holds: BTC-USD.CC (UTC day),
EURUSD.FOREX (17:00 New York), AMD.US (NYSE), BHP.AU (ASX) and ABBN.SW (no
clock: the day rule). Each bar is PUBLISHED at its close plus a lag drawn per
world and class from the vendor's own stated windows (EODHD, B: NYSE/NASDAQ
within 15 minutes, other exchanges 2-3 hours; 24/7 unstated, drawn 0-2 h),
widened four-fold, with LATE bars (published 6-30 h after close) at a
world rate of 0-10%. A 24/7 vendor read also returns the forming day. The
tester cycles hourly with up to 10 minutes' start jitter for 14 days.

THE BASELINE (the arrangement before CL-557, measured on our stores, research
note section 3): no tester refresh; the cache is rewritten only when the
creation loop's sweep visits, a Poisson process whose mean gap is drawn per
world from 4-16 h (the measured median first sight was 6-12 h).

INVARIANTS (pre-registered, before the first run):
  I1 FRESH: under the refresher, no T1 step holds a VENUE-CLOCK leg without
     a bar that was published at least one full cycle (plus jitter) before
     the step, unless the vendor memory deferred that leg's ask since.
     (Amended after the first run, before any acceptance: a clockless
     venue's final bar is withheld by R-TB-4 whatever its age, so its
     staleness is reported against the bar R-TB-4 permits — the newest
     published bar but one — and not graded.)
  I2 NO NEEDLESS ASK: on a venue-clock leg, no ask is made while the newest
     closed bar is held.
  I3 ONE ASK: at most one ask per leg per cycle.
  I4 FORMING: a 24/7 row written while its day was forming is never read as
     held (the forming-bar plant must turn I1 RED).
  I5 MEMORY: no ask is made where the vendor memory said defer.
  I6 BETTER: the refresher's stale-step share is below the baseline's in at
     least 95% of worlds, and a one-sided sign test over worlds gives p < 0.01
     (materiality: the comparison is paired per world, so its noise is the
     between-world spread, which the sign test reads).
  I7 COST: asks per leg per day stay at or below the cycles per day, and the
     median is reported per class (a cost, never a pass condition beyond the
     bound).
A plant changes one thing on the same path and must turn its clause RED.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import random
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
from adaptive_apex.runtime import bar_scheduler as bs  # noqa: E402
from adaptive_apex.testing import bar_refresh as br  # noqa: E402

UTC = dt.timezone.utc
LEGS = (("BTC-USD.CC", "crypto"), ("EURUSD.FOREX", "fx"), ("AMD.US", "us"),
        ("BHP.AU", "session"), ("ABBN.SW", "noclock"))
LAG_H = {"crypto": (0.0, 2.0), "fx": (0.0, 2.0), "us": (0.0, 0.25),
         "session": (2.0, 3.0), "noclock": (2.0, 3.0)}
START = dt.datetime(2026, 10, 5, 0, 30, tzinfo=UTC)
DAYS = 14
CYCLE_S = 3600.0
JITTER_S = 600.0
N_WORLDS = 12
PLANTS = ("forming-bar", "never-ask", "ask-always", "ignore-memory")

R24 = {
    "red": [
        "--plant forming-bar: the refresher reads every row as held (no R-TB-4 "
        "reading). I1 RED - a 24/7 row written while forming is read as the "
        "closed bar, so the closed bar is never asked for.",
        "--plant never-ask: the refresher never asks. I1 and I6 RED - the "
        "stepped legs are as stale as the baseline, which proves I1's zero "
        "comes from the asks.",
        "--plant ask-always: every leg is asked every cycle. I2 RED - asks "
        "while the bar is held.",
        "--plant ignore-memory: the memory's deferral is overridden. I5 RED.",
    ],
    "green": ["no plant: the shipped refresher on every world; I1-I7."],
    "same_path": ("Every policy and plant runs refresh_due and reading from "
                  "adaptive_apex/testing/bar_refresh.py on the same pre-drawn "
                  "world; a plant changes one function or one argument."),
    "seeds": {"fixed": [20261111, 20261112],
              "fresh": "--seed, any value; figures reproduce exactly on a repeat"},
}


# ------------------------------------------------------------------ the world

def _bars(symbol, clock, rng, lag_lo, lag_hi, late_rate):
    """[(label, close, published)] for every trading day in the window."""
    out = []
    day = START.date() - dt.timedelta(days=5)
    end = (START + dt.timedelta(days=DAYS + 1)).date()
    while day <= end:
        if clock.kind is None:
            # no clock: a weekday bar closing 16:30 UTC (the world's truth;
            # the refresher does not know it)
            b = ((dt.datetime.combine(day, dt.time(8), UTC),
                  dt.datetime.combine(day, dt.time(16, 30), UTC))
                 if day.weekday() < 5 else None)
        else:
            b = clock.bounds(day)
            if b is not None:
                # the oracle's close is the RULED one, read from its owner: a
                # bar is not deliverable before R-TB-4 may hold it (amendment
                # 2, after the second run: the clock's 21:00 UTC close for FX
                # is three hours before the venue calendar's daily bar close)
                from adaptive_apex.data_vendors.bar_completeness import (
                    session_close_utc, venue_for)
                v = venue_for(symbol)
                rc = session_close_utc(v, day) if v else None
                if rc is not None and rc > b[1]:
                    b = (b[0], rc)
        if b is not None:
            lag = rng.uniform(lag_lo, lag_hi) * 3600 * rng.uniform(1.0, 4.0)
            if rng.random() < late_rate:
                lag = rng.uniform(6, 30) * 3600
            pub = b[1] + dt.timedelta(seconds=lag)
            if out and pub < out[-1][2]:
                pub = out[-1][2]           # a vendor publishes in order
            out.append((day.isoformat(), b[1], pub))
        day += dt.timedelta(days=1)
    return out


class World:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.seed = seed
        self.late = rng.uniform(0.0, 0.10)
        self.visit_gap_h = rng.uniform(4.0, 16.0)
        self.bars = {}
        for sym, cls in LEGS:
            lo, hi = LAG_H[cls]
            self.bars[sym] = _bars(sym, bs.clock_for(sym), rng, lo, hi, self.late)
        n = DAYS * 24
        self.cycles = [START + dt.timedelta(seconds=k * CYCLE_S + rng.uniform(0, JITTER_S))
                       for k in range(n)]
        self.visits = {}
        for sym, _ in LEGS:
            t, vs = START, []
            while t < START + dt.timedelta(days=DAYS):
                t += dt.timedelta(hours=rng.expovariate(1.0 / self.visit_gap_h))
                vs.append(t)
            self.visits[sym] = vs
        self.defer = {sym: set(k for k in range(n) if rng.random() < 0.03) for sym, _ in LEGS}

    def vendor_rows(self, sym, at):
        """What the vendor returns at `at`: every published bar, and for a
        24/7 series the forming day."""
        rows = [(lab, 100.0 + i) for i, (lab, c, p) in enumerate(self.bars[sym]) if p <= at]
        clock = bs.clock_for(sym)
        if clock.kind is not None and clock.venue in ("utc_day", "fx"):
            for i, (lab, c, p) in enumerate(self.bars[sym]):
                b = clock.bounds(dt.date.fromisoformat(lab))
                if b and b[0] <= at < b[1] and lab not in {r[0] for r in rows}:
                    rows.append((lab, 99.0 + i))
            rows.sort()
        return rows


def _publish(cache, sym, rows, at):
    stem = sym.replace("/", "-").replace(".", "_")
    side = {"symbol": sym, "vendor": "EODHD", "field": "close", "interval": "1d",
            "fetched_on": at.date().isoformat(), "bars": len(rows),
            "first": rows[0][0], "last": rows[-1][0]}
    side.update(md._completeness_sidecar(rows, symbol=sym, interval="1d",
                                         observed_at=at.isoformat(), source="eodhd"))
    # the world's temporary cache: `write_record` writes a path outside the
    # artifacts folder as is (it guards records, not scratch)
    write_record("date,value\n" + "\n".join(f"{a},{b}" for a, b in rows),
                 cache / f"{stem}_daily.csv")
    write_record(json.dumps(side), cache / f"{stem}_daily.provenance.json")


class Door:
    """The data door double over the temporary cache: a read returns what was
    last published; a refresh publishes what the vendor shows at the ask."""

    def __init__(self, world, cache):
        self.world, self.cache, self.now = world, cache, None
        self.held = {}
        self.asks = []

    def publish(self, sym, at):
        rows = self.world.vendor_rows(sym, at)
        if rows:
            _publish(self.cache, sym, rows, at)
            self.held[sym] = rows

    def __call__(self, spec, *, interval, fetched_on, refresh=False, observed_at=None):
        sym = spec["symbol"]
        if refresh:
            self.asks.append((sym, self.now))
            self.publish(sym, self.now)
        return list(self.held.get(sym, []))


class Mem:
    def __init__(self, world, ignore=False):
        self.world, self.ignore, self.k = world, ignore, 0
        self.deferred_asked = 0
        self.last_defer = {}

    def decide(self, key, *, vendor, now):
        sym = key.split("@")[0]
        defer = self.k in self.world.defer.get(sym, ())
        if defer:
            self.last_defer[sym] = now

        class D:
            pass
        d = D()
        d.ask = (not defer) or self.ignore
        d.reason = "planted deferral"
        if defer and self.ignore:
            self.deferred_asked += 1
        return d

    def record_success(self, *a, **k):
        pass

    def record_failure(self, *a, **k):
        pass


def _final_held(world, sym, held_label, cached_rows):
    """The newest label at or before `held_label` whose CACHED value is the
    bar's final value: a row cached while its day was forming carries the
    right date and the wrong value, which is what T1 would consume.
    (Amendment 3, after the forming-bar plant read GREEN on I1: the oracle
    compared labels only.)"""
    if held_label is None:
        return None
    final = {lab: 100.0 + i for i, (lab, c, p) in enumerate(world.bars[sym])}
    for lab, v in reversed(cached_rows):
        if lab <= held_label and final.get(lab) == v:
            return lab
    return None


def _staleness(world, sym, held_label, at):
    """(stale, hours since the oldest published bar not held) at `at`. For a
    clockless venue the newest published bar is excluded: R-TB-4 withholds
    it whatever its age, so it is never the refresher's to deliver."""
    pub = [(lab, p) for lab, c, p in world.bars[sym] if p <= at and c <= at]
    if bs.clock_for(sym).kind is None:
        pub = pub[:-1]
    missing = [p for lab, p in pub if held_label is None or lab > held_label]
    if not missing:
        return False, 0.0
    return True, (at - min(missing)).total_seconds() / 3600.0


def run_world(world, policy, plant=None):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl557_"))
    cache = tmp / "cache"
    cache.mkdir()
    door = Door(world, cache)
    for sym, _ in LEGS:
        door.publish(sym, START - dt.timedelta(hours=1))
    rows = [{"strategy_id": f"S-{i}", "instrument": s, "interval": "1d"}
            for i, (s, _) in enumerate(LEGS)]
    mem = Mem(world, ignore=(plant == "ignore-memory"))
    saved = br.held_bars
    if plant == "forming-bar":
        br.held_bars = lambda series, *a, **k: (list(series), "PLANTED")
    out = {"steps": 0, "stale": 0, "steps_noclock": 0, "stale_noclock": 0,
           "ages_noclock": [], "fresh_violations": 0, "needless": 0,
           "double": 0, "ages": [], "asks": {s: 0 for s, _ in LEGS},
           "deferred_asked": 0}
    vis = {s: list(v) for s, v in world.visits.items()}
    try:
        for k, at in enumerate(world.cycles):
            mem.k = k
            door.now = at
            # the creation loop's visits run under BOTH policies, as they do live
            for sym, _ in LEGS:
                while vis[sym] and vis[sym][0] <= at:
                    door.publish(sym, vis[sym].pop(0))
            if policy == "refresher" and plant != "never-ask":
                pre = {t.symbol: br.reading(t, door.held.get(t.symbol, []), at,
                                            cache_dir=cache).held_label
                       for t in br.targets(rows)}
                before = len(door.asks)
                if plant == "ask-always":
                    for sym, _ in LEGS:
                        door({"symbol": sym}, interval="1d", fetched_on="", refresh=True)
                else:
                    br.refresh_due(str(tmp), at, rows=rows, fetch=door, memory=mem,
                                   record=False, cache_dir=cache)
                mine = door.asks[before:]
                seen = set()
                for sym, _ in mine:
                    if sym in seen:
                        out["double"] += 1
                    seen.add(sym)
                    out["asks"][sym] += 1
                # I2: was the newest closed bar already held before the ask?
                for sym, _ in mine:
                    clock = bs.clock_for(sym)
                    if clock.kind is None:
                        continue
                    closed = [lab for lab, c, p in world.bars[sym] if c <= at]
                    if closed and pre.get(sym) == closed[-1]:
                        out["needless"] += 1
            # T1's step reads what is held now
            for t in br.targets(rows):
                r = br.reading(t, door.held.get(t.symbol, []), at, cache_dir=cache)
                held = _final_held(world, t.symbol, r.held_label, door.held.get(t.symbol, []))
                stale, age = _staleness(world, t.symbol, held, at)
                noclock = bs.clock_for(t.symbol).kind is None
                if stale:
                    out["stale_noclock" if noclock else "stale"] += 1
                    out["ages_noclock" if noclock else "ages"].append(age)
                    deferred = mem.last_defer.get(t.symbol)
                    if (not noclock and age * 3600 > CYCLE_S + JITTER_S + 1
                            and not (policy == "refresher" and deferred is not None
                                     and deferred >= at - dt.timedelta(hours=age))):
                        out["fresh_violations"] += 1
                if noclock:
                    out["steps_noclock"] += 1
                else:
                    out["steps"] += 1
        out["deferred_asked"] = mem.deferred_asked
    finally:
        br.held_bars = saved
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def _sign_p(wins, n):
    """One-sided sign test: P(X >= wins | n, 1/2)."""
    return sum(math.comb(n, i) for i in range(wins, n + 1)) / 2 ** n


def run(seeds, plant=None, n_worlds=N_WORLDS):
    worlds = [World(s * 1000 + w) for s in seeds for w in range(n_worlds)]
    inv = {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7")}
    shares_r, shares_b, better, ages_r, ages_b = [], [], 0, [], []
    nc_r, nc_b = [], []
    asks_per_leg_day = {cls: [] for _, cls in LEGS}
    detail = {"fresh_violations": 0, "needless": 0, "double": 0, "deferred_asked": 0}
    for w in worlds:
        r = run_world(w, "refresher", plant)
        b = run_world(w, "baseline")
        sr, sb = r["stale"] / r["steps"], b["stale"] / b["steps"]
        shares_r.append(sr)
        shares_b.append(sb)
        better += sr < sb
        ages_r += r["ages"]
        ages_b += b["ages"]
        nc_r.append(r["stale_noclock"] / max(1, r["steps_noclock"]))
        nc_b.append(b["stale_noclock"] / max(1, b["steps_noclock"]))
        for k in detail:
            detail[k] += r[k]
        for sym, cls in LEGS:
            asks_per_leg_day[cls].append(r["asks"][sym] / DAYS)
    n = len(worlds)
    p = _sign_p(better, n)
    if detail["fresh_violations"]:
        inv["I1"] = False
    if detail["needless"]:
        inv["I2"] = False
    if detail["double"]:
        inv["I3"] = False
    if plant == "forming-bar" and not detail["fresh_violations"]:
        inv["I4"] = False          # the plant must be caught by I1
    if detail["deferred_asked"]:
        inv["I5"] = False
    if not (better >= math.ceil(0.95 * n) and p < 0.01):
        inv["I6"] = False
    if any(max(v) > 24 for v in asks_per_leg_day.values()):
        inv["I7"] = False

    def med(xs):
        xs = sorted(xs)
        return round(xs[(len(xs) - 1) // 2], 3) if xs else None

    def q90(xs):
        xs = sorted(xs)
        return round(xs[int(0.9 * (len(xs) - 1))], 2) if xs else None
    return {"gate": "mc_cl557_tester_bar_refresh", "seeds": list(seeds), "plant": plant,
            "worlds": n, "invariants": inv, "detail": detail,
            "stale_share": {"refresher_median": med(shares_r), "baseline_median": med(shares_b)},
            "stale_hours_past_publication": {
                "refresher": {"median": med(ages_r), "p90": q90(ages_r)},
                "baseline": {"median": med(ages_b), "p90": q90(ages_b)}},
            "noclock_stale_share": {"refresher_median": med(nc_r),
                                    "baseline_median": med(nc_b)},
            "better_worlds": better, "sign_p": p,
            "asks_per_leg_day": {c: {"median": med(v), "max": round(max(v), 2)}
                                 for c, v in asks_per_leg_day.items()}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = run(a.seed or R24["seeds"]["fixed"], a.plant, a.worlds)
    text = json.dumps(res, indent=1)
    print(text)
    if a.out:
        write_record(text, a.out)
    green = all(res["invariants"].values())
    return 0 if (green if a.plant is None else not green) else 1


if __name__ == "__main__":
    sys.exit(main())
