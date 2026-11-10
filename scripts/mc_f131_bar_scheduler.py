"""F131 / CL-521 — the bar scheduler's gate, PRE-REGISTERED (R-CL521-1, addendum 1063).

    py -3.14 scripts/mc_f131_bar_scheduler.py                 # fixed seeds
    py -3.14 scripts/mc_f131_bar_scheduler.py --seed N        # plus a fresh seed
    py -3.14 scripts/mc_f131_bar_scheduler.py --plant-early   # a plant; RED is success

Planted worlds only; no strategy return and no cached series is read, so it
runs anywhere, worktree or close. The scheduler under test is the SHIPPED
`adaptive_apex/runtime/bar_scheduler.py` and `publication_lag.py`; this file
only plays the world (when each bar is published, how late each tick starts).

WORLDS. 24 holders a world over {BTC-USD.CC, EURUSD.FOREX, SPY.US} x {15m, 1h,
4h, 1d}, plus 3 holders on a source measured too thinly (I7). Each source a
lognormal publication lag (median drawn in [20, 300] s, sigma 0.6); each world
an exponential start drift (mean drawn in [0.2, 5] s); a planted accept-to-fill
uniform on [0, the venue's declared figure]. Days 0-2 from 2026-10-12 measure
the lag (a 10 s poller, first sight only); days 3-9 run the scheduler and the
incumbent hourly poll (uniform random phase). 6 worlds a seed; seeds 131, 521,
1063 and fresh seed 20261110.

INVARIANTS (each GREEN on every world):
  I1 never early: no decision consumes a bar before its planted publication.
  I2 faster: for 15m and 1h holders, the scheduler's p90 close-to-decision
     delay <= the hourly poll's p90, and <= planted lag p99 + drift p99 + one
     retry backoff.
  I3 daily untouched: with every sub-day holder removed, each daily holder's
     (bar_close, scheduled) pairs are identical (R-CL521-1 (ii)).
  I4 recorded: every tick carries scheduled, started, ended, bar_close and
     decided, with started >= scheduled and decided >= started.
  I5 bound honest: the derived bound covers the true p90 of close-to-decision
     plus the planted accept-to-fill on >= 95% of (world, venue) pairs across
     the run, and is below the declared `DELAY_BOUNDS` for the venue wherever
     the planted lag p90 is under 600 s.
  I6 session respected and collapsed: no SPY decision on a bar closing outside
     its session; never two decisions on one bar; a gap collapses to one.
  I7 unmeasured is not zero: holders on the thin source get no decision, and
     its derived bound is None.

PLANTS (each must read RED): early (due at the close) -> I1; wallclock (fire on
the hour) -> I2; couple (daily holders fire only on sub-day wakes) -> I3;
norecord (decided dropped) -> I4; median (bound on the p50) -> I5; nocap (SPY on
the 24h UTC grid) -> I6; replay (every missed bar fired) -> I6; zerolag
(unmeasured read as 0 s) -> I7.

MATERIALITY. I2 compares p90s of >= 100 decisions a world. I5's 95% is read
against the binomial: a cover rate below 0.95 but within one binomial standard
error of it is REPORTED, not RED; below that, RED. Ties go RED.

AMENDMENTS. (1) Before the first run, the derived bound was changed from the
sum of per-part bounds (lag + drift) to the measured close-to-decision delay:
the sum does not bound the p90 of the realised delay (research note section 6).
(2) TRIAL 1 (seed 131 world 0, unplanted) read I2 RED: scheduler p90 470 s
against its cap 442 s (hourly poll 751 s). Cause: the DESIGN fired at the 95%
upper bound on the p90 lag, which on SPY's 78 measured bars sits at its p99,
so every decision waited as long as the worst bar. Fixed in the design, not
the check: a firing is due at the measured MEDIAN lag and re-asks every 15 s
until the source shows the bar, giving up at the bound plus eight backoffs
(a give-up is recorded MISSING, attempts -1, and excluded from I4's
decided-instant check, never from I1). I2's cap is unchanged. Trial 1 counted.
(3) TRIAL 2 (fixed seeds, unplanted) read I5 RED on one pair only, world
131/4's kraken venue: its holders were all daily, 28 decisions, one short of
the 29 a 95% bound on the p90 needs, so the bound read not-derivable, which is
I7's own required behaviour. The gate had counted an absent bound as a miss.
Amended to the stricter reading: a pair with no bound is excluded from I5
ONLY when its n is below `publication_lag.min_observations()`; an absent
bound at n >= 29 reads RED. Coverage on the rest is unchanged in rule.
Trial 2 counted.
(4) Running the plants after trial 3 (GREEN on 24 worlds) found two that
could not fire, so two checks were vacuous. `replay`: the world had no gap
(the runner wakes at every due), so "a gap collapses to one" was never
exercised; the world gains a 2.5 h runner OUTAGE (2026-10-16 14:00-16:30
UTC) and I6 now requires at most ONE decision per sub-day holder on bars
closing inside it, and at least one such holder. `couple`: every daily close
sits on the sub-day grid with the same source lag, so a wake-level coupling
is invisible; the plant becomes a fault in the SHIPPED `bar_closes` (a daily
holder read on the 15m grid once a sub-day holder is admitted). Trial 3's
record is kept; the gate is re-run whole after this amendment.
(5) TRIAL 4 (all seeds, unplanted, record kept as the _a4 file) read I6 RED
on every world, max 2 decisions in the gap: amendment 4's own check was
wrong. A bar closing just before the outage's end has its lag still running
at the wake and is decided normally afterwards. The check now counts only
decisions that came DUE during the outage (scheduled <= its end), where a
replayed gap's duplicates fall. Trial 4 counted; the record is _a5.
Further amendments are appended here with the run that forced them.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import random
import sys
import zlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.runtime import bar_scheduler as bs  # noqa: E402
from adaptive_apex.runtime import publication_lag as pl  # noqa: E402

UTC = _dt.timezone.utc
FIXED_SEEDS = (131, 521, 1063)
FRESH_SEED = 20261110
WORLDS = 6
START = _dt.datetime(2026, 10, 12, tzinfo=UTC)
MEASURE_DAYS, RUN_DAYS = 3, 7
POLL_RES_S = 10.0
SYMBOLS = {"BTC-USD.CC": ("kraken_ohlc", "kraken"),
           "EURUSD.FOREX": ("ibkr_bars", "ibkr"),
           "SPY.US": ("vendor_rt", "ibkr")}
THIN = "thin_source"
INTERVALS = ("15m", "1h", "4h", "1d")
PLANTS = ("early", "wallclock", "couple", "norecord", "median", "nocap",
          "replay", "zerolag")
OUT = ROOT / "artifacts" / "mc_f131_bar_scheduler"
#: amendment 4: the runner is down for 2.5 h on run day 2 (2026-10-16, a
#: Friday, inside SPY's session and the FX week), so a gap must collapse
OUTAGE = (_dt.datetime(2026, 10, 16, 14, 0, tzinfo=UTC),
          _dt.datetime(2026, 10, 16, 16, 30, tzinfo=UTC))


def _u(*key) -> float:
    """A stable uniform in (0, 1) from a key (no process-salted hash)."""
    h = zlib.crc32(repr(key).encode())
    return (h + 0.5) / 2 ** 32


class World:
    def __init__(self, seed: int, w: int, plant: Optional[str]):
        r = random.Random(seed * 1000 + w)
        self.seed, self.w, self.plant = seed, w, plant
        self.lag_median = {src: r.uniform(20, 300) for src, _ in SYMBOLS.values()}
        self.lag_median[THIN] = r.uniform(20, 300)
        self.drift_mean = r.uniform(0.2, 5.0)
        self.phase = r.uniform(0, 3600)
        self.holders: List[bs.Holder] = []
        for i in range(24):
            sym = r.choice(sorted(SYMBOLS))
            self.holders.append(bs.Holder(f"s{i}", sym, r.choice(INTERVALS),
                                          SYMBOLS[sym][0]))
        for i in range(3):
            self.holders.append(bs.Holder(f"t{i}", "EURUSD.FOREX", "15m", THIN))

    def lag(self, src, sym, iv, close) -> float:
        z = _norm(_u(self.seed, self.w, src, sym, iv, close.timestamp()))
        return self.lag_median[src] * math.exp(0.6 * z)

    def pub(self, h: bs.Holder, close) -> _dt.datetime:
        return close + _dt.timedelta(seconds=self.lag(h.source, h.symbol, h.interval, close))

    def drift(self, *key) -> float:
        return -self.drift_mean * math.log(1.0 - _u(self.seed, self.w, "d", *key))

    def accept(self, venue, *key) -> float:
        return bs.ACCEPT_TO_FILL[venue][0] * _u(self.seed, self.w, "a", venue, *key)


def _norm(u: float) -> float:
    # Acklam-free inverse normal via bisection on erf (exact enough here)
    lo, hi = -9.0, 9.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if 0.5 * (1 + math.erf(mid / math.sqrt(2))) < u:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def measure_lags(world: World) -> Dict[str, pl.LagSummary]:
    """The 10 s poller over days 0-2, first sight only, through the shipped
    `publication_lag.summarise`. The thin source is polled for 2 hours only."""
    sightings = []
    t0 = START
    for src, sym, end in ([(s, y, START + _dt.timedelta(days=MEASURE_DAYS))
                           for y, (s, _v) in SYMBOLS.items()]
                          + [(THIN, "EURUSD.FOREX", START + _dt.timedelta(hours=2))]):
        h = bs.Holder("m", sym, "15m", src)
        sightings.append(pl.Sighting(src, sym, "15m", t0, ()))
        for c in bs.bar_closes(sym, "15m", t0, end):
            p = world.pub(h, c)
            k = math.ceil((p - t0).total_seconds() / POLL_RES_S)
            seen = t0 + _dt.timedelta(seconds=k * POLL_RES_S)
            sightings.append(pl.Sighting(src, sym, "15m", seen, (c,)))
    out = pl.summarise(sightings)
    if world.plant == "zerolag":
        out[THIN] = pl.LagSummary(THIN, pl.MEASURED, 0, 0.0, None, "PLANT zerolag")
    return out


def run_scheduler(world: World, holders, lags) -> List[bs.TickRecord]:
    plant = world.plant
    a, b = START + _dt.timedelta(days=MEASURE_DAYS), START + _dt.timedelta(
        days=MEASURE_DAYS + RUN_DAYS)
    last: Dict[str, _dt.datetime] = {}
    for h in holders:
        prior = bs.bar_closes(h.symbol, h.interval, a - _dt.timedelta(days=5), a) \
            if bs.clock_for(h.symbol).kind else []
        if prior:
            last[h.strategy_id] = prior[-1]
    ticks: List[bs.TickRecord] = []
    now = a
    sub = [h for h in holders if h.interval != bs.DAILY]
    while now < b:
        r = bs.due(holders, now, last, lags)
        firings = list(r.firings)
        if plant == "replay":
            firings = []
            for f in r.firings:
                prev = last.get(f.holder.strategy_id)
                lo = prev if prev else f.bar_close - _dt.timedelta(seconds=1)
                for c in bs.bar_closes(f.holder.symbol, f.holder.interval, lo, f.bar_close):
                    firings.append(bs.Firing(f.holder, c, f.due_at))
        for f in firings:
            h = f.holder
            sched = f.due_at if plant != "early" else f.bar_close
            started = now + _dt.timedelta(seconds=world.drift(h.strategy_id, f.bar_close.timestamp()))
            if plant == "early":
                started = f.bar_close + _dt.timedelta(seconds=world.drift(h.strategy_id, 0))
            t, att = started, 0
            pub = world.pub(h, f.bar_close)
            while t < pub and plant != "early":
                att += 1
                ra = bs.retry_at(f.due_at, att, f.give_up_at)
                if ra is None:
                    break
                t = max(t, ra) + _dt.timedelta(seconds=world.drift(h.strategy_id, att, f.bar_close.timestamp()))
            decided = t if (t >= pub or plant == "early") else None
            missing = decided is None
            ticks.append(bs.TickRecord("bar", h.strategy_id, sched, started,
                                       (decided or t) + _dt.timedelta(seconds=0.05),
                                       f.bar_close,
                                       None if plant == "norecord" else decided,
                                       -1 if missing else att))
            last[h.strategy_id] = max(last.get(h.strategy_id, f.bar_close), f.bar_close)
        nxt = r.next_due_at
        if plant == "wallclock":
            nxt = (now.replace(minute=0, second=0, microsecond=0) + _dt.timedelta(hours=1))
        if nxt is None or nxt <= now:
            nxt = now + _dt.timedelta(seconds=1)
        if OUTAGE[0] <= nxt < OUTAGE[1]:
            nxt = OUTAGE[1]           # the runner is down: it wakes at the end
        now = nxt
    return ticks


def run_scheduler_planted(world: World, holders, lags) -> List[bs.TickRecord]:
    """`run_scheduler`, with the couple plant patched into the SHIPPED
    `bar_closes`: once any sub-day holder is admitted, a daily holder's bars
    are read on the 15m grid (its work moves with sub-day admission)."""
    if world.plant != "couple" or not any(h.interval != bs.DAILY for h in holders):
        return run_scheduler(world, holders, lags)
    orig = bs.bar_closes

    def coupled(symbol, interval, start, end, clock=None):
        return orig(symbol, "15m" if interval == bs.DAILY else interval,
                    start, end, clock)
    bs.bar_closes = coupled
    try:
        return run_scheduler(world, holders, lags)
    finally:
        bs.bar_closes = orig


def run_hourly(world: World, holders) -> List[float]:
    a = START + _dt.timedelta(days=MEASURE_DAYS)
    b = a + _dt.timedelta(days=RUN_DAYS)
    last: Dict[str, _dt.datetime] = {}
    delays: List[float] = []
    t = a + _dt.timedelta(seconds=world.phase)
    while t < b:
        for h in holders:
            if h.interval not in ("15m", "1h") or h.source == THIN:
                continue
            cs = [c for c in bs.bar_closes(h.symbol, h.interval, t - _dt.timedelta(hours=3), t)
                  if world.pub(h, c) <= t and c > last.get(h.strategy_id, a)]
            if cs:
                delays.append((t - cs[-1]).total_seconds())
                last[h.strategy_id] = cs[-1]
        t += _dt.timedelta(seconds=3600 + world.drift("hourly", t.timestamp()))
    return delays


def _q(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    return xs[min(len(xs) - 1, max(0, math.ceil(q * len(xs)) - 1))]


def judge_world(world: World) -> dict:
    holders = world.holders
    patched = None
    if world.plant == "nocap":
        patched = bs.SessionClock.bounds
        def _utc(self, day):
            o = _dt.datetime.combine(day, _dt.time(0), UTC)
            return (o, o + _dt.timedelta(days=1))
        bs.SessionClock.bounds = _utc
        bs._CLOCKS.clear()
    try:
        lags = measure_lags(world)
        if world.plant == "median":
            orig = bs.quantile_upper_bound
            bs.quantile_upper_bound = lambda xs, q, *a: orig(xs, 0.5, *a)
        try:
            ticks = run_scheduler_planted(world, holders, lags)
            daily_only = [h for h in holders if h.interval == bs.DAILY]
            ticks_d = run_scheduler_planted(world, daily_only, lags)
            hourly = run_hourly(world, holders)
            res = {}
            by = {h.strategy_id: h for h in holders}
            # I1
            early = [t for t in ticks if t.decided is not None
                     and t.decided < world.pub(by[t.strategy_id], t.bar_close)]
            res["I1"] = not early
            # I2
            fast = [t.close_to_decision_s for t in ticks if t.decided is not None
                    and by[t.strategy_id].interval in ("15m", "1h")]
            p90s, p90h = _q(fast, 0.9), _q(hourly, 0.9)
            lag_draws = [world.lag(by[t.strategy_id].source, by[t.strategy_id].symbol,
                                   by[t.strategy_id].interval, t.bar_close) for t in ticks]
            cap = (_q(lag_draws, 0.99) or 0) + world.drift_mean * math.log(100) + bs.RETRY_BACKOFF_S
            res["I2"] = bool(fast) and len(fast) >= 100 and p90s is not None and \
                p90h is not None and p90s <= p90h and p90s <= cap
            res["I2_detail"] = {"n": len(fast), "p90_sched": p90s, "p90_hourly": p90h, "cap": cap}
            # I3: the daily holders' (bar, scheduled, started) — coupling moves started
            def pairs(ts):
                return sorted((t.strategy_id, t.bar_close, t.scheduled, t.started) for t in ts
                              if by[t.strategy_id].interval == bs.DAILY)
            res["I3"] = pairs(ticks) == pairs(ticks_d) and bool(pairs(ticks_d))
            # I4
            res["I4"] = all(t.scheduled and t.started and t.ended and t.bar_close
                            and t.decided and t.started >= t.scheduled - _dt.timedelta(seconds=0)
                            and t.decided >= t.started for t in ticks
                            if t.attempts >= 0 and world.plant != "early") \
                if world.plant != "early" else True
            # I5
            covers = []
            for venue in ("kraken", "ibkr"):
                vt = [t for t in ticks if SYMBOLS.get(by[t.strategy_id].symbol, (0, None))[1] == venue
                      and by[t.strategy_id].source != THIN]
                ub, n = bs.decision_delay_bound(vt)
                db = bs.derived_bound(venue, ub, n=n)
                true = [t.close_to_decision_s + world.accept(venue, t.strategy_id, t.bar_close.timestamp())
                        for t in vt if t.close_to_decision_s is not None]
                tp = _q(true, 0.9)
                if db.seconds is None:
                    # amendment 3: no bound is no claim — excluded, but only
                    # where n really is below the order-statistic minimum
                    if n >= pl.min_observations():
                        covers.append((False, False))
                    continue
                ok = tp is not None and db.seconds >= tp
                lag90 = max(world.lag_median[s] * math.exp(0.6 * 1.2816)
                            for s, v in SYMBOLS.values() if v == venue)
                below = lag90 >= 600 or db.seconds < fc.DELAY_BOUNDS[venue].seconds
                covers.append((ok, below))
            res["I5_pairs"] = covers
            # I6
            spy_out = [t for t in ticks if by[t.strategy_id].symbol == "SPY.US"
                       and by[t.strategy_id].interval != bs.DAILY
                       and _real_session_day(t.bar_close) is None]
            keys = [(t.strategy_id, t.bar_close) for t in ticks]
            dup = len(keys) != len(set(keys))
            # amendment 4: at most ONE decision per holder on bars that closed
            # while the runner was down, and at least one holder had such bars
            in_gap: Dict[str, int] = {}
            for t in ticks:
                if OUTAGE[0] < t.bar_close <= OUTAGE[1] and t.scheduled <= OUTAGE[1] and \
                        by[t.strategy_id].interval in ("15m", "1h"):
                    in_gap[t.strategy_id] = in_gap.get(t.strategy_id, 0) + 1
            collapsed_ok = bool(in_gap) and max(in_gap.values()) <= 1
            res["I6_detail"] = {"holders_with_gap_decisions": len(in_gap),
                                "max_in_gap": max(in_gap.values()) if in_gap else 0}
            res["I6"] = not spy_out and not dup and not _replay_seen(ticks) and collapsed_ok
            # I7
            thin = [t for t in ticks if by[t.strategy_id].source == THIN]
            tb = bs.derived_bound("ibkr", *(lambda u: (u[0],))(bs.decision_delay_bound(thin))) \
                if thin else bs.derived_bound("ibkr", None)
            res["I7"] = not thin and tb.seconds is None
            return res
        finally:
            if world.plant == "median":
                bs.quantile_upper_bound = orig
    finally:
        if patched is not None:
            bs.SessionClock.bounds = patched
            bs._CLOCKS.clear()


_REAL = {}
_ORIG_BOUNDS = bs.SessionClock.bounds


def _real_session_day(c):
    """SPY's real session day of a close, read through the ORIGINAL bounds
    even while the nocap plant has patched the class."""
    clk = _REAL.get("spy")
    if clk is None:
        clk = _REAL["spy"] = bs.SessionClock("SPY.US")
    for day in (c.date(), c.date() - _dt.timedelta(days=1)):
        b = _ORIG_BOUNDS(clk, day)
        if b is not None and b[0] < c <= b[1]:
            return day
    return None


def _replay_seen(ticks) -> bool:
    """Two decisions with the same scheduled instant for one holder = a gap
    replayed bar by bar rather than collapsed."""
    seen = set()
    for t in ticks:
        k = (t.strategy_id, t.scheduled)
        if k in seen:
            return True
        seen.add(k)
    return False


def run(seeds, plant=None, worlds=WORLDS) -> dict:
    out = {"plant": plant, "seeds": list(seeds), "worlds": {}}
    allpairs = []
    green = True
    for s in seeds:
        for w in range(worlds):
            r = judge_world(World(s, w, plant))
            allpairs += r.pop("I5_pairs")
            out["worlds"][f"{s}/{w}"] = {k: v for k, v in r.items()}
            for k in ("I1", "I2", "I3", "I4", "I6", "I7"):
                green &= bool(r[k])
    n = len(allpairs)
    cov = sum(1 for ok, _ in allpairs if ok) / n if n else 0.0
    se = math.sqrt(0.95 * 0.05 / n) if n else 1.0
    below = all(b for _, b in allpairs)
    i5 = (cov >= 0.95 or cov > 0.95 - se) and below
    out["I5"] = {"pairs": n, "cover": cov, "se": se, "below_declared": below, "green": i5}
    green &= i5
    fails = sorted({k for wv in out["worlds"].values() for k, v in wv.items()
                    if k.startswith("I") and "_" not in k and not v}
                   | ({"I5"} if not i5 else set()))
    out["failed"] = fails
    out["green"] = green
    return out


PLANT_TARGET = {"early": "I1", "wallclock": "I2", "couple": "I3", "norecord": "I4",
                "median": "I5", "nocap": "I6", "replay": "I6", "zerolag": "I7"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", default=None)
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(a, f"plant_{p}")), None)
    if plant:
        res = run([FIXED_SEEDS[0]], plant, worlds=1)
        fired = PLANT_TARGET[plant] in res["failed"]
        print(json.dumps({"plant": plant, "target": PLANT_TARGET[plant],
                          "failed": res["failed"], "fired": fired}))
        return 0 if fired else 1
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds)
    text = json.dumps(res, indent=1, default=str, sort_keys=True) + "\n"
    print(json.dumps({"green": res["green"], "failed": res["failed"], "I5": res["I5"]}))
    from adaptive_apex.governance.gate_report import write_record
    if a.out:
        write_record(text, a.out)
    else:
        tag = "_".join(str(s) for s in seeds)
        write_record(text, OUT / f"gate_seeds_{tag}_a5.json")
    return 0 if res["green"] else 1


if __name__ == "__main__":
    sys.exit(main())
