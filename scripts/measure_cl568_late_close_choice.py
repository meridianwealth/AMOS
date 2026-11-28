"""CL-568's break test: which close should price a sub-day decision whose delay
bound is longer than its bar? Read-only on the cache; it writes only `--out`.

    py -3.14 scripts/measure_cl568_late_close_choice.py --cache <data/cache> --out <file>

THE CANDIDATES, for a decision at close k with instant t and bound b:
  A  RULED   R-CL521-2: the first close of the same series at or after t + b
  B  NEXT    the next close of the same series, k + 1
  C  FIRST15 the first 15m close at or after t + b (a 1h series only)
  D  BEFORE  the last close of the same series at or before t + b, never before
             k + 1 (B and D are the same fill when b is under two bars)
  E  NEAREST whichever of A and D lies nearer t + b, A on a tie
A decision whose delay runs past its session's close is the same fill under all
of them: R-CL521-3 reads the bound, and no candidate here touches it.

THE LEGS
  ACCURACY  mean |error| in bps against the minute price at t + b, one week, the
            same decisions for every candidate; paired t of each against A.
  DIRECTION the error signed by the last bar's direction (a momentum rule buys
            after a rise, a reversal rule is its negative), so a fill that reads
            better than the price at the bound shows up with a sign.
  TRADES    `ma_cross` N=20 and N=100, the plain price rule the judge half's
            measurement used, whole cache, same trades under every candidate,
            net per trade; per-trade paired B minus C.
  SWEEP     ACCURACY again at bounds nobody holds today, so a rule that wins only
            at the 60 s excess is seen to.

THE RULE, fixed before the first run:
  ELIGIBLE  beats A at paired t <= -2 on BOTH SPY.US 1h and EURUSD.FOREX 1h at
            IBKR's 3,660 s.
  FLATTERS  on either of those series, |DIRECTION mean| >= 1 bp at |t| >= 2, or
            TRADES B minus C >= 1 bp a trade at t >= 2 on a point. 1 bp, chosen a
            priori: under the cheapest registered spread in the estate
            (EURUSD.FOREX 1.40 bps, `execution/cost_registry.py`).
  CHOICE    the lowest |error| among ELIGIBLE and not FLATTERS. A difference under
            |t| 2 is a tie, and a tie goes to the candidate reading one file.
            None eligible: keep A. It decides a recommendation and nothing else.

TWO AMENDMENTS AFTER THE FIRST RUN, neither moving the rule:
  (1) ACCURACY now leaves out decisions whose ruled fill IS the next close, as
      `scripts/measure_cl521_judge_late_fill.py` always did. All candidates are
      one fill there, so they cannot separate them, and on SPY they are the file's
      one after-hours bar a day, whose truth minute is an after-hours print: five
      of them moved SPY 1h from n=25 to n=30 and A from 12.45 to 18.14.
  (2) E is ADDED because the first run's SWEEP showed it, so it is a reading made
      after seeing the data and is NOT a candidate under THE RULE. Its evidence is
      the sweep's count of bounds, which the rule did not fix in advance.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import math
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.research import fill_convention as fc  # noqa: E402
from adaptive_apex.research import intraday_session as isn  # noqa: E402
from scripts.measure_cl521_judge_late_fill import _minutes, _plan, _series  # noqa: E402

SYMBOLS = ("SPY.US", "EURUSD.FOREX", "BTC-USD.CC")
IBKR_BOUND = 3660.0
SWEEP = {"1h": (3660.0, 3900.0, 4500.0, 5100.0, 5700.0, 6300.0, 6900.0, 7140.0),
         "15m": (960.0, 1200.0, 1500.0, 2100.0, 2700.0, 3660.0)}
COST = 2e-4        # the judge half's flat comparison figure, chosen a priori
FLATTER_BPS = 1.0  # see THE RULE
NAMES = ("A", "B", "C", "D", "E")


def _paired(xs, ys):
    d = [a - b for a, b in zip(xs, ys)]
    if len(d) < 3:
        return None, None
    se = statistics.stdev(d) / math.sqrt(len(d))
    return statistics.fmean(d), (statistics.fmean(d) / se if se else None)


class Prices:
    """The four candidates' fill bar or price for one series at one bound."""

    def __init__(self, cache, sym, interval, series, bound):
        self.closes = [c for _, c in series]
        self.plan, self.close_at = _plan(sym, interval, series, bound)
        self.times = [self.close_at[d] for d, _ in series]
        self.lat = dt.timedelta(seconds=bound)
        self.fine, self.fine_t = [], []
        if interval == "1h":
            clock = isn.SessionClock(sym)
            self.fine = sorted((isn.close_instant(sym, "15m", d, clock), c)
                               for d, c in _series(cache, sym, "15m"))
            self.fine_t = [t for t, _ in self.fine]

    def at(self, k):
        """{candidate: price} for a decision at close k; None where a fill
        does not exist. A held decision is one fill under all four."""
        f = self.plan.fill_bar[k]
        if f is None:
            return None
        a = self.closes[f]
        if self.plan.past_close[k]:
            return dict.fromkeys(NAMES, a)
        due = self.times[k] + self.lat
        j = k + 1
        while j + 1 < len(self.times) and self.times[j + 1] is not None and self.times[j + 1] <= due:
            j += 1
        # the ruled fill's own instant, against the last close at or before the bound
        late = self.times[f] - due
        early = due - self.times[j]
        out = {"A": a, "B": self.closes[k + 1], "D": self.closes[j], "C": None,
               "E": self.closes[j] if early < late else a}
        if self.fine_t:
            q = bisect.bisect_left(self.fine_t, due)
            if q < len(self.fine):
                out["C"] = self.fine[q][1]
        return out


def accuracy(cache, sym, interval, bound):
    minutes = _minutes(cache, sym)
    series = _series(cache, sym, interval)
    if not minutes or not series:
        return {"state": "ABSENT"}
    px = Prices(cache, sym, interval, series, bound)
    if not px.plan.fill_bar:
        return {"state": "NO_LATE_COLUMN", "bound_s": bound}
    ts = [t for t, _ in minutes]
    err = {n: [] for n in NAMES}
    sig = {n: [] for n in NAMES}
    for k in range(1, len(series) - 1):
        if (px.plan.fill_bar[k] is None or px.plan.past_close[k] or px.times[k] is None
                or px.plan.fill_bar[k] == k + 1):
            continue                           # amendment (1)
        due = px.times[k] + px.lat
        if due < ts[0] or due > ts[-1]:
            continue
        m = bisect.bisect_left(ts, due)
        if m >= len(ts) or ts[m] - due > dt.timedelta(minutes=5):
            continue
        truth = minutes[m][1]
        p = px.at(k)
        if p is None:
            continue
        side = 1.0 if px.closes[k] >= px.closes[k - 1] else -1.0
        for n in NAMES:
            if p[n] is not None:
                err[n].append(abs(p[n] / truth - 1) * 1e4)
                # a positive reading: the rule bought dearer than the price at the
                # bound; a negative one reads BETTER than that price
                sig[n].append(side * (p[n] / truth - 1) * 1e4)
    if len(err["A"]) < 3:
        return {"state": "TOO_FEW", "n": len(err["A"]), "bound_s": bound}
    out = {"state": "MEASURED", "bound_s": bound, "n": len(err["A"])}
    for n in NAMES:
        if not err[n]:
            continue
        out[n] = {"n": len(err[n]), "mean_abs_bps": round(statistics.fmean(err[n]), 2),
                  "signed_bps": round(statistics.fmean(sig[n]), 2)}
        zero = [0.0] * len(sig[n])
        out[n]["signed_t"] = _round(_paired(sig[n], zero)[1])
        if n != "A" and len(err[n]) == len(err["A"]):
            d, t = _paired(err[n], err["A"])
            out[n]["vs_A_bps"], out[n]["vs_A_t"] = _round(d), _round(t)
    if err["C"] and len(err["C"]) == len(err["B"]):
        d, t = _paired(err["B"], err["C"])
        out["B_vs_C"] = {"bps": _round(d), "t": _round(t)}
    return out


def _round(x):
    return round(x, 2) if x is not None else None


def trades(cache, sym, interval, bound):
    series = _series(cache, sym, interval)
    if len(series) <= rs.WARMUP + 50:
        return {"state": "ABSENT"}
    px = Prices(cache, sym, interval, series, bound)
    if not px.plan.fill_bar:
        return {"state": "NO_LATE_COLUMN"}
    fn = rs.SINGLE["ma_cross"]
    res = {"state": "MEASURED", "bars": len(series), "first": series[0][0],
           "last": series[-1][0], "points": []}
    for g in ({"N": 20}, {"N": 100}):
        pos = fc.positions_for(fn, series, dict(g, symbol=sym, interval=interval), rs.WARMUP)
        net = {n: [] for n in NAMES}
        cur, open_px = 0, None
        for j in sorted(pos):
            v = pos[j]
            if v == cur or j >= len(px.plan.fill_bar):
                continue
            if v and px.plan.past_close[j]:
                continue                       # not taken, asked again while it stands
            p = px.at(j)
            if p is None:
                continue
            if p["C"] is None:
                p = dict(p, C=p["A"])          # no 15m close: the ruled fill, so a
                                               # missing file cannot move the pair
            if cur and open_px:
                for n in NAMES:
                    net[n].append(cur * math.log(p[n] / open_px[n]) * 1e4 - 2 * COST * 1e4)
            cur, open_px = v, (p if v else None)
        row = {"family": "ma_cross", "params": g, "trades": len(net["A"])}
        for n in NAMES:
            if net[n]:
                row[f"net_per_trade_{n}_bps"] = round(statistics.fmean(net[n]), 2)
        if len(net["B"]) >= 3:
            d, t = _paired(net["B"], net["C"])
            row["B_minus_C_bps"], row["B_minus_C_t"] = _round(d), _round(t)
            d, t = _paired(net["B"], net["A"])
            row["B_minus_A_bps"], row["B_minus_A_t"] = _round(d), _round(t)
        res["points"].append(row)
    return res


def choice(acc, tr):
    """THE RULE in the docstring, on the two series IBKR prices today."""
    pair = ("SPY.US", "EURUSD.FOREX")
    out = {"eligible": [], "flatters": {}, "choice": "A"}
    for n in ("B", "C"):
        rows = [acc[s] for s in pair]
        if all(r.get("state") == "MEASURED" and (r.get(n, {}).get("vs_A_t") or 0) <= -2 for r in rows):
            out["eligible"].append(n)
        why = []
        for s, r in zip(pair, rows):
            c = r.get(n, {})
            if abs(c.get("signed_bps") or 0) >= FLATTER_BPS and abs(c.get("signed_t") or 0) >= 2:
                why.append(f"{s} signed {c['signed_bps']} bps t {c['signed_t']}")
        if n == "B":
            for s in pair:
                for pt in tr[s].get("points", []):
                    if (pt.get("B_minus_C_bps") or 0) >= FLATTER_BPS and (pt.get("B_minus_C_t") or 0) >= 2:
                        why.append(f"{s} N={pt['params']['N']} B-C {pt['B_minus_C_bps']} bps "
                                   f"t {pt['B_minus_C_t']}")
        out["flatters"][n] = why
    ok = [n for n in out["eligible"] if not out["flatters"][n]]
    if ok == ["B", "C"]:
        lose = [s for s in pair if abs((acc[s].get("B_vs_C") or {}).get("t") or 0) >= 2
                and acc[s]["B_vs_C"]["bps"] > 0]
        out["choice"] = "C" if lose else "B"
    elif ok:
        out["choice"] = ok[0]
    return out


def nearest_count(sweep):
    """Over every measured bound: E against A at |t| >= 2. Amendment (2)."""
    won = lost = tied = same = 0
    for per in sweep.values():
        for rows in per.values():
            for r in rows:
                if r.get("state") != "MEASURED" or "E" not in r:
                    continue
                t = r["E"].get("vs_A_t")
                if t is None:
                    same += 1
                elif t <= -2:
                    won += 1
                elif t >= 2:
                    lost += 1
                else:
                    tied += 1
    return {"E_beats_A": won, "E_loses_to_A": lost, "tied": tied, "one_fill": same}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    cache = Path(args.cache)
    res = {"at_ibkr_bound": {}, "trades": {}, "sweep": {}}
    for sym in SYMBOLS:
        res["at_ibkr_bound"][sym] = accuracy(cache, sym, "1h", IBKR_BOUND)
        res["trades"][sym] = trades(cache, sym, "1h", IBKR_BOUND)
        for iv, bounds in SWEEP.items():
            res["sweep"].setdefault(sym, {})[iv] = [accuracy(cache, sym, iv, b) for b in bounds]
    res["rule"] = choice(res["at_ibkr_bound"], res["trades"])
    res["nearest_over_the_sweep"] = nearest_count(res["sweep"])
    text = json.dumps(res, indent=1, default=str)
    from adaptive_apex.governance.gate_report import write_record
    write_record(text.rstrip("\n") + "\n", Path(args.out))
    print(json.dumps(res["rule"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
