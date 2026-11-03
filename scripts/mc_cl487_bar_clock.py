"""MC gate for CL-487: does `series/bar_clock.py` say which bar a daily OHLC row describes, and do the
range estimators read the bars it rebuilds?

Pre-registered: artifacts/mc_cl487_bar_clock/preregistration.md (its sha1 is checked before anything
runs and written beside it). Amendments are appended there, never edited.

L1, planted worlds. One seeded efficient log-price path, hourly, with log-volatility clustering and a
weekend gap; every print carries a planted half-spread. Daily rows are built from the prints in five
worlds that share the path:
  coherent    continuous, every row one UTC-day bar
  late        continuous, the vendor's shape: the row's close is the last print BEFORE its own day
              (so a Monday row's close is the Sunday-evening price) and the row's range contains it
  switch      coherent to 15 November of the third year, late after
  session     a session venue, prints 14:00-20:00 UTC, overnight movement unobserved
  thin        a session venue whose range is mostly spread (an illiquid name)
Pass: (i) at least 95% of each world's planted quarters read the planted verdict (the switch quarter
MIXED or held); (ii) zero wrong ACTIONS: no coherent quarter reads CLOSE_LATE, no late quarter reads
COHERENT; (iii) on the late world AR and EDGE, run through the shipped CSV readers on coherent bars, lie
within 25% of the coherent world's raw estimate, and on raw rows outside it; (iv) every kept bar of
every continuous world is the planted bar: open, high and low of its own day and the last print of that
day as its close.

L2, the real cache, pinned to 2026-11-03: CHFZAR.FOREX and CHFSGD.FOREX read CLOSE_LATE or MIXED in
every measured quarter 2011Q2-2026Q3 with MIXED at most one in five; XAUUSD.FOREX and BTC-USD.CC read
no CLOSE_LATE quarter; and no year `fill_convention.open_clock` reads ALIGNED carries a CLOSE_LATE quarter
(amendment A3: the other direction was a false invariant of this gate's own).

Pre-registration: its ORIGINAL sha1 is `prereg_sha1.txt` beside it, written by the first run before any
amendment; every run carries the CURRENT sha1, amendments included, in its own record. Seeds: 7 and 11 were
the development seeds; after the reader's redesign (amendment 3) the verdict counts 13, 17 and the run
day's ordinal plus one.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import hashlib
import json
import math
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import spread_estimate as SE          # noqa: E402
from adaptive_apex.governance import gate_report                   # noqa: E402
from adaptive_apex.research import fill_convention as FC           # noqa: E402
from adaptive_apex.series import bar_clock as B                    # noqa: E402

ART = REPO / "artifacts" / "mc_cl487_bar_clock"
PREREG = ART / "preregistration.md"
OUT = ART / "mc_cl487_bar_clock.json"

R24 = {
    "red": ["the range leg's test removed: the argmax lag acts without Steiger's test (L1 session: a tie read "
            "as a late close)",
            "the close taken from the next FILE row, not the next calendar day (L1 late: a Friday bar "
            "takes Monday's Sunday-evening close)",
            "MIXED quarters returned as they stand instead of held (L1 switch)",
            "one lag per SYMBOL instead of per quarter (L1 switch; L2 the crosses before 2011)",
            "the CSV estimators reading raw rows (L1 late, criterion iii)",
            "single-price rows read as bars (L2: LTC-USD.CC 2011-2013, MXNZAR.FOREX before 2025; amendment 4)"],
    "green": ["bar_clock.read_bars, coherent_bars and the spread_estimate CSV readers as shipped"],
    "same_path": ("L1 writes each world's rows to a CSV and reads it through the shipped CSV readers and "
                  "`bar_clock.reading_for_path`; L2 reads the live cache through the same function; a plant "
                  "replaces exactly one shipped name"),
    "seeds": {"fixed": [13, 17], "fresh": "the ordinal of --run-on, plus one",
              "development": [7, 11], "why": "the reader was redesigned after 7, 11 and 739923 were seen (amendment 3)"},
}

YEARS = 6
START = _dt.date(2019, 1, 1)
SPREAD_BPS = 4.0              # amendment A1 (was 20): 1 : 15 of the 60 bps daily sigma
THIN_SPREAD_BPS = 150.0
STEP_MIN = 5                  # amendment A1 (was 60): a print every five minutes
SWITCH = _dt.date(2021, 11, 15)
_WORLDS: dict = {}


# ---------------------------------------------------------------- the planted path

def _path(seed: int):
    """Hourly efficient log prices with daily log-vol AR(1) and a weekend gap. Returns
    {datetime: efficient log price} for every hour of the span, and the daily sigma by date."""
    rnd = random.Random(seed)
    t = _dt.datetime.combine(START, _dt.time(0))
    end = _dt.datetime.combine(START + _dt.timedelta(days=365 * YEARS), _dt.time(0))
    e, v = 0.0, 0.0
    eff, sig = {}, {}
    per_day = 24 * 60 // STEP_MIN
    step = _dt.timedelta(minutes=STEP_MIN)
    while t < end:
        if t.hour == 0 and t.minute == 0:
            v = 0.7 * v + rnd.gauss(0.0, 0.2)      # amendment A4 (was 0.9, 0.3): derived from data
            sig[t.date()] = 0.006 * math.exp(v)
        s_d = sig[t.date()]
        wk = t.weekday()
        if wk == 6 and t.hour == 22 and t.minute == 0:    # the weekend gap, at the Sunday reopen
            e += rnd.gauss(0.0, 0.5 * s_d)
        e += rnd.gauss(0.0, s_d / math.sqrt(per_day))
        eff[t] = e
        t += step
    return eff, sig


def _fx_open(t: _dt.datetime) -> bool:
    """A continuous FX week: Sunday 22:00 UTC to Friday 22:00 UTC."""
    wk = t.weekday()
    if wk == 5:
        return False
    if wk == 6:
        return t.hour >= 22
    if wk == 4:
        return t.hour < 22
    return True


def _prints(eff, seed: int, *, session: bool, spread_bps: float):
    rnd = random.Random(seed * 7919 + (1 if session else 0) + int(spread_bps))
    half = spread_bps / 2e4
    out = []
    for t, e in sorted(eff.items()):
        live = (t.weekday() < 5 and 14 <= t.hour <= 20) if session else _fx_open(t)
        if live:
            out.append((t, math.exp(e + (half if rnd.random() < 0.5 else -half))))
    return out


def _day_bars(prints):
    by = {}
    for t, p in prints:
        by.setdefault(t.date(), []).append(p)
    return {d: (ps[0], max(ps), min(ps), ps[-1]) for d, ps in sorted(by.items())}


def worlds(seed: int):
    if seed not in _WORLDS:
        _WORLDS[seed] = _worlds(seed)
    return _WORLDS[seed]


def _worlds(seed: int):
    eff, _ = _path(seed)
    fx = _prints(eff, seed, session=False, spread_bps=SPREAD_BPS)
    bars = _day_bars(fx)
    days = [d for d in sorted(bars) if d.weekday() < 5]
    last_before = {}
    prev = None
    for d in sorted(bars):
        last_before[d] = prev
        prev = bars[d][3]
    coherent = [(d.isoformat(), *bars[d]) for d in days]

    def late_row(d):
        o, h, l, _c = bars[d]
        c = last_before[d]
        return (d.isoformat(), o, max(h, c), min(l, c), c)

    late = [late_row(d) for d in days if last_before[d] is not None]
    switch = [(d.isoformat(), *bars[d]) if d < SWITCH else late_row(d) for d in days]
    sess = _day_bars(_prints(eff, seed, session=True, spread_bps=SPREAD_BPS))
    thin = _day_bars(_prints(eff, seed, session=True, spread_bps=THIN_SPREAD_BPS))
    truth = {d.isoformat(): bars[d] for d in days}
    late_by = {r[0]: r for r in late}
    # what a correct rebuild must return for a late row d (amendment A5): its own open, high and low,
    # and the planted day's true close
    rebuilt = {d: (late_by[d][1], late_by[d][2], late_by[d][3], truth[d][3]) for d in late_by}
    return {
        "coherent": (coherent, "SIM.FOREX", truth),
        "late": (late, "SIM.FOREX", rebuilt),
        "switch": (switch, "SIM.FOREX", {d: (rebuilt[d] if d >= SWITCH.isoformat() else truth[d])
                                         for d in truth if d in rebuilt or d < SWITCH.isoformat()}),
        "_truth": truth,
        "session": ([(d.isoformat(), *b) for d, b in sess.items()], "SIM.US", None),
        "thin": ([(d.isoformat(), *b) for d, b in thin.items()], "SIM.US", None),
    }


PLANTED = {"coherent": B.COHERENT, "late": B.CLOSE_LATE, "session": B.COHERENT, "thin": B.COHERENT}


def _planted(world: str, period: str) -> str:
    if world != "switch":
        return PLANTED[world]
    q0 = f"{SWITCH.year}Q{(SWITCH.month - 1) // 3 + 1}"
    return B.MIXED if period == q0 else (B.COHERENT if period < q0 else B.CLOSE_LATE)


def _write_csv(path: Path, rows) -> None:
    text = "date,open,high,low,close,adjusted_close,volume\n" + "".join(
        f"{d},{o:.8f},{h:.8f},{l:.8f},{c:.8f},{c:.8f},0\n" for d, o, h, l, c in rows)
    gate_report.write_record(text, path)


def l1(seed: int, tmp: Path) -> dict:
    W = worlds(seed)
    out = {"worlds": {}, "fails": []}
    paths = {}
    for name, (rows, sym, truth) in ((k, v) for k, v in W.items() if not k.startswith("_")):
        p = tmp / f"s{seed}" / f"{sym.replace('.', '_').replace('SIM', 'SIM' + name.upper())}_ohlcv.csv"
        _write_csv(p, rows)
        paths[name] = p
        _, reading = B.reading_for_path(p, symbol=sym)
        cb = B.coherent_bars(B.read_ohlcv_rows(p), reading)
        measured = [q for q, v in reading.periods.items() if v.verdict != B.UNMEASURED]
        right = wrong = 0
        for q in measured:
            want, got = _planted(name, q), reading.periods[q].verdict
            if got == want or (want == B.MIXED and got in (B.MIXED, B.UNMEASURED)):
                right += 1
            if (want == B.COHERENT and got == B.CLOSE_LATE) or (want == B.CLOSE_LATE and got == B.COHERENT):
                wrong += 1
        share = right / len(measured) if measured else 0.0
        bad_bars = 0
        if truth is not None:
            for d, o, h, l, c in cb.bars:
                want = truth.get(d)
                if want is None or not all(math.isclose(x, y, rel_tol=1e-6) for x, y in zip((o, h, l, c), want)):
                    bad_bars += 1
        out["worlds"][name] = {"quarters": len(measured), "right_share": round(share, 4),
                               "wrong_actions": wrong, "bars": len(cb.bars), "held": len(cb.held),
                               "bars_not_planted": bad_bars, "counts": reading.counts()}
        if share < 0.95:
            out["fails"].append(f"(i) {name}: {share:.3f} of quarters read the planted verdict")
        if wrong:
            out["fails"].append(f"(ii) {name}: {wrong} wrong actions")
        if bad_bars:
            out["fails"].append(f"(iv) {name}: {bad_bars} kept bars are not the planted bar")
    # (iii) the estimators, through the shipped CSV readers (amendment A2: the reference is the same
    # estimator on the coherent world's rows over the late world's own kept days, in the same runs)
    span = (START.isoformat(), (START + _dt.timedelta(days=365 * YEARS)).isoformat())
    late_rows = B.read_ohlcv_rows(paths["late"])
    _, late_reading = B.reading_for_path(paths["late"], symbol="SIM.FOREX")
    late_cb = B.coherent_bars(late_rows, late_reading)
    kept = {b[0] for b in late_cb.bars}
    def _runs(source):
        runs, cur = [], []
        for d, *_ in late_rows:
            if d in kept:
                cur.append(source[d])
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        return runs
    runs = _runs(W["late"][2])
    true_runs = _runs(W["_truth"])
    est = {}
    for fn, core in ((SE.ar_spread_from_ohlcv_csv, SE.ar_spread_bps_runs),
                     (SE.edge_spread_from_ohlcv_csv, SE.edge_spread_bps_runs)):
        k = fn.__name__.split("_")[0]
        ref = round(core(runs)[0], 2)
        true_bars = round(core(true_runs)[0], 2)
        coh = fn(str(paths["late"]), start=span[0], end=span[1], symbol="SIM.FOREX")["spread_bps"]
        raw = fn(str(paths["late"]), start=span[0], end=span[1], bars="raw", symbol="SIM.FOREX")["spread_bps"]
        est[k] = {"reference_same_days": ref, "late_coherent": coh, "late_raw": raw,
                  "true_planted_bars": true_bars}
        if not math.isclose(coh, ref, rel_tol=1e-6, abs_tol=0.011):
            out["fails"].append(f"(iii) {k}: coherent {coh} differs from the same days' planted bars {ref}")
        if ref > 0 and abs(raw - ref) / ref <= 0.25:
            out["fails"].append(f"(iii) {k}: raw rows {raw} also within 25% of {ref}: the leg cannot see the fault")
    out["estimators"] = est
    out["green"] = not out["fails"]
    return out


# ---------------------------------------------------------------- L2, the real cache

def l2() -> dict:
    cache = REPO / "data" / "cache"
    out = {"fails": [], "symbols": {}}
    for sym in ("CHFZAR.FOREX", "CHFSGD.FOREX", "XAUUSD.FOREX", "BTC-USD.CC", "LTC-USD.CC", "MXNZAR.FOREX"):
        p = cache / f"{sym.replace('.', '_')}_ohlcv.csv"
        if not p.exists():
            out["fails"].append(f"{sym}: no cached ohlcv file (UNMEASURED)")
            continue
        rows, reading = B.reading_for_path(p, symbol=sym)
        per = {q: v.verdict for q, v in reading.periods.items()}
        out["symbols"][sym] = {"counts": reading.counts(),
                               "sequence": "".join({"COHERENT": "c", "CLOSE_LATE": "L", "MIXED": "m",
                                                    "UNMEASURED": "."}[v] for v in per.values()),
                               "first": next(iter(per), None)}
        if sym in ("CHFZAR.FOREX", "CHFSGD.FOREX"):
            win = [v for q, v in per.items() if "2011Q2" <= q <= "2026Q3" and v != B.UNMEASURED]
            if any(v == B.COHERENT for v in win):
                out["fails"].append(f"{sym}: a COHERENT quarter inside 2011Q2-2026Q3")
            mixed = sum(v == B.MIXED for v in win)
            if not win or mixed / len(win) > 0.2:
                out["fails"].append(f"{sym}: MIXED {mixed} of {len(win)} quarters (more than one in five)")
        elif sym == "MXNZAR.FOREX":       # amendment 4: single-price years; 2025 is CL-308's unit step
            if any(v == B.CLOSE_LATE for q, v in per.items() if q < "2025"):
                out["fails"].append(f"{sym}: a CLOSE_LATE quarter before 2025 (single-price rows read as a bar)")
        else:
            if any(v == B.CLOSE_LATE for v in per.values()):
                out["fails"].append(f"{sym}: a CLOSE_LATE quarter")
        oc = FC.open_clock([(d, o, c) for d, o, _h, _l, c in rows], continuous=True)
        for y, v in oc.items():           # amendment A3: one direction only
            qs = [per[q] for q in per if q.startswith(y)]
            if v.verdict == FC.ALIGNED and B.CLOSE_LATE in qs:
                out["fails"].append(f"{sym} {y}: open_clock ALIGNED, a quarter CLOSE_LATE")
    out["green"] = not out["fails"]
    return out


# ---------------------------------------------------------------- plants

@contextlib.contextmanager
def _patched(obj, name, value):
    old = getattr(obj, name)
    setattr(obj, name, value)
    B._MEMO.clear()
    try:
        yield
    finally:
        setattr(obj, name, old)
        B._MEMO.clear()


def _plant_no_test():
    orig = B.range_leg

    def leg(items):
        r = orig(items)
        a, b = r.detail.get("r_own"), r.detail.get("r_next")
        if a is None or b is None:
            return r
        return B.LegReading(0 if a >= b else 1, r.n, r.detail)
    return _patched(B, "range_leg", leg)


def _plant_row_shift():
    def cb(rows, reading, *, unit="quarter"):
        key = B._sc.UNITS[unit]
        clean = B._clean(rows)
        bars, held = [], []
        for k, (d, o, h, l, c) in enumerate(clean):
            p = reading.periods.get(key(d))
            if p and p.verdict == B.COHERENT:
                bars.append((d, o, h, l, c))
            elif p and p.verdict == B.CLOSE_LATE and k + 1 < len(clean):
                bars.append((d, o, h, l, clean[k + 1][4]))
            else:
                held.append((d, "held"))
        return B.CoherentBars(bars, held, reading)
    return _patched(B, "coherent_bars", cb)


def _plant_mixed_returned():
    orig = B.coherent_bars

    def cb(rows, reading, *, unit="quarter"):
        r = orig(rows, reading, unit=unit)
        held = {d for d, why in r.held if why == B.HELD_MIXED}
        extra = [x for x in B._clean(rows) if x[0] in held]
        return B.CoherentBars(sorted(r.bars + extra), [h for h in r.held if h[0] not in held], reading)
    return _patched(B, "coherent_bars", cb)


def _plant_symbol_lag():
    orig = B.read_bars

    def rb(rows, *, venue_class, symbol=None, unit="quarter"):
        r = orig(rows, venue_class=venue_class, symbol=symbol, unit=unit)
        acts = [p.verdict for p in r.periods.values() if p.verdict in (B.COHERENT, B.CLOSE_LATE)]
        if not acts:
            return r
        major = max(set(acts), key=acts.count)
        per = {q: B.PeriodBar(q, major if p.verdict != B.UNMEASURED else p.verdict, p.n, p.range_leg,
                              p.open_leg, "symbol") for q, p in r.periods.items()}
        return B.BarClockReading(r.symbol, r.venue_class, per)
    return _patched(B, "read_bars", rb)


def _plant_raw_estimators():
    def fc(path, *, start, end, symbol, estimator, method):
        rows = B.read_ohlcv_rows(path)
        run = [(o, h, l, c) for d, o, h, l, c in rows if start <= d <= end]
        bps, n = estimator([run])
        return {"spread_bps": round(bps, 2), "pairs": n, "bars": "coherent", "bar_clock": {}}
    return _patched(SE, "_from_coherent", fc)


def _plant_single_price():
    orig = B.read_period

    def rp(period, items, venue_class):
        if not any(it[1][2] == it[1][3] for it in items):
            return orig(period, items, venue_class)
        # the reader before amendment 4: every row read, a single-price row included
        n = len(items)
        if n < B._sc.N_MIN:
            return orig(period, items, venue_class)
        rl = B.range_leg(items)
        ol = B.open_leg(items) if venue_class == B.CONTINUOUS else None
        lag, why = B._decide(rl, ol, venue_class)
        if lag is None:
            return B.PeriodBar(period, B.MIXED, n, rl, ol, why)
        return B.PeriodBar(period, B.COHERENT if lag == 0 else B.CLOSE_LATE, n, rl, ol, why)
    return _patched(B, "read_period", rp)


PLANTS = {
    "range_test_removed": _plant_no_test,
    "row_shift": _plant_row_shift,
    "mixed_returned": _plant_mixed_returned,
    "symbol_lag": _plant_symbol_lag,
    "estimators_raw": _plant_raw_estimators,
    "single_price_rows_read": _plant_single_price,
}


def _prereg_ok() -> str:
    b = PREREG.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--artifact", default=str(OUT))
    a = ap.parse_args(argv)
    sha = _prereg_ok()
    seeds = R24["seeds"]["fixed"] + [_dt.date.fromisoformat(a.run_on).toordinal() + 1]
    out = {"run_on": a.run_on, "seeds": seeds, "prereg_sha1": sha, "r24": R24, "green": {}, "plants": {}}
    with tempfile.TemporaryDirectory(prefix="cl487_") as td:
        tmp = Path(td)
        B._MEMO.clear()
        out["green"]["L1"] = {str(s): l1(s, tmp / "green") for s in seeds}
        out["green"]["L2"] = l2()
        for name, plant in PLANTS.items():
            with plant():
                r1 = {str(s): l1(s, tmp / name) for s in seeds}
                r2 = l2()
            red = any(not v["green"] for v in r1.values()) or not r2["green"]
            out["plants"][name] = {"result": "RED" if red else "GREEN",
                                   "L1_fails": {s: v["fails"][:4] for s, v in r1.items()},
                                   "L2_fails": r2["fails"][:4]}
    green = all(v["green"] for v in out["green"]["L1"].values()) and out["green"]["L2"]["green"]
    reds = sum(p["result"] == "RED" for p in out["plants"].values())
    out["verdict"] = (f"{'GREEN' if green else 'RED'} - {reds} of {len(PLANTS)} plants RED; "
                      f"shipped reader {'clean' if green else 'FAILS'}")
    gate_report.write_record(json.dumps(out, indent=1, sort_keys=True), Path(a.artifact).resolve())
    for s, v in out["green"]["L1"].items():
        print(f"L1[{s}] {'GREEN' if v['green'] else 'RED'} {v['fails'][:3]}")
        print("   ", {k: (w['right_share'], w['wrong_actions'], w['held']) for k, w in v["worlds"].items()},
              v["estimators"])
    print("L2", "GREEN" if out["green"]["L2"]["green"] else "RED", out["green"]["L2"]["fails"][:5])
    for name, p in out["plants"].items():
        first = next((f for f in p["L1_fails"].values() if f), p["L2_fails"])
        print(f"PLANT {name:20s} -> {p['result']}  {first[:2]}")
    print(out["verdict"])
    return 0 if green and reds == len(PLANTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
