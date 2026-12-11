"""MC gate for F14 / CL-1111, R-CL1111-1 (research/R-F14-16-rulings-1111-1217.md section 4, pre-registered at
a148cf5b before this file existed). Session A10, worktree wt-A10, 2026-12-11.

Does the W15 transform credit exactly the planted net dividend, never tax a split or a share distribution,
leave a declared ADR untouched, and give the same net returns on the dates two cache vintages share?

READING OF BAR (i), fixed in this file BEFORE any scored run and declared in the results: the
pre-registration writes the planted net total return as "raw price ratio times the product of
(1 + 0.85 D/C) over the planted ex-dates" without saying which C. The vendor's adjusted close takes the
dividend as the factor (1 - D/C_prev) (CRSP-style, the world's own construction), so the planted net
convention is the same factor at 85%: each ex-date contributes 1 / (1 - 0.85 D/C_prev), which is
1 + 0.85 D/(C_prev - 0.85 D). The economic reinvestment convention (C_t + 0.85 D)/C_prev differs from it
at second order; that gap is REPORTED, deciding nothing.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from typing import Dict, List, Optional, Sequence, Tuple

R24 = {"plants": ["W0: the gross adjusted series"],
       "twin": "a timeline with no dividends: W0 and W15 agree exactly",
       "red": ["W0 fails (i) recovery on every seed with at least one dividend"],
       "green": ["(i) recovery of the planted net total return, 1e-9 relative",
                 "(ii) split and bonus dates: the arm's return equals the gross adjusted return",
                 "(iii) an exception-list symbol comes back equal and NAMED",
                 "(iv) equal daily returns on the dates two vintages share"],
       "same_path": "W0 and W15 read the same adjusted series and ohlcv rows",
       "seeds": {"fixed": [1111, 20261211], "fresh": "passed as --seed, distinct from both"}}

FIXED_SEEDS = (1111, 20261211)
RATE = 0.15
TOL = 1e-9
DIVIDEND_CEILING = 0.10          # a factor step at or above 10% is not a dividend (step 3)
ADR_EXCEPTIONS = frozenset({"PSO.US", "AIQUY.US", "ATEYY.US"})


def net_of_withholding(series: Sequence[Tuple[str, float]], ohlcv_rows: Sequence[Tuple[str, float, float]],
                       symbol: str, *, rate: float = RATE,
                       not_dividend_dates: frozenset = frozenset()) -> Tuple[List[Tuple[str, float]], dict]:
    """(net series, reading). `series` is the adjusted (date, value) series the forward stage consumes;
    `ohlcv_rows` are (date, close, adjusted_close) from the same instrument's ohlcv cache. Each ex-date's
    gross yield is y = 1 - f(prev)/f(t), f = adjusted_close / close; a step of DIVIDEND_CEILING or more, or
    on a `not_dividend_dates` date, is not a dividend. The series is scaled so the ex-date's return is
    C_t / (C_prev (1 - (1 - rate) y)) in place of C_t / (C_prev (1 - y)). An exception-list symbol is
    returned unchanged and named. Ratios only: a later vintage's rescaling of history changes nothing."""
    series = list(series)
    if symbol in ADR_EXCEPTIONS:
        return series, {"state": "EXCEPTION", "symbol": symbol,
                        "why": "ADR of a non-US issuer: issuer-country rate UNMODELLED, credited gross"}
    steps: Dict[str, float] = {}
    prev = None
    for d, c, a in ohlcv_rows:
        if c is None or a is None or c <= 0 or a <= 0:
            prev = None
            continue
        f = a / c
        if prev is not None and d not in not_dividend_dates:
            y = 1.0 - prev / f
            if 1e-12 < y < DIVIDEND_CEILING:
                steps[d] = (1.0 - y) / (1.0 - (1.0 - rate) * y)
        prev = f
    last_ohlcv = ohlcv_rows[-1][0] if ohlcv_rows else None
    out, scale, taxed = [], 1.0, 0
    for d, v in series:
        if d in steps:
            scale *= steps[d]
            taxed += 1
        out.append((d, v * scale))
    return out, {"state": "NET", "symbol": symbol, "rate": rate, "ex_dates_taxed": taxed,
                 "ohlcv_last": last_ohlcv,
                 "after_ohlcv": sum(1 for d, _ in series if last_ohlcv is not None and d > last_ohlcv)}


def world(rng: random.Random, n: int = 750, *, dividends: bool = True):
    days = [f"d{i:04d}" for i in range(n)]
    close, events = [100.0], {}
    for i in range(1, n):
        close.append(close[-1] * math.exp(rng.gauss(0.0, 0.015)))
    if dividends:
        for i in range(30, n, 63):
            events[i] = ("div", rng.uniform(0.001, 0.02))
        if rng.random() < 0.1:
            events[rng.randrange(40, n - 40)] = ("div", rng.uniform(0.02, 0.09))
    if rng.random() < 0.2:
        i = rng.randrange(40, n - 40)
        events[i] = ("split", rng.choice([2.0, 3.0]))
    if rng.random() < 0.2:
        i = rng.randrange(40, n - 40)
        while i in events:
            i += 1
        events[i] = ("bonus", rng.uniform(1.02, 1.09))
    for i, (kind, x) in events.items():             # a split or bonus divides the raw price from day i
        if kind in ("split", "bonus"):
            for j in range(i, n):
                close[j] /= x
    m = [1.0] * n                                     # m[i]: the factor event i puts on every earlier day
    for i, (kind, x) in events.items():
        m[i] = (1.0 - x) if kind == "div" else 1.0 / x
    adj, cum = [0.0] * n, 1.0
    for j in range(n - 1, -1, -1):
        adj[j] = close[j] * cum
        cum *= m[j]
    return days, close, adj, events


def planted_net_total(close, events, rate=RATE, w_gross=False) -> float:
    tot = close[-1] / close[0]
    for i, (kind, x) in events.items():
        if kind == "div" and i > 0:
            tot *= 1.0 / (1.0 - (x if w_gross else (1.0 - rate) * x))
        elif kind in ("split", "bonus") and i > 0:
            tot *= x
    return tot


def run_seed(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    res = {"timelines": n, "recovery_fail": 0, "nondiv_fail": 0, "adr_fail": 0, "vintage_fail": 0,
           "plant_fail_i": 0, "with_dividend": 0, "twin_fail": 0, "after_ohlcv_untaxed": 0,
           "econ_gap_max": 0.0}
    for k in range(n):
        days, close, adj, ev = world(rng)
        series = list(zip(days, adj))
        rows = list(zip(days, close, adj))
        nd = frozenset(days[i] for i, (kind, _) in ev.items() if kind != "div")
        net, _ = net_of_withholding(series, rows, "SYN.US", not_dividend_dates=nd)
        got = net[-1][1] / net[0][1]
        want = planted_net_total(close, ev)
        if abs(got / want - 1.0) > TOL:
            res["recovery_fail"] += 1
        if any(kind == "div" for kind, _ in ev.values()):
            res["with_dividend"] += 1
            w0 = adj[-1] / adj[0]
            if abs(w0 / want - 1.0) > TOL:
                res["plant_fail_i"] += 1
        for i, (kind, _) in ev.items():
            if kind != "div":
                r_net = net[i][1] / net[i - 1][1]
                r_gross = adj[i] / adj[i - 1]
                if abs(r_net / r_gross - 1.0) > TOL:
                    res["nondiv_fail"] += 1
        adr, reading = net_of_withholding(series, rows, "PSO.US", not_dividend_dates=nd)
        if adr != series or reading.get("state") != "EXCEPTION":
            res["adr_fail"] += 1
        cut = len(days) - 60                         # an older fetch: the file 60 days shorter
        o_close, o_ev = close[:cut], {i: e for i, e in ev.items() if i < cut}
        o_m = [1.0] * cut
        for i, (kind, x) in o_ev.items():
            o_m[i] = (1.0 - x) if kind == "div" else 1.0 / x
        o_adj, cum = [0.0] * cut, 1.0
        for j in range(cut - 1, -1, -1):
            o_adj[j] = o_close[j] * cum
            cum *= o_m[j]
        o_net, _ = net_of_withholding(list(zip(days[:cut], o_adj)), list(zip(days[:cut], o_close, o_adj)),
                                      "SYN.US", not_dividend_dates=nd)
        for j in range(1, cut):
            if abs((o_net[j][1] / o_net[j - 1][1]) / (net[j][1] / net[j - 1][1]) - 1.0) > TOL:
                res["vintage_fail"] += 1
                break
        res["after_ohlcv_untaxed"] += sum(1 for i, (kind, _) in ev.items() if kind == "div" and i >= cut)
        tw_days, tw_close, tw_adj, tw_ev = world(random.Random(seed * 7919 + k), dividends=False)
        tw_nd = frozenset(tw_days[i] for i in tw_ev)
        tw_net, _ = net_of_withholding(list(zip(tw_days, tw_adj)), list(zip(tw_days, tw_close, tw_adj)),
                                       "SYN.US", not_dividend_dates=tw_nd)
        if any(abs(a[1] / b - 1.0) > TOL for a, b in zip(tw_net, tw_adj)):
            res["twin_fail"] += 1
        for i, (kind, x) in ev.items():           # reported: the vendor convention against (1 + 0.85 y)
            if kind == "div":
                gap = 1.0 / (1.0 - (1 - RATE) * x) - (1.0 + (1 - RATE) * x)
                res["econ_gap_max"] = max(res["econ_gap_max"], gap)
    res["ok"] = (res["recovery_fail"] == 0 and res["nondiv_fail"] == 0 and res["adr_fail"] == 0
                 and res["vintage_fail"] == 0 and res["twin_fail"] == 0
                 and res["plant_fail_i"] == res["with_dividend"] and res["with_dividend"] > 0)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS}")
        return 2
    seeds = list(FIXED_SEEDS) + [a.seed]
    per = {s: run_seed(s, a.n) for s in seeds}
    for s, r in per.items():
        print(s, r)
    verdict = all(r["ok"] for r in per.values())
    print("VERDICT:", "BUILD W15" if verdict else "DO NOT BUILD (W0 stands; R-CL1111-1 to Hussain)")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"gate": "mc_cl1111_withholding", "seeds": seeds, "n": a.n,
                                 "per_seed": {str(k): v for k, v in per.items()}, "verdict": verdict},
                                indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
    sys.exit(main())
