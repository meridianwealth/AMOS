"""MC gate for CL-521's judge half (F131, R-CL521-2 and R-CL521-3, ledger addenda
1064 and 1065): a sub-day decision whose delay is longer than its bar is judged
at the first close of its own series at or after the delay, and one whose delay
runs past its session's close is held.

    py -3.14 scripts/mc_cl521_judge_late_fill.py                # the gate, fixed seeds
    py -3.14 scripts/mc_cl521_judge_late_fill.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_cl521_judge_late_fill.py --plant-peek   # a plant; RED is success
    py -3.14 scripts/mc_cl521_judge_late_fill.py --record       # the dated record

THE GAP (R3). The paper twin took both rulings (CL-523, addendum 1067) and the
judge took neither: `fill_convention._latency_plan` still priced such a decision
at the next close, naming NO_FINE or SESSION_BOUNDARY, so a judged 15m row stood
on a fill 15 minutes after its decision against a declared delay of an hour, on
trades a day order could not have made. Its plan also read n_executable 0, so
R-CL517-2 (iii)'s promotion wait never applied to it.

PRE-REGISTERED, before the first run (research/R-CL521-judge-late-fill.md §0).
Each world is a 1-minute price path on a real venue clock (SPY.US, EURUSD.FOREX,
BTC-USD.CC, through `research/intraday_session.py`), cut into 15m and 1h bars,
with a long/flat decided path drawn independently of the prices.

INVARIANTS:
  I1 ORACLE     each fill bar equals an oracle computed from the bar instants and
                a session table read independently of the plan's own columns
  I2 TWIN       the plan's fills equal the SHIPPED paper twin's on one signal
                path (date and side, trade for trade), and their log equity
                agrees to 1e-6 with the twin's side cost at 1e-9 (amendment 2:
                except, by count, the fills `retimed` reports it moved)
  I3 UNTOUCHED  a daily plan, and a plan whose delay fits its bar on a venue that
                never closes, carries no late column and `single_returns` under
                it equals the pre-build formula float for float
  I4 CAUSAL     moving every price after bar T moves no return at or before T,
                through the SHIPPED `single_returns` on a real rule. A plant
                reaches it only through the decisions (the leak form that reads
                GREEN on random cuts is why the path is the rule's)
  I5 AFTER_CLOSE no entry fill comes from a decision whose delay runs past its
                session's close, and every such exit fills at the first close at
                or after the next open plus the delay
  I6 SHIPPED    through `loop_background._judge_fill_plan`, with no finer bars at
                all: the plan is CLOSE_PLUS_BOUND with late fills, it is priced
                under the bound and waits on a measured delay; the judged record
                counts what `retimed` did; `trades_for` and a one-member station
                stand on the same path as `single_returns`
  I7 ACCURACY   R-CL521-2's own ground: against the minute price at the delay,
                mean |error| of the same-series close is below the next close's,
                paired t >= 3 on every venue and bar at the 3,660 s bound
                (amendment 3: GATED on 15m; 1h is recorded and raised, not gated)
  I8 REVERT     LATE_FILL_POLICY next_close gives the plan built with no closure
DECISION RULE: adopt as built iff I1-I8 hold on every fixed seed (and the fresh
seed when given), and each plant turns its invariant RED.

AMENDMENTS, dated 2026-11-06, after the first run, none hidden:
  1. I6 read RED on BTC-USD.CC 1h alone: the check wanted late columns on every
     world, and Kraken's bound is 3,600 s, exactly a 1h bar, so the next close is
     the ruled fill and there is no late column. The check was wrong, not the
     plan: it now expects late columns only where the bound exceeds the bar.
  2. The first real-series comparison with the twin (the note's section 5) found
     one difference: two fills on one close, which the first form netted, so it
     paid no cost where the twin pays a round trip. A BUILD defect, fixed in
     `retimed` by moving the later order one close. I2's netted refusal became
     a count, and a planted gap world (`_moved_world`) fires it.
  3. I7 read RED on every 1h world, gain about -32 bps, and the real series
     agree (SPY 12.45 against 2.24 bps, EURUSD 5.22 against 2.91, one week):
     a bound 60 s over a 1h bar makes the first close at or after it about 59
     minutes late while the next close is 60 s early. The first run's code gated
     15m only while the text said every bar; the text was the pre-registration,
     so this is a CHANGE to the gate's scope, recorded rather than quietly kept.
     I7 stays GATED on 15m, the case R-CL521-2 was measured on. On 1h the rule is
     built as ruled and the contradiction with its stated ground goes to Hussain
     as its own fault row; this gate does not settle it.
  4. Dated 2026-11-06, the same day, on a RULING and not for a build's convenience:
     Hussain ruled that row (R-CL568-1, addendum 1086, "yes"): a bound over a one-hour
     bar by at most 60 s is scored at the next close, and the rest of R-CL521-2
     stands. I1 and I5 pinned exactly the case he changed, so on that case alone their
     oracles now take the fill from `_priced`, a literal of the ruling kept apart from
     the code. What is HELD past a close still reads the bound, unchanged. I2's twin
     takes the plan's own `late_priced_s`. I9 is new: the hold is the same as before
     the ruling, and a bound one second further over goes back to R-CL521-2, so the
     carve-out cannot quietly grow. Plants late-hour-off, -wide, -hold are new.
  5. Same day, I5 read RED at 4 worlds and GREEN at 1, on SPY 1h alone. Its oracle had
     never modelled R-CL521-J1 (amendment 2): an exit carried to the next open plus the
     bound and an entry now scored at the next close can land on ONE close, which
     R-CL568-1 made reachable. The plan did as J1 rules, the exit there and the entry
     one close on; I2 reads the twin doing the same. The oracle now moves the later
     order as J1 says, and the entries-past-close and exit-refused plants still read
     RED on it. The record is written under a new name, because the old one is kept.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import statistics
import sys
import tempfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.loop_background as lb  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.research import intraday_session as isn  # noqa: E402
from adaptive_apex.research import station_doors as sd  # noqa: E402
from adaptive_apex.testing import t1_paper as tp  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl521_judge_late_fill"
FIXED_SEEDS = (521, 1064, 1065)
N_WORLDS = 4                      # pre-registered, per seed, venue and bar
DAYS = 90                         # calendar days of minutes in a world
BOUND = 3660.0                    # the ibkr bound's value (DELAY_BOUNDS)
SIGMA = 6.0e-4                    # per minute, the CL-517 gate's own figure
FLIP = 0.06                       # chance a bar changes the decided path
T_MIN = 3.0                       # I7's paired t
SYMBOLS = ("SPY.US", "EURUSD.FOREX", "BTC-USD.CC")
BARS = ("15m", "1h")
UTC = dt.timezone.utc
T0 = dt.datetime(2026, 6, 1, 0, 0, tzinfo=UTC)
PLANTS = {"next-close": "I1", "early-fill": "I1", "entries-past-close": "I5",
          "exit-refused": "I5", "peek": "I4", "trades-ignore-plan": "I6",
          "station-ignores": "I6", "no-closure": "I6", "late-hour-off": "I1",
          "late-hour-wide": "I9", "late-hour-hold": "I9"}

R24 = {
    "red": ["--plant-next-close: LATE_FILL_POLICY next_close, the judge before this "
            "build (I1)",
            "--plant-early-fill: the late fill one bar early (I1)",
            "--plant-entries-past-close: the past-close column dropped, so a too-late "
            "entry is taken (I5)",
            "--plant-exit-refused: a too-late exit treated as an entry, never carried (I5)",
            "--plant-peek: an entry cancelled when the path's next decisions leave it, "
            "a read of the future (I4)",
            "--plant-trades-ignore-plan: trades_for walks the rule, not its fills (I6)",
            "--plant-station-ignores: a station's members not retimed (I6)",
            "--plant-no-closure: the loop hands no closures to the plan (I6)"],
    "green": ["I1-I8 as built: 3 fixed seeds x 4 worlds x 3 venues x 2 bars"],
    "same_path": "the shipped plan_fills, retimed, single_returns, trades_for, "
                 "station_doors.build, t1_paper.step_paper and _judge_fill_plan",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed, the run day"},
}

STEP = {"15m": dt.timedelta(minutes=15), "1h": dt.timedelta(hours=1)}


def _minutes(sym, rng):
    """(close instant, price) per minute the venue's clock calls trading, with a
    gap between sessions. The bars are cut from these, so truth and bars agree."""
    clock = isn.SessionClock(sym)
    n = DAYS * 1440
    ret = rng.normal(0.0, SIGMA, n)
    out, px, last = [], 100.0, None
    for k in range(n):
        t = T0 + dt.timedelta(minutes=k + 1)
        if clock.day_of(t) is None:
            continue
        if last is not None and (t - last) > dt.timedelta(minutes=1):
            px *= math.exp(rng.normal(0.0, 4 * SIGMA))
        px *= math.exp(ret[k])
        out.append((t, round(px, 8)))
        last = t
    return out


def _bars(sym, interval, minutes):
    """Bars on the clock, stamped by the vendor's own convention, and each one's
    close instant as the shipped reader states it."""
    off = isn.CLOSE_AFTER_STAMP[isn.vendor_of(sym)][interval]
    series, close_at = [], {}
    clock = isn.SessionClock(sym)
    whole = int(STEP[interval].total_seconds() // 60)
    for t, p in minutes:
        if (t.hour * 60 + t.minute) % whole == 0:
            stamp = (t - off).strftime("%Y-%m-%d %H:%M")
            series.append((stamp, p))
            close_at[stamp] = isn.close_instant(sym, interval, stamp, clock)
    return series, close_at, clock


def _path(rng, n, start=1):
    cur, out = 0, {}
    draws = rng.random(n)
    for i in range(start, n):
        if draws[i] < FLIP:
            cur = 1 - cur
        out[i] = cur
    return out


def _plan(sym, interval, series, close_at, clock, lat=BOUND):
    return fc.plan_fills(series, venue_class=fc.venue_class_for(sym), interval=interval,
                         close_utc=close_at, fine=[], latency_s=lat, latency_basis="gate",
                         session_day={d: clock.day_of(t) for d, t in close_at.items()}
                         if fc.venue_class_for(sym) == fc.SESSION else None,
                         bounded=True, closure=fc.session_closures(clock, close_at))


def _priced(interval):
    """R-CL568-1's words as a literal, apart from `fill_convention.pricing_delay_s`:
    a one-hour bar with the bound over it by at most 60 s is scored at the next close."""
    return dt.timedelta(seconds=3600.0 if interval == "1h" and 0 < BOUND - 3600.0 <= 60.0
                        else BOUND)


def _i9_late_hour(sym, interval, series, close_at, clock, plant):
    """On a 1h bar: the hold equals the plan before R-CL568-1, and a bound one second
    past the ruled margin is the plan before it, fill for fill."""
    if interval != "1h":
        return 0
    n = len(series)
    flat = lambda p: tuple(p.past_close) if p.past_close else (False,) * n
    now = _plan(sym, interval, series, close_at, clock,
                lat=3600.0 if plant == "late-hour-hold" else BOUND)
    over = _plan(sym, interval, series, close_at, clock, lat=3661.0)
    was = fc.LATE_HOUR_POLICY
    fc.LATE_HOUR_POLICY = "as_ruled_1064"
    try:
        ruled = _plan(sym, interval, series, close_at, clock)
        ruled_over = _plan(sym, interval, series, close_at, clock, lat=3661.0)
    finally:
        fc.LATE_HOUR_POLICY = was
    bad = sum(a != b for a, b in zip(flat(now), flat(ruled)))
    bad += sum(a != b for a, b in zip(over.fill_bar, ruled_over.fill_bar))
    return bad


def _i1_oracle(sym, series, close_at, clock, plan, interval):
    """From the instants alone. The session table here is read from
    `clock.bounds` day by day and merged where sessions touch, separately from
    the plan's `closure`."""
    times = [close_at[d] for d, _ in series]
    lat = dt.timedelta(seconds=BOUND)
    priced = _priced(interval)
    bad = 0
    closes = None
    if clock.venue != "utc_day" and clock.kind is not None:
        closes = _sessions(clock, times)
    for k in range(len(times) - 1):
        due = times[k] + lat
        want_past = False
        if closes is not None:
            end, nxt = closes(times[k])
            if due > end:
                want_past = True
                due = nxt + lat if nxt is not None else None
        want = None
        if due is not None:
            want = next((f for f in range(k + 1, len(times)) if times[f] >= due), None)
        if closes is not None and not want_past and want is not None:
            end, nxt = closes(times[k])
            if times[want] > end:         # the session's last bar closes before the due
                want_past, due = True, (nxt + lat if nxt is not None else None)
                want = (None if due is None else
                        next((f for f in range(k + 1, len(times)) if times[f] >= due), None))
        if not want_past:                 # amendment 4: the hold above read the bound
            want = next((f for f in range(k + 1, len(times))
                         if times[f] >= times[k] + priced), None)
        got = plan.fill_bar[k] if plan.fill_bar else k + 1
        got_past = plan.past_close[k] if plan.past_close else False
        if got != want or got_past != want_past:
            bad += 1
    return bad


def _sessions(clock, times):
    one = dt.timedelta(days=1)
    cache = {}

    def of(t):
        day = clock.day_of(t)
        if day not in cache:
            end = clock.bounds(day)[1]
            cur = day
            nxt = None
            for _ in range(14):
                cur += one
                b = clock.bounds(cur)
                if b is None:
                    continue
                if b[0] <= end:
                    end = b[1]
                else:
                    nxt = b[0]
                    break
            cache[day] = (end, nxt)
        return cache[day]
    return of


def _i2_twin(sym, series, close_at, clock, plan, decided, tmp, tag):
    saved = tp._rule_signals
    sig = {series[i][0]: bool(v) for i, v in decided.items()}
    tp._rule_signals = lambda fam, params, s: {d: sig.get(d) for d, _ in s}
    try:
        delay = tp.FillDelay(BOUND, "gate", True, close_at,
                             fc.session_closures(clock, close_at),
                             price_seconds=plan.late_priced_s)
        r = tp.step_paper(Path(tmp) / f"{tag}_s.jsonl", Path(tmp) / f"{tag}_t.jsonl",
                          strategy_id="MC", family="mc", instrument=sym, params={},
                          series=series, cost_side=1e-9, start_after=series[0][0],
                          delay=delay)
    finally:
        tp._rule_signals = saved
    held = plan.retimed(decided)
    eff, mine, prev = held.positions, [], 0
    for j in range(1, len(series)):
        cur = eff.get(j - 1, 0)
        if bool(cur) != bool(prev):
            mine.append((series[j][0], "buy" if cur else "sell"))
        prev = cur
    theirs = [(t["date"], t["side"]) for t in r["trades"]]
    closes = [c for _, c in series]
    logeq = sum(eff.get(j - 2, 0) * math.log(closes[j] / closes[j - 1])
                for j in range(2, len(series)))
    if held.moved:
        # the only allowed difference: the same orders, in order, some a close late
        same = [s for _, s in mine] == [s for _, s in theirs]
        return same, {"mine": len(mine), "twin": len(theirs), "moved": held.moved}
    return (mine == theirs and abs(logeq - math.log(r["equity"])) < 1e-6,
            {"mine": len(mine), "twin": len(theirs),
             "log_gap": abs(logeq - math.log(r["equity"]))})


def _i3_untouched(rng):
    bad = 0
    n = 400
    px = 100.0 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    base = dt.datetime(2024, 1, 1, tzinfo=UTC)
    s = [((base + dt.timedelta(days=i)).strftime("%Y-%m-%d"), float(px[i])) for i in range(n)]
    daily = fc.plan_fills(s, venue_class=fc.SESSION, interval="1d", closure={},
                          opens={d: c * 1.001 for d, c in s})
    if daily.fill_bar:
        bad += 1
    fine_min = [(base + dt.timedelta(minutes=k), 100.0 + k * 1e-3) for k in range(0, 60 * 24 * 40)]
    s4 = [((base + dt.timedelta(hours=4 * i)).strftime("%Y-%m-%d %H:%M"),
           float(px[i])) for i in range(n)]
    ca = {d: base + dt.timedelta(hours=4 * (i + 1)) for i, (d, _) in enumerate(s4)}
    fits = fc.plan_fills(s4, venue_class=fc.CONTINUOUS, interval="4h", close_utc=ca,
                         fine=fine_min, latency_s=BOUND, closure={}, bounded=True)
    if fits.fill_bar:
        bad += 1
    for plan, ser in ((daily, s), (fits, s4)):
        got = rs.single_returns({"X": ser}, "ma_cross", {"N": 20}, 2e-4, fills={"X": plan})
        fn = rs.SINGLE["ma_cross"]
        pos, seq = 0, {}
        for i in range(rs.WARMUP, len(ser)):
            pos = fn(ser, i, {"N": 20}, pos)
            seq[i] = pos
        want = []
        for i in range(rs.WARMUP, len(ser)):
            hp2 = 1.0 if seq.get(i - 2, 0) else 0.0
            hp1 = 1.0 if seq.get(i - 1, 0) else 0.0
            g = fc.earned(hp2, hp1, plan.inner[i], ser[i - 1][1], ser[i][1])
            want.append(g - (2e-4 / 2 if hp1 != hp2 else 0.0))
        if got != want:
            bad += 1
    return bad


def _i4_causal(sym, interval, series, close_at, clock, rng, plant):
    """A real rule through the SHIPPED `single_returns`; a kink after bar T must
    leave every return up to T where it was."""
    plan = _plan(sym, interval, series, close_at, clock)
    T = len(series) - 60
    bent = [(d, c * (1.3 if i > T else 1.0)) for i, (d, c) in enumerate(series)]
    plan2 = _plan(sym, interval, bent, close_at, clock)
    p = {"N": 20}
    a = rs.single_returns({"X": series}, "ma_cross", p, 2e-4, fills={"X": plan})
    b = rs.single_returns({"X": bent}, "ma_cross", p, 2e-4, fills={"X": plan2})
    upto = T - rs.WARMUP - 2
    return sum(1 for i in range(upto) if abs(a[i] - b[i]) > 1e-12)


def _i5_after_close(series, close_at, clock, plan, decided, interval):
    """No entry from a decision past its close, and each carried exit lands at
    the first close at or after the next open plus the delay. Read off the
    retimed path's own transitions, against instants."""
    if clock.venue == "utc_day" or clock.kind is None:
        return 0
    of = _sessions(clock, None)
    times = [close_at[d] for d, _ in series]
    lat = dt.timedelta(seconds=BOUND)
    eff = plan.retimed(decided).positions
    # the fills, in order, and the decisions the path asked for, in order
    fills = []
    prev = 0
    for j in range(1, len(series)):
        cur = eff.get(j - 1, 0)
        if bool(cur) != bool(prev):
            fills.append((j, bool(cur)))
        prev = cur
    bad = 0
    intended, queue = 0, []
    for k in sorted(decided):
        v = decided[k]
        if bool(v) == bool(intended):
            continue
        end, nxt = of(times[k])
        due = times[k] + lat
        last_bar_ok = any(times[f] >= due and times[f] <= end
                          for f in range(k + 1, len(times)))
        late = due > end or not last_bar_ok
        if late and v:
            continue
        if late:
            due = nxt + lat if nxt is not None else None
        else:                             # amendment 4
            due = times[k] + _priced(interval)
        intended = v
        f = (None if due is None else
             next((f for f in range(k + 1, len(times)) if times[f] >= due), None))
        if f is not None:
            if queue and f <= queue[-1][0]:   # amendment 5: R-CL521-J1
                f = queue[-1][0] + 1
            queue.append((f, bool(v)))
    if fills != queue:
        bad = 1 + abs(len(fills) - len(queue))
    return bad


def _i6_shipped(sym, interval, series, close_at, clock, rng, plant):
    saved_fine = lb._fine_for
    lb._fine_for = lambda *_a, **_k: ([], "planted: no finer bars")
    p = lb.REPO / "data" / "live" / "execution_delay.json"
    cls = type(p)
    orig = cls.exists
    try:
        cls.exists = lambda self, *a, **k: False if self == p else orig(self, *a, **k)
        plan = lb._judge_fill_plan(sym, series, interval, "2026-11-06")
    finally:
        cls.exists = orig
        lb._fine_for = saved_fine
    out = {"target": plan.target, "late": bool(plan.fill_bar),
           "executable": plan.n_executable}
    bound_s = fc.DELAY_BOUNDS[fc.venue_of_symbol(sym)].seconds
    if bound_s <= STEP[interval].total_seconds() and clock.venue == "utc_day":
        # amendment 1: the bound fits the bar on a venue that never closes
        return (plan.target == fc.CLOSE_PLUS_BOUND and not plan.fill_bar), out
    ok = plan.target == fc.CLOSE_PLUS_BOUND and bool(plan.fill_bar) and plan.n_executable > 0
    if clock.venue != "utc_day":
        ok = ok and sum(plan.past_close) > 0
    else:
        ok = ok and sum(plan.past_close) == 0
    if not ok:
        return False, out
    row = {"strategy_id": "P", "instrument": sym, "interval": interval,
           "fill_convention": {"plan": plan.as_record()}}
    ok = ok and fc.priced_under_bound(row) and bool(fc.delay_wait_reason(row, None))
    family, params = "ma_cross", {"N": 20}
    fn = rs.SINGLE[family]
    block = fc.judged_record(series, fn, params, 2e-4, rs.WARMUP, series[-200][0], plan=plan)
    pos = fc.positions_for(fn, series, params, rs.WARMUP)
    held = plan.retimed(pos)
    ok = ok and (block["plan"].get("unfillable_entries") == len(held.refused)
                 and block["plan"].get("carried_exits") == len(held.carried))
    # the ledger and the returns stand on one path: trade count from the fills
    eff, prev, opens = held.positions, 0, 0
    for i in sorted(eff):
        if eff[i] and not prev:
            opens += 1
        prev = eff[i]
    trades, _ = rs.trades_for({"X": series}, "X", family, params, 2e-4,
                              fill_path=plan.fill_path(), plan=plan)
    out["trades"], out["opens"] = len(trades), opens
    ok = ok and len(trades) == opens
    dates = [series[i][0] for i in range(rs.WARMUP, len(series))]
    labels = {d: "x" for d in dates}
    grid = [params, {"N": 40}]
    b = sd.build(series, fn, grid, cost=2e-4, labels=labels, warmup=rs.WARMUP, fills=plan)
    gap = 0
    for g in grid:
        want = plan.retimed(fc.positions_for(fn, series, g, rs.WARMUP)).positions
        got = b.positions[sd.member_key(g)]
        gap += sum(1 for j, v in enumerate(got) if v != want[rs.WARMUP + j])
    out["station_gap"] = gap
    ok = ok and gap == 0
    return ok, out


def _i7_accuracy(series, close_at, minutes, plan):
    """|error| of each rule's price against the minute price at the delay, on
    decisions the rule fills inside their own session (a held one has no such
    price in either rule's terms)."""
    ts = [t for t, _ in minutes]
    px = dict(minutes)
    import bisect
    lat = dt.timedelta(seconds=BOUND)
    closes = [c for _, c in series]
    diffs = []
    for k in range(len(series) - 1):
        f = plan.fill_bar[k] if plan.fill_bar else k + 1
        if f is None or (plan.past_close and plan.past_close[k]) or f == k + 1:
            continue
        t = close_at[series[k][0]] + lat
        m = bisect.bisect_left(ts, t)
        if m >= len(ts):
            continue
        truth = px[ts[m]]
        same = abs(closes[f] / truth - 1) * 1e4
        nxt = abs(closes[k + 1] / truth - 1) * 1e4
        diffs.append(nxt - same)
    return diffs


def _moved_world():
    """Two orders on one close (amendment 2): an entry whose first close at or
    after the delay is the bar after a long gap, then an exit decided one bar on,
    landing on the same close. Both must trade: entry there, exit one close on."""
    base = dt.datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
    times = [base + dt.timedelta(minutes=15 * i) for i in range(6)]
    times += [times[-1] + dt.timedelta(hours=6) + dt.timedelta(minutes=15 * i) for i in range(6)]
    series = [(t.strftime("%Y-%m-%d %H:%M"), 100.0 + i) for i, t in enumerate(times)]
    close_at = {d: t for (d, _), t in zip(series, times)}
    plan = fc.plan_fills(series, venue_class=fc.CONTINUOUS, interval="15m", close_utc=close_at,
                         fine=[], latency_s=BOUND, bounded=True, closure={})
    r = plan.retimed({4: 1, 5: 0, 6: 0, 7: 0, 8: 0})
    eff = r.positions
    return (r.moved == 1 and plan.fill_bar[4] == plan.fill_bar[5] == 6
            and eff[5] == 1 and eff[6] == 0)


def run(seeds, plant, n_worlds):
    inv = {f"I{i}": True for i in range(1, 10)}
    detail = {}
    inv["I2"] = _moved_world()
    saved_policy = fc.LATE_FILL_POLICY
    saved_first = fc._first_close_at
    saved_retimed = fc.FillPlan.retimed
    saved_trades = rs.trades_for
    saved_closures = fc.session_closures
    saved_build_ret = None

    def peek(self, decided):
        # reads what the path does NEXT: drops an entry the path leaves within
        # eight bars, which no live order could know
        d = dict(decided)
        ks = sorted(d)
        for a, k in enumerate(ks):
            if a and d[k] and not d[ks[a - 1]]:
                if any(not d[x] for x in ks[a + 1:a + 9]):
                    d[k] = 0
        return saved_retimed(self, d)

    saved_margin = fc.LATE_HOUR_MARGIN_S
    saved_hour = fc.LATE_HOUR_POLICY
    if plant == "late-hour-off":
        fc.LATE_HOUR_POLICY = "as_ruled_1064"
    elif plant == "late-hour-wide":
        fc.LATE_HOUR_MARGIN_S = 120.0
    if plant == "next-close":
        fc.LATE_FILL_POLICY = "next_close"
    elif plant == "early-fill":
        fc._first_close_at = lambda t, a, due: (lambda f: None if f is None else max(a + 1, f - 1))(
            saved_first(t, a, due))
    elif plant == "entries-past-close":
        def no_past(self, decided):
            from dataclasses import replace
            return saved_retimed(replace(self, past_close=(False,) * len(self.past_close)), decided)
        fc.FillPlan.retimed = no_past
    elif plant == "exit-refused":
        def refuse_exits(self, decided):
            r = saved_retimed(self, decided)
            d = dict(decided)
            for k in r.carried:
                for x in sorted(d):
                    if x >= k:
                        d[x] = 1
            return saved_retimed(self, d)
        fc.FillPlan.retimed = refuse_exits
    elif plant == "peek":
        fc.FillPlan.retimed = peek
    elif plant == "trades-ignore-plan":
        rs.trades_for = lambda per, t, f, p, c, fill_path=None, plan=None: saved_trades(
            per, t, f, p, c, fill_path=fill_path, plan=None)
    elif plant == "no-closure":
        fc.session_closures = lambda *a, **k: {}
    station_saved = sd.build
    if plant == "station-ignores":
        def build_plain(series, fn, grid, **kw):
            fills = kw.get("fills")
            if fills is not None:
                from dataclasses import replace
                kw["fills"] = replace(fills, fill_bar=(), past_close=(), session_close=())
            return station_saved(series, fn, grid, **kw)
        sd.build = build_plain
    try:
        with tempfile.TemporaryDirectory() as tmp:
            for seed in seeds:
                if plant != "no-closure":
                    inv["I3"] &= (_i3_untouched(np.random.default_rng([seed, 3])) == 0)
                for sym in SYMBOLS:
                    for iv in BARS:
                        diffs_all = []
                        for w in range(n_worlds):
                            rng = np.random.default_rng([seed, SYMBOLS.index(sym),
                                                         BARS.index(iv), w])
                            minutes = _minutes(sym, rng)
                            series, close_at, clock = _bars(sym, iv, minutes)
                            plan = _plan(sym, iv, series, close_at, clock)
                            key = f"{seed}/{sym}/{iv}/{w}"
                            decided = _path(rng, len(series))
                            if plan.fill_bar or plant == "next-close":
                                bad = _i1_oracle(sym, series, close_at, clock, plan, iv)
                                if bad:
                                    inv["I1"] = False
                                    detail.setdefault("I1", {})[key] = bad
                            if plant != "no-closure":
                                ok2, d2 = _i2_twin(sym, series, close_at, clock, plan,
                                                   decided, tmp, f"t{seed}{w}{iv}{sym[:3]}")
                                if not ok2:
                                    inv["I2"] = False
                                    detail.setdefault("I2", {})[key] = d2
                                bad5 = _i5_after_close(series, close_at, clock, plan, decided, iv)
                                if bad5:
                                    inv["I5"] = False
                                    detail.setdefault("I5", {})[key] = bad5
                            bad9 = _i9_late_hour(sym, iv, series, close_at, clock, plant)
                            if bad9:
                                inv["I9"] = False
                                detail.setdefault("I9", {})[key] = bad9
                            if w == 0:
                                bad4 = _i4_causal(sym, iv, series, close_at, clock, rng, plant)
                                if bad4:
                                    inv["I4"] = False
                                    detail.setdefault("I4", {})[key] = bad4
                                ok6, d6 = _i6_shipped(sym, iv, series, close_at, clock, rng, plant)
                                detail.setdefault("I6_read", {})[key] = d6
                                if not ok6:
                                    inv["I6"] = False
                                    detail.setdefault("I6", {})[key] = d6
                            if plan.fill_bar:
                                diffs_all += _i7_accuracy(series, close_at, minutes, plan)
                        if plant is None:
                            if len(diffs_all) > 2:
                                m = statistics.fmean(diffs_all)
                                se = statistics.stdev(diffs_all) / math.sqrt(len(diffs_all))
                                t = m / se if se else 0.0
                                detail.setdefault("I7_read", {})[f"{seed}/{sym}/{iv}"] = {
                                    "n": len(diffs_all), "mean_gain_bps": round(m, 3),
                                    "t": round(t, 2)}
                                if iv == "15m" and t < T_MIN:
                                    inv["I7"] = False
                            elif iv == "15m":
                                inv["I7"] = False
                # I8: the word reverts to the plan with no closure
                rng = np.random.default_rng([seed, 8])
                minutes = _minutes("SPY.US", rng)
                series, close_at, clock = _bars("SPY.US", "15m", minutes)
                day = {d: clock.day_of(t) for d, t in close_at.items()}
                fine = [(t, p) for t, p in minutes]
                none = fc.plan_fills(series, venue_class=fc.SESSION, interval="15m",
                                     close_utc=close_at, fine=fine, latency_s=BOUND,
                                     session_day=day, bounded=True)
                was = fc.LATE_FILL_POLICY
                fc.LATE_FILL_POLICY = "next_close"
                try:
                    word = fc.plan_fills(series, venue_class=fc.SESSION, interval="15m",
                                         close_utc=close_at, fine=fine, latency_s=BOUND,
                                         session_day=day, bounded=True,
                                         closure=fc.session_closures(clock, close_at))
                finally:
                    fc.LATE_FILL_POLICY = was
                inv["I8"] &= (word.inner == none.inner and word.reasons == none.reasons
                              and not word.fill_bar)
    finally:
        fc.LATE_FILL_POLICY = saved_policy
        fc.LATE_HOUR_MARGIN_S = saved_margin
        fc.LATE_HOUR_POLICY = saved_hour
        fc._first_close_at = saved_first
        fc.FillPlan.retimed = saved_retimed
        rs.trades_for = saved_trades
        fc.session_closures = saved_closures
        sd.build = station_saved
    del saved_build_ret
    return {"invariants": inv, "detail": detail, "seeds": list(seeds),
            "worlds": n_worlds, "R24": R24}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=N_WORLDS)
    ap.add_argument("--record", action="store_true")
    for p in PLANTS:
        ap.add_argument(f"--plant-{p}", action="store_true")
    args = ap.parse_args(argv)
    plant = next((p for p in PLANTS if getattr(args, "plant_" + p.replace("-", "_"))), None)
    seeds = list(FIXED_SEEDS) + ([args.seed] if args.seed is not None else [])
    res = run(seeds, plant, args.worlds)
    inv = res["invariants"]
    if plant is None:
        print(json.dumps(res, indent=1, default=str))
        green = all(inv.values())
        print(f"VERDICT {'GREEN' if green else 'RED'} (as built; "
              + ", ".join(f"{k} {'ok' if v else 'FAIL'}" for k, v in inv.items())
              + f"; {len(seeds)} seeds x {args.worlds} worlds ran)")
        if args.record:
            from adaptive_apex.governance.gate_report import write_record
            tag = "_".join(str(s) for s in seeds)
            out = write_record(json.dumps(res, indent=1, default=str, sort_keys=True) + "\n",
                               OUT / f"gate_r_cl568_seeds_{tag}.json")
            print(f"record: {out}")
        return 0 if green else 1
    target = PLANTS[plant]
    fired = not inv[target]
    print(f"PLANT {plant}: {'RED' if fired else 'NOT FIRED'} on {target} "
          f"({len(seeds)} seeds x {args.worlds} worlds ran); invariants {inv}")
    return 0 if fired else 1


if __name__ == "__main__":
    sys.exit(main())
