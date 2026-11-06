"""Gate for F04 / CL-570, CL-571: a rule's read of a finished bar's open, high and low.

    py -3.14 scripts/mc_cl570_range_input.py                # the gate: healthy green, every plant RED
    py -3.14 scripts/mc_cl570_range_input.py --seed N       # plus a fresh seed
    py -3.14 scripts/mc_cl570_range_input.py --plant raw-scale   # one plant; RED is success
    py -3.14 scripts/mc_cl570_range_input.py --record       # the dated record on the REAL cache

FIXED IN THIS DOCSTRING BEFORE THE FIRST RUN; research/R-CL570-CL571-range-input.md section 6 carries it and
the two corrections running it forced.

WORLDS: planted cache files in a temporary folder, read through the REAL `series/range_input.py` and the
real data door. No return is read and no live store is touched, except that --record READS the cache.

  I1  SCALE      every equity read is the raw bar times that day's series close over raw close: its
                 high over close equals the raw bar's, and low <= close <= high
  I2  NO_RANGE   a bar with no recorded range never reads, on either market
  I3  FORMING    a row beyond R-TB-4's trusted count never reads, however settled the series' close is
  I4  CAUSAL     changing every bar after t, including a later dividend that restates the whole adjusted
                 history, changes no read at or before t in shape
  I5  ROUTINE    a bar inside a stretch where no-range bars are routine does not read; clean bars do
  I6  SCOPE      FX, intraday equity, an OTC name, an unknown venue and an unmeasured type never read,
                 even with a file beside them; a listed equity and each crypto interval do
  I7  SOURCE     a crypto read equals the Binance companion's hours, with a poisoned vendor OHLCV beside it
  I8  OTHER_BAR  a daily series stamped a day late, or at another asset's level, reads almost nothing, and
                 an aligned one reads at least ALIGNED_FLOOR of its bars
  I9  COARSE     a 4h or 8h read is its clock slot's hours; a slot with an hour missing never reads
  I10 ONE_FETCH  a native crypto bar whose close differs from the series' never reads
  I11 SHIPPED    a planted range rule through the shipped `single_returns`: positions equal an independent
                 walk, a no-range bar changes nothing, and a truncated series decides the same bars
DECISION RULE: adopt as built iff every invariant holds on every seed and each plant turns its own RED.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import market_data as MD                # noqa: E402
from adaptive_apex.governance.gate_report import write_record           # noqa: E402
from adaptive_apex.series import clock_bars as CB                       # noqa: E402
from adaptive_apex.series import range_input as RI                      # noqa: E402

OUT = REPO / "artifacts" / "cl570_range_input"
R24 = {
    "ratchet": "I1, I3 and I4 tighten only: a read once on one scale and causal stays so",
    "triangulation": "code (the real reader and door on planted files), the real cache (--record), "
                     "research (the note's graded table and the rulings' own break tests)",
}
FIXED_SEEDS = (20261106, 570, 571)
N_WORLDS = 8
#: CHOSEN A PRIORI: an aligned coin reads on most days. The floor only has to separate it from a
#: misaligned one, which reads almost none; the real cache's figure is in --record.
ALIGNED_FLOOR = 0.80
MISALIGNED_CEILING = 0.10
PLANTS = {
    "raw-scale": ("I1", lambda: _patch(RI, "_carry", lambda close, raw: 1.0)),
    "no-range": ("I2", lambda: _patch(RI, "_no_range", lambda o, h, l, c: False)),
    "forming": ("I3", lambda: _patch(RI, "_trusted_count", lambda rows, a, b: rows)),
    "next-bar": ("I4", lambda: _patch(RI, "_row_at", _next_row)),
    "routine": ("I5", lambda: _patch(RI, "_routine", lambda held, window: False)),
    "fx-open": ("I6", lambda: _patch(RI, "_market_of", lambda s: RI.EQUITY)),
    "otc-open": ("I6", lambda: _patch(RI, "_listed", lambda s: (True, "planted"))),
    "vendor-source": ("I7", lambda: _patch(RI, "_crypto_range_path", _vendor_path)),
    "no-guard": ("I8", lambda: _patch(RI, "_daily_guard", lambda c, b: None)),
    "partial-slot": ("I9", lambda: _patch(RI, "_grouped", _all_whole(RI._grouped))),
    "any-close": ("I10", lambda: _patch(RI, "_same_close", lambda c, b: True)),
}


@contextlib.contextmanager
def _patch(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    RI.reset()
    try:
        yield
    finally:
        setattr(obj, name, old)
        RI.reset()


def _next_row(table, stamp):
    later = sorted(k for k in table.bars if k > stamp)
    return table.bars[later[0]] if later else table.bars.get(stamp)


def _vendor_path(symbol, file_interval):
    return Path(MD.CACHE) / f"{symbol.replace('.', '_')}_ohlcv.csv"


def _all_whole(real):
    def wrapped(*a, **k):
        t = real(*a, **k)
        return RI._Table({s: b._replace(whole=True) for s, b in t.bars.items()}, t.forming)
    return wrapped


@contextlib.contextmanager
def _cache():
    with tempfile.TemporaryDirectory(prefix="rng") as tmp:
        root = Path(tmp)
        (root / "binance_ohlcv").mkdir()
        old = MD.CACHE, MD.COMPANION_DIR
        MD.CACHE, MD.COMPANION_DIR = root, root / "binance_ohlcv"
        RI.reset()
        try:
            yield root
        finally:
            MD.CACHE, MD.COMPANION_DIR = old
            RI.reset()


def _write(path, head, rows, **side):
    body = "\n".join(",".join(repr(x) if isinstance(x, float) else str(x) for x in r) for r in rows)
    write_record(head + "\n" + body + "\n", path)
    side.setdefault("bars", len(rows))
    side.setdefault("last", rows[-1][0])
    write_record(json.dumps(side), path.with_name(path.name[:-4] + ".provenance.json"))


def _dates(n, start="2020-01-01", weekdays=True):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if not weekdays or d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def equity_world(rng, n=700, flats=(), routine_block=None, later=None):
    """Raw bars with splits and dividends, and the adjusted series a loop would read. `later` restates:
    a dividend after bar `later` multiplies every earlier adjusted close, as the vendor does."""
    dates, raw, price = _dates(n), [], 100.0
    for i in range(n):
        o = price * (1 + rng.gauss(0, .004))
        c = o * (1 + rng.gauss(0, .012))
        h = max(o, c) * (1 + abs(rng.gauss(0, .006)))
        l = min(o, c) * (1 - abs(rng.gauss(0, .006)))
        if i in flats or (routine_block and routine_block[0] <= i < routine_block[1] and i % 3 == 0):
            o = h = l = c
        raw.append((dates[i], o, h, l, c))
        price = c
    split = rng.randrange(n // 4, n // 2)
    factor, adj = 1.0, [0.0] * n
    for i in range(n - 1, -1, -1):
        adj[i] = raw[i][4] * factor
        if i == split:
            factor *= 0.5
        if i % 63 == 0:
            factor *= 0.995
    if later is not None:
        adj = [a * (0.97 if i <= later else 1.0) for i, a in enumerate(adj)]
    return raw, list(zip(dates, adj))


def put_equity(root, sym, raw, trusted=None):
    n = len(raw)
    _write(root / f"{sym.replace('.', '_')}_ohlcv.csv", "date,open,high,low,close,adjusted_close,volume",
           [r + (r[4], 1000.0) for r in raw], trusted_bars=n if trusted is None else trusted)


def put_listing(root, **venues):
    write_record(json.dumps({"venues": venues}), root / "catalogue_us_listing.json")


def hours_world(rng, days=120, drop=(), start="2022-01-03"):
    """Whole UTC days of hourly bars, minus `drop`. Returns the companion rows (stamp, o, h, l, c, v)."""
    d, rows, p = dt.date.fromisoformat(start), [], 100.0
    for _ in range(days):
        for hour in range(24):
            o = p * (1 + rng.gauss(0, .001))
            c = o * (1 + rng.gauss(0, .006))
            h, l = max(o, c) * (1 + abs(rng.gauss(0, .002))), min(o, c) * (1 - abs(rng.gauss(0, .002)))
            stamp = f"{d.isoformat()} {hour:02d}:00"
            if stamp not in drop:
                rows.append((stamp, o, h, l, c, 1.0))
            p = c
        d += dt.timedelta(days=1)
    return rows


def put_crypto(root, sym, rows, interval="1h", trusted=None):
    stem = sym.replace(".", "_")
    n = len(rows)
    _write(root / "binance_ohlcv" / f"{stem}_{interval}.csv", "date,open,high,low,close,volume", rows)
    _write(root / f"{stem}_{interval}.csv", "date,value", [(r[0], r[4]) for r in rows],
           trusted_bars=n if trusted is None else trusted)


def daily_truth(rows):
    days = {}
    for s, o, h, l, c, _v in rows:
        a = days.setdefault(s[:10], [o, h, l, c, 0])
        a[1], a[2], a[3], a[4] = max(a[1], h), min(a[2], l), c, a[4] + 1
    return days


# ---------------------------------------------------------------------------------- the invariants
def i1_scale(rng):
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        raw, s = equity_world(rng)
        put_equity(root, "AAA.US", raw)
        p, reads = {"symbol": "AAA.US", "interval": "1d"}, 0
        for i in range(len(s)):
            r = RI.bar_range(s, i, p)
            if r is None:
                continue
            reads += 1
            c, rb = s[i][1], raw[i]
            if not r.low * (1 - 1e-12) <= c <= r.high * (1 + 1e-12):
                return f"close outside the range at bar {i}"
            if abs(r.high / c - rb[2] / rb[4]) > 1e-9 or abs(r.low / c - rb[3] / rb[4]) > 1e-9:
                return f"bar {i} is not on the close's scale: {r.high / c} vs {rb[2] / rb[4]}"
        return None if reads > len(s) * .9 else f"only {reads} of {len(s)} read"


def i2_no_range(rng):
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        flats = {100, 300, 500}
        raw, s = equity_world(rng, flats=flats)
        put_equity(root, "AAA.US", raw)
        p = {"symbol": "AAA.US", "interval": "1d"}
        for i in flats:
            r, why = RI.explain(s, i, p)
            if r is not None or why != RI.NO_RANGE:
                return f"equity no-range bar {i} read as {r} ({why})"
        rows = hours_world(rng, days=10)
        i = 40
        st, o, h, l, c, v = rows[i]
        rows[i] = (st, c, c, c, c, v)
        put_crypto(root, "BBB.CC", rows)
        ser = [(x[0], x[4]) for x in rows]
        r, why = RI.explain(ser, i, {"symbol": "BBB.CC", "interval": "1h"})
        return None if r is None and why == RI.NO_RANGE else f"crypto no-range bar read as {r} ({why})"


def i3_forming(rng):
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        raw, s = equity_world(rng)
        put_equity(root, "AAA.US", raw, trusted=len(raw) - 1)
        r, why = RI.explain(s, len(s) - 1, {"symbol": "AAA.US", "interval": "1d"})
        if r is not None or why != RI.FORMING:
            return f"equity forming row read as {r} ({why})"
        rows = hours_world(rng, days=6)
        put_crypto(root, "BBB.CC", rows, trusted=len(rows) - 1)
        ser = [(x[0], x[4]) for x in rows]
        r, why = RI.explain(ser, len(ser) - 1, {"symbol": "BBB.CC", "interval": "1h"})
        if r is not None or why != RI.FORMING:
            return f"crypto forming hour read as {r} ({why})"
        # the day whose last hour is forming is not a finished daily bar
        day = rows[-1][0][:10]
        r, why = RI.explain([(day, rows[-1][4])], 0, {"symbol": "BBB.CC", "interval": "1d"})
        return None if r is None and why == RI.FORMING else f"forming day read as {r} ({why})"


def i4_causal(rng):
    state = rng.getstate()
    t = 400
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        raw_a, s_a = equity_world(rng)
        rng.setstate(state)
        raw_b, s_b = equity_world(rng, later=t + 50)
        tail = random.Random(rng.random())
        for i in range(t + 1, len(raw_b)):
            # The SHAPE must move too. Scaling a whole bar by one factor leaves high over close as it
            # was, and a read of the next bar then shows nothing: this gate's first form read GREEN
            # against its own look-ahead plant for exactly that reason.
            k, wide = 1 + tail.gauss(0, .05), 1 + abs(tail.gauss(0, .03)) + .01
            d, o, h, l, c = raw_b[i]
            raw_b[i] = (d, o * k, h * k * wide, l * k / wide, c * k)
            s_b[i] = (s_b[i][0], s_b[i][1] * k)
        put_equity(root, "AAA.US", raw_a)
        put_equity(root, "BBB.US", raw_b)
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"},
                    BBB={"exchange": "NYSE", "type": "Common Stock"})
        for i in range(300, t + 1):
            a = RI.bar_range(s_a, i, {"symbol": "AAA.US", "interval": "1d"})
            b = RI.bar_range(s_b, i, {"symbol": "BBB.US", "interval": "1d"})
            if (a is None) != (b is None):
                return f"bar {i} read differently on a changed future"
            if a and abs(a.high / s_a[i][1] - b.high / s_b[i][1]) > 1e-9:
                return f"bar {i}'s shape moved with bars after it"
    return None


def i5_routine(rng):
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        raw, s = equity_world(rng, routine_block=(200, 320))
        put_equity(root, "AAA.US", raw)
        p = {"symbol": "AAA.US", "interval": "1d"}
        bar = 301
        if raw[bar][2] <= raw[bar][3]:
            bar = 302
        r, why = RI.explain(s, bar, p)
        if r is not None or why != RI.ROUTINE:
            return f"a bar in a routine stretch read as {r} ({why})"
        return None if RI.bar_range(s, 100, p) is not None else "a clean bar did not read"


def i6_scope(rng):
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"},
                    OTC={"exchange": "PINK", "type": "Common Stock"},
                    WAR={"exchange": "NYSE", "type": "Warrant"})
        raw, s = equity_world(rng)
        for sym in ("AAA.US", "OTC.US", "WAR.US", "NON.US", "EURUSD.FOREX", "ZZZ.LSE", "GC.COMM"):
            put_equity(root, sym, raw)
        want = {("AAA.US", "1d"): True, ("ZZZ.LSE", "1d"): True, ("OTC.US", "1d"): False,
                ("WAR.US", "1d"): False, ("NON.US", "1d"): False, ("EURUSD.FOREX", "1d"): False,
                ("GC.COMM", "1d"): False, ("AAA.US", "1h"): False, ("AAA.US", "15m"): False,
                ("BBB.CC", "15m"): True, ("BBB.CC", "1h"): True, ("BBB.CC", "4h"): True,
                ("BBB.CC", "1d"): True}
        for (sym, iv), expect in want.items():
            got = RI.scope(sym, iv).open
            if got != expect:
                return f"{sym} at {iv}: scope reads {got}, wanted {expect}"
            if sym.endswith(".CC") or iv != "1d":
                continue
            r = RI.bar_range(s, 100, {"symbol": sym, "interval": iv})
            if (r is not None) != expect:
                return f"{sym} at {iv}: the read is {r}, wanted open={expect}"
    return None


def i7_source(rng):
    with _cache() as root:
        rows = hours_world(rng, days=60)
        put_crypto(root, "BBB.CC", rows)
        truth = daily_truth(rows)
        # a poisoned vendor daily OHLCV beside it, as the cache really holds
        put_equity(root, "BBB.CC", [(d, a[0] * 1.2, a[1] * 1.3, a[2] * .7, a[3]) for d, a in truth.items()])
        ser = [(d, a[3]) for d, a in truth.items()]
        reads = 0
        for i, (d, _c) in enumerate(ser):
            r = RI.bar_range(ser, i, {"symbol": "BBB.CC", "interval": "1d"})
            if r is None:
                continue
            reads += 1
            a = truth[d]
            if (r.open, r.high, r.low) != (a[0], a[1], a[2]):
                return f"{d} read {r}, the hours say {a[:3]}"
        return None if reads >= len(ser) * ALIGNED_FLOOR else f"only {reads} of {len(ser)} read"


def i8_other_bar(rng):
    with _cache() as root:
        rows = hours_world(rng, days=200)
        put_crypto(root, "BBB.CC", rows)
        truth = daily_truth(rows)
        days = sorted(truth)
        p = {"symbol": "BBB.CC", "interval": "1d"}

        def share(ser):
            RI.reset()
            return sum(RI.bar_range(ser, i, p) is not None for i in range(len(ser))) / len(ser)
        aligned = [(d, truth[d][3] * (1 + rng.gauss(0, .0005))) for d in days]
        late = [(d, truth[days[i - 1]][3]) for i, d in enumerate(days) if i]
        other = [(d, truth[d][3] / 3000.0) for d in days]
        got = {"aligned": share(aligned), "late": share(late), "other": share(other)}
        if got["aligned"] < ALIGNED_FLOOR:
            return f"aligned reads {got['aligned']:.3f}"
        if got["late"] > MISALIGNED_CEILING or got["other"] > MISALIGNED_CEILING:
            return f"a bar of another day or asset read: {got}"
    return None


def i9_coarse(rng):
    with _cache() as root:
        missing = {"2022-01-05 09:00", "2022-01-07 17:00"}
        rows = hours_world(rng, days=20, drop=missing)
        put_crypto(root, "BBB.CC", rows)
        hourly = [(r[0], r[4]) for r in rows]
        for iv, k in (("4h", 4), ("8h", 8)):
            ser = CB.cut_for("BBB.CC", hourly, span_minutes=60 * k, step_minutes=60)
            p, reads = {"symbol": "BBB.CC", "interval": iv}, 0
            for i, (stamp, close) in enumerate(ser):
                r, why = RI.explain(ser, i, p)
                t = dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M")
                first = t.replace(hour=t.hour - t.hour % k)
                want = [x for x in rows if first <= dt.datetime.strptime(x[0], "%Y-%m-%d %H:%M") <= t]
                if why == RI.NO_BAR:
                    return f"{iv} bar {stamp} has no bar in the table"
                if len(want) < k or t.hour % k != k - 1:
                    if r is not None:
                        return f"{iv} partial slot at {stamp} read {r}"
                    continue
                reads += 1
                if r is None or (r.open, r.high, r.low) != (want[0][1], max(x[2] for x in want),
                                                            min(x[3] for x in want)):
                    return f"{iv} bar {stamp} read {r} ({why})"
            if not reads:
                return f"{iv}: nothing read"
    return None


def i10_one_fetch(rng):
    with _cache() as root:
        rows = hours_world(rng, days=6)
        put_crypto(root, "BBB.CC", rows)
        ser = [(x[0], x[4]) for x in rows]
        ser[50] = (ser[50][0], ser[50][1] * 1.001)
        r, why = RI.explain(ser, 50, {"symbol": "BBB.CC", "interval": "1h"})
        if r is not None or why != RI.CLOSE_DISAGREES:
            return f"a close from another fetch read as {r} ({why})"
        r, _why = RI.explain(ser, 51, {"symbol": "BBB.CC", "interval": "1h"})
        return None if r is not None else "a bar that agrees did not read"


def i11_shipped(rng):
    import scripts.run_specifications as rs
    fam = "_plant_range_rule"

    def rule(s, i, p, pos):
        r = RI.bar_range(s, i, p)
        if r is None:
            return pos
        ibs = (s[i][1] - r.low) / (r.high - r.low)
        return 1 if ibs < .2 else 0 if ibs > .8 else pos
    with _cache() as root:
        put_listing(root, AAA={"exchange": "NYSE", "type": "Common Stock"})
        raw, s = equity_world(rng, flats={250, 251})
        put_equity(root, "AAA.US", raw)
        params = {"symbol": "AAA.US", "interval": "1d"}
        rs.SINGLE[fam] = rule
        try:
            pos, walk = 0, {}
            for i in range(rs.WARMUP, len(s)):
                bar = raw[i]
                k = s[i][1] / bar[4]
                if bar[2] > bar[3]:
                    ibs = (s[i][1] - bar[3] * k) / (bar[2] * k - bar[3] * k)
                    pos = 1 if ibs < .2 else 0 if ibs > .8 else pos
                walk[i] = pos
            import math
            expect = []
            for i in range(rs.WARMUP, len(s)):
                held = walk.get(i - 1, 0)
                x = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
                if walk[i] != held:
                    x -= .001 / 2
                expect.append(x)
            got = rs.single_returns({"AAA.US": s}, fam, params, .001)
            if len(got) != len(expect) or any(abs(a - b) > 1e-12 for a, b in zip(got, expect)):
                return "the shipped path disagrees with an independent walk"
            t = rs.WARMUP + 200
            short = rs.single_returns({"AAA.US": s[:t]}, fam, params, .001)
            if any(abs(a - b) > 1e-12 for a, b in zip(short, got)):
                return "a truncated series decided an earlier bar differently"
            fx = rs.single_returns({"AAA.US": s}, fam, {"symbol": "EURUSD.FOREX", "interval": "1d"}, .001)
            if any(fx):
                return "a rule on an FX series traded on a range"
        finally:
            rs.SINGLE.pop(fam, None)
    return None


INVARIANTS = {"I1": i1_scale, "I2": i2_no_range, "I3": i3_forming, "I4": i4_causal, "I5": i5_routine,
              "I6": i6_scope, "I7": i7_source, "I8": i8_other_bar, "I9": i9_coarse, "I10": i10_one_fetch,
              "I11": i11_shipped}


def run_all(seeds):
    failures = {}
    for seed in seeds:
        for w in range(N_WORLDS):
            for name, fn in INVARIANTS.items():
                why = fn(random.Random(f"{seed}/{w}/{name}"))
                if why:
                    failures.setdefault(name, f"seed {seed} world {w}: {why}")
    return failures


def gate(seeds) -> int:
    healthy = run_all(seeds)
    print("HEALTHY:", "GREEN" if not healthy else f"RED {healthy}")
    wrong = []
    for name, (target, make) in PLANTS.items():
        with make():
            got = run_all(seeds[:1])
        verdict = "RED" if target in got else "GREEN"
        print(f"PLANT {name:15s} target {target:4s} {verdict}  {got.get(target, '')[:110]}")
        if target not in got:
            wrong.append(name)
    ok = not healthy and not wrong
    print("GATE:", "GREEN" if ok else f"RED (healthy {sorted(healthy)}, plants not firing {wrong})")
    return 0 if ok else 1


# ------------------------------------------------------------------------- the record, real cache only
def read_series(symbol, interval):
    """The series a loop reads, from the cache and through the door, never fetched."""
    return MD.get_bars({"symbol": symbol, "source": "eodhd"}, interval=interval,
                       fetched_on=dt.date.today().isoformat())


def record(as_of: str) -> int:
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = {"as_of": as_of, "coverage": {}, "routine": {}, "naive_scale": {}, "coins": {}}
    for sym, ivs in (("BTC-USD.CC", ("1d", "4h", "8h", "1h", "15m")), ("ETH-USD.CC", ("1d", "1h")),
                     ("XRP-USD.CC", ("1d", "1h")), ("SOL-USD.CC", ("1d", "1h")),
                     ("UNI-USD.CC", ("1d", "1h")), ("ARB-USD.CC", ("1d", "1h")),
                     ("AMD.US", ("1d", "1h")), ("SPY.US", ("1d",)), ("AZN.US", ("1d",)), ("UL.US", ("1d",)),
                     ("SONY.US", ("1d",)), ("TCEHY.US", ("1d",)), ("ATEYY.US", ("1d",)),
                     ("ISUS.LSE", ("1d",)), ("EURUSD.FOREX", ("1d",))):
        for iv in ivs:
            try:
                s = read_series(sym, iv)
            except Exception as exc:                    # noqa: BLE001
                out["coverage"][f"{sym}@{iv}"] = f"no series: {type(exc).__name__}"
                continue
            RI.reset()
            cov = RI.coverage(sym, iv, s)
            bad = 0
            for i in range(len(s)):
                r = RI.bar_range(s, i, {"symbol": sym, "interval": iv})
                if r and not (r.low * (1 - 1e-9) <= s[i][1] <= r.high * (1 + 1e-9)):
                    bad += 1
            out["coverage"][f"{sym}@{iv}"] = {"bars": len(s), "reasons": cov, "close_outside_read": bad}
    # R-CL571-2: which listed names' stretches each cut would skip, on the real files
    import csv
    venues = json.loads(read_shared_text(MD.CACHE / "catalogue_us_listing.json"))["venues"]
    for path in sorted(MD.CACHE.glob("*_ohlcv.csv")):
        stem = path.name[:-10]
        if stem.endswith(("_CC", "_FOREX")):
            continue
        code = stem.rsplit("_", 1)[0]
        if stem.endswith("_US") and venues.get(code, {}).get("exchange") not in RI.EXCHANGE_VENUES:
            continue
        rows = list(csv.DictReader(read_shared_text(path).splitlines()))
        flags = [float(r["high"]) <= float(r["low"]) for r in rows]
        held, peak, windows, over = 0, 0.0, 0, {.02: 0, .05: 0, .10: 0}
        for i, f in enumerate(flags):
            held += f
            if i >= RI.ROUTINE_WINDOW:
                held -= flags[i - RI.ROUTINE_WINDOW]
            share = held / min(i + 1, RI.ROUTINE_WINDOW)
            if i + 1 >= RI.ROUTINE_WINDOW:
                peak = max(peak, share)
            windows += 1
            for c in over:
                over[c] += share > c
        if peak > 0:
            out["routine"][stem] = {"peak_share": round(peak, 4), "bars": windows,
                                    "bars_over": {str(c): v for c, v in over.items()},
                                    "newest_share": round(held / RI.ROUTINE_WINDOW, 4)}
    out["routine_peaks_sorted"] = sorted((v["peak_share"] for v in out["routine"].values()), reverse=True)
    # R-CL570-2: the daily guard's reading on every coin that has both files
    for path in sorted((MD.CACHE / "binance_ohlcv").glob("*_1h.csv")):
        stem = path.name[:-7]
        sym = stem.replace("_", ".")
        daily = MD.CACHE / f"{stem}_daily.csv"
        if not daily.exists():
            continue
        s = MD.get_daily({"symbol": sym, "source": "eodhd"}, fetched_on=as_of)
        RI.reset()
        cov = RI.coverage(sym, "1d", s)
        reads = cov.get(RI.READ, 0)
        hours = {r[0][:10]: r[4] for r in RI._rows(path)}
        ratio = sorted(c / hours[d[:10]] for d, c in s[-250:] if hours.get(d[:10]))
        out["coins"][stem] = {"bars": len(s), "last": s[-1][0], "read": reads, "reasons": cov,
                              "median_ratio_250": round(ratio[len(ratio) // 2], 6) if ratio else None}
    far = {k: v for k, v in out["coins"].items()
           if v["median_ratio_250"] is None or abs(v["median_ratio_250"] - 1) > .05}
    out["coins_far_from_binance"] = sorted(far)
    near = [v["read"] / max(1, v["bars"] - v["reasons"].get(RI.NO_BAR, 0) - v["reasons"].get(RI.PARTIAL, 0))
            for k, v in out["coins"].items() if k not in far]
    near.sort()
    out["near_coin_read_share"] = {"n": len(near), "min": round(near[0], 4),
                                   "median": round(near[len(near) // 2], 4)}
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"mc_cl570_{as_of}.json"
    print("wrote", write_record(json.dumps(out, indent=1, sort_keys=True), target))
    for k, v in out["coverage"].items():
        print(k, v if isinstance(v, str) else (v["bars"], v["reasons"], v["close_outside_read"]))
    print("routine peaks", out["routine_peaks_sorted"][:16])
    print("far", len(far), "of", len(out["coins"]), out["coins_far_from_binance"])
    print("near-coin read share", out["near_coin_read_share"])
    return 0


def agreement(as_of: str) -> int:
    """The reader against the rulings' own break tests, by the same entry formulas: the reader's entries
    against the equity check's one-scale arm, and its daily crypto range against whole UTC days."""
    import csv
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out = {"as_of": as_of, "equity": {}, "crypto": {}}

    def entries(C, H, L, keep):
        got = {"ibs": set(), "nr7": set(), "keltner": set()}
        for i in range(20, len(C)):
            if not all(keep[j] for j in range(i - 13, i + 1)):
                continue
            rng = H[i] - L[i]
            if rng > 0 and (C[i] - L[i]) / rng < .2:
                got["ibs"].add(i)
            if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]:
                got["nr7"].add(i)
            tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
            if abs(C[i] - sum(C[i - 19:i + 1]) / 20.0) > 1.5 * sum(tr) / 14.0:
                got["keltner"].add(i)
        return got
    for sym in ("SPY.US", "AMD.US", "XOM.US", "KO.US", "JPM.US", "SONY.US", "UL.US", "AZN.US"):
        rows = list(csv.DictReader(read_shared_text(MD.CACHE / f"{sym.replace('.', '_')}_ohlcv.csv").splitlines()))[-3000:]
        s = [(r["date"], float(r["adjusted_close"])) for r in rows]
        k = [float(r["adjusted_close"]) / float(r["close"]) for r in rows]
        H, L = [float(r["high"]) * x for r, x in zip(rows, k)], [float(r["low"]) * x for r, x in zip(rows, k)]
        C = [c for _d, c in s]
        p = {"symbol": sym, "interval": "1d"}
        reads = [RI.bar_range(s, i, p) for i in range(len(s))]
        keep = [r is not None for r in reads]
        a = entries(C, H, L, keep)
        b = entries(C, [r.high if r else c for r, c in zip(reads, C)],
                    [r.low if r else c for r, c in zip(reads, C)], keep)
        raw = entries(C, [float(r["high"]) for r in rows], [float(r["low"]) for r in rows], keep)
        out["equity"][sym] = {"bars": len(s), "read": sum(keep),
                              "reader_vs_one_scale": {n: len(a[n] ^ b[n]) for n in a},
                              "raw_range_vs_one_scale": {n: [len(a[n] ^ raw[n]), len(a[n])] for n in a}}
    for sym in ("BTC-USD.CC", "ETH-USD.CC", "XRP-USD.CC", "SOL-USD.CC"):
        s = MD.get_daily({"symbol": sym, "source": "eodhd"}, fetched_on=as_of)[-720:]
        cov = RI.coverage(sym, "1d", s)
        out["crypto"][sym] = {"bars": len(s), "reasons": cov}
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / f"agreement_{as_of}.json"
    print("wrote", write_record(json.dumps(out, indent=1, sort_keys=True), target))
    print(json.dumps(out, indent=0)[:3500])
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant", choices=sorted(PLANTS))
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--agreement", action="store_true")
    ap.add_argument("--as-of", default=dt.date.today().isoformat())
    a = ap.parse_args(argv)
    if a.record:
        return record(a.as_of)
    if a.agreement:
        return agreement(a.as_of)
    seeds = FIXED_SEEDS + ((a.seed,) if a.seed is not None else ())
    if a.plant:
        with PLANTS[a.plant][1]():
            got = run_all(seeds[:1])
        print(f"PLANT {a.plant}: {got}")
        return 1 if got else 0
    return gate(seeds)


if __name__ == "__main__":
    sys.exit(main())
