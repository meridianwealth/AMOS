r"""R-CL803-1, STEP 1: break each probe option ALONE on our own stores (session A7, 2026-11-20).

    py -3.14 research/measure_cl803_probe_options.py --bars <BTC-USD_CC_15m.csv> --probe-runs <probe_runs.jsonl>

Reads two live stores, read-only, and prints what each option's own failure costs:

  far       how often a resting order placed d percent away from the touch would be REACHED while it
            rests, read as the close-to-close move of the BTC-USD 15-minute store over one and two bars.
            Closes only, so an intra-bar spike that came back is not seen: the figures are a floor on
            the reach rate, stated as such.
  book      the BTC-GBP touch and the account's cash, as the weekly validate-only probe recorded them.
  money     what one filled order of the stated notional costs at the registry's bottom Kraken rung.
  rate_n    how many independent at-touch orders a RATE needs for a stated half-width, by the normal
            approximation n = z^2 p (1 - p) / w^2, and what those orders cost.

Figures passed in, each with its basis:
  --notional-gbp 7.0     the order size addendum 476 names ("the £7 he ratified").
  --taker-bps 80, --maker-bps 40   adaptive_apex/execution/cost_registry.py, Kraken bottom rung, measured
                         2026-09-26; Kraken's fee page read the same on 2026-11-20.
  --ordermin 0.00006     Kraken AssetPairs, XBTGBP, as served 2026-11-20.
No clock is read, no network is touched, nothing is written.

ADDED 2026-11-20, the return to step 1 that step 2 sent back: `rate_n_wilson`. The normal approximation
above is called inadequate at small n and at a proportion near zero by the two full-text sources step 2
read (NIST/SEMATECH e-Handbook 7.2.4.1; McGrath & Burke, arXiv 2109.02516). So the order count is also
found from the Wilson score interval, and the exact (Clopper-Pearson) interval at that count is printed
beside it. The normal figures stay printed, as what step 1 first said.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics

DISTANCES_PCT = (0.5, 1.0, 2.0, 3.0, 5.0)


def far(bars_path: str, recent_bars: int) -> dict:
    closes = [float(r["value"]) for r in csv.DictReader(open(bars_path, encoding="utf-8"))]
    out = {"bars": len(closes)}
    for label, series in (("all", closes), (f"last_{recent_bars}", closes[-recent_bars:])):
        for step in (1, 2):
            moves = [(b - a) / a * 100.0 for a, b in zip(series, series[step:])]
            n = len(moves)
            row = {"n": n, "worst_drop_pct": round(min(moves), 3), "worst_rise_pct": round(max(moves), 3)}
            for d in DISTANCES_PCT:
                row[f"drop_ge_{d}"] = round(sum(m <= -d for m in moves) / n, 6)
                row[f"rise_ge_{d}"] = round(sum(m >= d for m in moves) / n, 6)
            out[f"{label}_{step * 15}m"] = row
    return out


def book(probe_path: str) -> dict:
    pat = re.compile(r"GBP ([\d.]+).*?ask ([\d.]+) bid ([\d.]+) spread ([\d.]+)bps")
    cash, spreads, asks, dates = [], [], [], []
    for line in open(probe_path, encoding="utf-8"):
        if not line.strip():
            continue
        row = json.loads(line)
        m = pat.search(row.get("validate_only_tail", ""))
        if m:
            cash.append(float(m.group(1)))
            asks.append(float(m.group(2)))
            spreads.append(float(m.group(4)))
            dates.append(row.get("on"))
    return {"rows": len(spreads), "first": dates[0], "last": dates[-1],
            "cash_gbp_min": min(cash), "cash_gbp_max": max(cash),
            "spread_bps_median": statistics.median(spreads), "spread_bps_max": max(spreads),
            "last_ask_gbp": asks[-1]}


def wilson(x: int, n: int, z: float = 1.96):
    ph = x / n
    centre = (ph + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def exact(x: int, n: int, alpha: float = 0.05):
    from scipy.stats import beta
    lo = 0.0 if x == 0 else float(beta.ppf(alpha / 2, x, n - x + 1))
    hi = 1.0 if x == n else float(beta.ppf(1 - alpha / 2, x + 1, n - x))
    return lo, hi


def rate_n_wilson(p: float, w: float) -> dict:
    """The smallest n whose Wilson interval, at the count nearest p * n, is no wider than 2w, and stays
    so for the next 25 counts (the interval's width is not monotone in n)."""
    def ok(n):
        lo, hi = wilson(round(p * n), n)
        return (hi - lo) / 2 <= w
    n = 2
    while not all(ok(m) for m in range(n, n + 26)):
        n += 1
    x = round(p * n)
    wl, wh = wilson(x, n)
    el, eh = exact(x, n)
    return {"true_rate": p, "half_width": w, "orders": n, "events_at_that_rate": x,
            "wilson_interval": [round(wl, 4), round(wh, 4)],
            "exact_interval": [round(el, 4), round(eh, 4)]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", required=True)
    ap.add_argument("--probe-runs", required=True)
    ap.add_argument("--recent-bars", type=int, default=70080)       # 2 years of 15-minute bars
    ap.add_argument("--notional-gbp", type=float, default=7.0)
    ap.add_argument("--taker-bps", type=float, default=80.0)
    ap.add_argument("--maker-bps", type=float, default=40.0)
    ap.add_argument("--ordermin", type=float, default=0.00006)
    a = ap.parse_args(argv)
    bk = book(a.probe_runs)
    n_gbp = a.notional_gbp
    money = {
        "maker_fee_pence": round(n_gbp * a.maker_bps / 100.0, 2),
        "taker_fee_pence": round(n_gbp * a.taker_bps / 100.0, 2),
        "fill_then_taker_unwind_pence": round(n_gbp * (a.maker_bps + a.taker_bps) / 100.0, 2),
        "taker_fill_then_taker_unwind_pence": round(n_gbp * 2 * a.taker_bps / 100.0, 2),
        "ordermin_gbp_at_last_ask": round(a.ordermin * bk["last_ask_gbp"], 2),
        "quantity_btc_at_last_ask": round(n_gbp / bk["last_ask_gbp"], 8),
    }
    rate_n = []
    for p in (0.05, 0.15):
        for w in (0.10, 0.05):
            n = math.ceil(1.96 ** 2 * p * (1 - p) / w ** 2)
            rate_n.append({"true_rate": p, "half_width": w, "orders": n,
                           "fees_gbp_if_85pct_fill_and_taker_unwind":
                               round(n * 0.85 * n_gbp * (a.maker_bps + a.taker_bps) / 1e4, 2),
                           "notional_gbp_passed_through": round(n * 0.85 * n_gbp, 2)})
    rate_w = []
    for p in (0.05, 0.15):
        for w in (0.10, 0.05):
            row = rate_n_wilson(p, w)
            row["fees_gbp_if_85pct_fill_and_taker_unwind"] = round(
                row["orders"] * 0.85 * n_gbp * (a.maker_bps + a.taker_bps) / 1e4, 2)
            rate_w.append(row)
    zero_bound = {str(n): round(1 - 0.05 ** (1 / n), 3) for n in (1, 3, 4, 5, 10, 30, 60)}
    print(json.dumps({"far": far(a.bars, a.recent_bars), "book": bk, "money": money,
                      "rate_n": rate_n, "rate_n_wilson": rate_w, "zero_event_95pct_upper_bound": zero_bound}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
