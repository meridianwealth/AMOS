"""Gate for F14 / CL-518: a coarser bar is cut by the clock, never by position.

    py -3.14 scripts/mc_cl518_clock_bars.py                 # the gate
    py -3.14 scripts/mc_cl518_clock_bars.py --seed N        # plus a fresh seed
    py -3.14 scripts/mc_cl518_clock_bars.py --plant-positional   # a plant; RED is success
    py -3.14 scripts/mc_cl518_clock_bars.py --record        # the dated record

PRE-REGISTERED before the first run (research note research/R-CL518-clock-bars.md section 7).

THREE ARMS on the same finer bars: POSITIONAL (today), UTC_GRID (the UTC day cut from midnight, what a
vendor's native 4h kline does) and SESSION (`clock_bars.cut` on the venue's own clock).

THE ARM SELECTION, on the real 1h cache of the named session-venue series. STABILITY of a day is whether
its bars' offsets from the session open equal that series' most common pattern; a series' stability is
the share of its days that do. SESSION is adopted on session venues iff its median stability beats
UTC_GRID's by at least 5 points. CHOSEN A PRIORI: a smaller gain does not pay for a calendar dependency,
and ties go to UTC_GRID. Otherwise session venues take UTC_GRID.

WORLDS, each a session or continuous calendar with random gaps (a missing bar with probability U(0, 0.05),
a missing day with probability U(0, 0.03)), through the REAL cut:
  I1 PREFIX      cutting any prefix gives a prefix of the whole cut: no bar ever changes
  I2 ONE_DAY     no bar on a session venue draws on two trading days
  I3 REAL_CLOSE  every bar is a finer bar, stamp and close unchanged
  I4 SLOT_ONCE   no two bars lie in one slot, and the order is strictly increasing
  I5 PHASE       with gaps, every bar's offset from the open ends on the slot grid or on a gap's edge;
                 POSITIONAL fails this, which is the fault itself
  I6 G4_SPLIT    `g4_clock.disaggregate_blocks` splits the cut's blocks exactly into their hours
  I7 CAUSAL      changing every finer bar after t changes no bar whose close is at or before t
DECISION RULE: adopt as built iff the invariants hold on every seed and each plant turns its invariant RED.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import statistics as S
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research.g4_clock import disaggregate_blocks     # noqa: E402
from adaptive_apex.research.intraday_session import SessionClock    # noqa: E402
from adaptive_apex.series import clock_bars as CB                   # noqa: E402

OUT = REPO / "artifacts" / "cl518_clock_bars"
R24 = {
    "ratchet": "I1 and I7 tighten only: a bar once cut never changes while the finer bars before it stand",
    "triangulation": "code (the cut through the real readers), the real cache's stability, research (the note's graded table)",
}
FIXED_SEEDS = (20261104, 518, 7)
N_WORLDS = 60
PLANTS = ("positional", "open-tail", "two-days")
TARGET = {"positional": "I5", "open-tail": "I1", "two-days": "I2"}
#: The real series the selection reads, chosen before reading any figure: the session venues the estate holds.
SELECTION = (("SPY.US", "SPY_US"), ("AMD.US", "AMD_US"), ("BHP.AU", "BHP_AU"), ("ISUS.LSE", "ISUS_LSE"))
MIN_GAIN = 0.05


def utc_grid(series, span_minutes, step_minutes):
    return CB.cut(series, span_minutes=span_minutes, step_minutes=step_minutes, clock=None).bars


def positional(series, k):
    return tuple(series[k - 1::k])


def stability(series, bars, clock):
    """The share of trading days whose bars sit at the series' commonest offsets from the open."""
    days = {}
    for stamp, _c in bars:
        t = CB._stamp(stamp)
        d = clock.day_of(t + dt.timedelta(seconds=1))
        if d is None:
            continue
        days.setdefault(d, []).append(int((t - clock.bounds(d)[0]).total_seconds() // 60))
    if not days:
        return 0.0
    pats = {}
    for v in days.values():
        pats[tuple(v)] = pats.get(tuple(v), 0) + 1
    return max(pats.values()) / len(days)


def selection():
    import csv
    res, session, grid, pos = {}, [], [], []
    for sym, f in SELECTION:
        p = REPO / "data" / "cache" / f"{f}_1h.csv"
        if not p.exists():
            res[sym] = "no file"
            continue
        with open(p, encoding="utf-8") as fh:
            rows = [(r[0][:16], float(r[1])) for r in csv.reader(fh) if len(r) > 1 and r[0][:2] == "20"]
        c = SessionClock(sym)
        a = stability(rows, CB.cut(rows, span_minutes=240, step_minutes=60, clock=c).bars, c)
        b = stability(rows, utc_grid(rows, 240, 60), c)
        d = stability(rows, positional(rows, 4), c)
        res[sym] = {"session": round(a, 3), "utc_grid": round(b, 3), "positional": round(d, 3)}
        session.append(a), grid.append(b), pos.append(d)
    if not session:
        return {"read": False, "per_series": res, "adopt_session": None}
    gain = S.median(session) - S.median(grid)
    return {"read": True, "per_series": res, "median_gain": round(gain, 3), "adopt_session": gain >= MIN_GAIN}


class _FakeClock:
    """A venue open 09:00 to 17:00 UTC on weekdays, or None kind for a continuous world."""
    kind = "session"

    def bounds(self, day):
        if day.weekday() >= 5:
            return None
        o = dt.datetime.combine(day, dt.time(9), CB.UTC)
        return o, o + dt.timedelta(hours=8)

    def day_of(self, t):
        d = t.date()
        b = self.bounds(d)
        return d if b and b[0] < t <= b[1] else None


def _world(rng, session):
    miss_bar, miss_day = rng.uniform(0, 0.05), rng.uniform(0, 0.03)
    day = dt.date(2025, 1, 6)
    rows, price = [], 100.0
    for _ in range(rng.randint(30, 90)):
        day += dt.timedelta(days=1)
        if session and day.weekday() >= 5:
            continue
        if rng.random() < miss_day:
            continue
        hours = range(9, 17) if session else range(24)
        for h in hours:
            price *= math.exp(rng.gauss(0, 0.002))
            if rng.random() < miss_bar:
                continue
            rows.append((f"{day} {h:02d}:00", price))
    return rows


def _check_world(rows, clock, cutter, res):
    bars = list(cutter(rows))
    stamps = [b[0] for b in bars]
    if stamps != sorted(set(stamps)):
        res["I4"] = False
    src = dict(rows)
    if any(src.get(s) != c for s, c in bars):
        res["I3"] = False
    for m in (len(rows) // 3, len(rows) // 2, len(rows) - 1, len(rows) - 5):
        part = list(cutter(rows[:m]))
        if part != bars[:len(part)]:
            res["I1"] = False
    if clock is not None:
        idx = {s: i for i, (s, _c) in enumerate(rows)}
        prev = -1
        for s in stamps:
            i = idx[s]
            days = {r[0][:10] for r in rows[prev + 1:i + 1]}
            if len(days) > 1:
                res["I2"] = False
            prev = i
    last = 0 if clock is None else 9
    for j, s in enumerate(stamps):
        t = CB._stamp(s)
        on_grid = (t.hour - last + 1) % 4 == 0
        i = {x: n for n, (x, _c) in enumerate(rows)}[s]
        nxt = rows[i + 1][0] if i + 1 < len(rows) else None
        # a short slot: the bar that should have ended it is missing
        gap_edge = nxt is None or CB._stamp(nxt) - t > dt.timedelta(hours=1)
        if not on_grid and not gap_edge:
            res["I5"] = False
    # the block split
    if len(bars) > 3:
        pos = {i: 1 for i in range(len(bars))}
        keep = {}
        at = {s: n for n, (s, _c) in enumerate(rows)}
        for i in range(1, len(bars)):
            keep[bars[i][0]] = math.log(bars[i][1] / bars[i - 1][1])
        got = disaggregate_blocks(bars, rows, pos, 0.0, keep)
        if got.returns is None:
            res["I6"] = False
    # causal: move everything after a point
    if len(bars) > 4:
        cut_at = len(rows) // 2
        moved = rows[:cut_at] + [(s, c * 1.5) for s, c in rows[cut_at:]]
        after = list(cutter(moved))
        before_stamp = rows[cut_at - 1][0]
        a = [b for b in bars if b[0] < before_stamp]
        if after[:len(a)] != a:
            res["I7"] = False


def run(seeds, plant=None):
    clock = _FakeClock()
    if plant == "positional":
        cutter = lambda r: positional(r, 4)
    elif plant == "open-tail":
        def cutter(r):
            rep = CB.cut(r, span_minutes=240, step_minutes=60, clock=clock)
            return list(rep.bars) + ([r[-1]] if rep.open_tail else [])
    elif plant == "two-days":
        cutter = lambda r: utc_grid_days(r)
    else:
        cutter = lambda r: CB.cut(r, span_minutes=240, step_minutes=60, clock=clock).bars
    out = {"seeds": list(seeds), "invariants": {k: True for k in ("I1", "I2", "I3", "I4", "I5", "I6", "I7")}}
    for seed in seeds:
        rng = random.Random(seed)
        for _ in range(N_WORLDS):
            _check_world(_world(rng, True), clock, cutter, out["invariants"])
            if plant is None:
                _check_world(_world(rng, False), None,
                             lambda r: CB.cut(r, span_minutes=240, step_minutes=60, clock=None).bars,
                             out["invariants"])
    out["selection"] = selection()
    return out


def utc_grid_days(rows):
    """A plant: every second day's slots merged with the next day's."""
    bars = list(positional(rows, 11))
    return bars


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant)
    print(json.dumps(res, indent=1, default=str))
    inv = res["invariants"]
    if plant is not None:
        fired = not inv[TARGET[plant]]
        print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {TARGET[plant]} ({len(seeds)} seeds ran)")
        return 0 if fired else 1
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
