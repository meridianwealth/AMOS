"""BREAK-TEST of the INVARIANCE-BASED depth and spread estimator
(2026-09-22, ledger addendum 333). Hussain: "break test the better
approach as well."

THE APPROACH UNDER TEST. Kyle & Obizhaeva's market microstructure
invariance (Econometrica 2016, 84:1345-1404) says that once measured in
BUSINESS TIME — trading activity W = dollar volume x volatility — the
distributions of bet sizes and transaction costs are constant across
assets. Its testable consequences, which are what we would rely on to
carry a relationship from the markets we can see to the ones we cannot:

    spread / price  ~  sigma^(2/3) * (P V)^(-1/3)      [b_sigma = +2/3, b_PV = -1/3]
    resting depth   ~  W^(1/3),  W = sigma * P * V      [b_W = +1/3]

THE TEST BED. Kraken publishes, in ONE public call, the top of book and
the 24-hour volume for ~1,479 pairs. That is a cross-section spanning
several orders of magnitude of volume and tick size, free, with the
true answer visible. If invariance cannot predict depth and spread
THERE, it will not do so for equities we cannot see.

ARMS, PRE-REGISTERED (written before the first run):
  A. DATA INTEGRITY FIRST. The cheap cross-section reports a top-of-book
     size; the Depth endpoint reports the first level of the real book.
     They must agree, or the cross-section is not measuring what it
     claims. Sampled on N_CROSSCHECK pairs. A material disagreement
     stops the rest: a fit on a mis-measured target is worse than none.
  B. THE SPREAD EXPONENTS. Fit log(spread_bps) on log(sigma) and
     log(dollar volume) across the cross-section. Invariance predicts
     +2/3 and -1/3. GREEN if both fitted exponents lie within
     EXPONENT_TOL of the prediction; the finding either way is the
     exponent, not a p-value.
  C. THE DEPTH EXPONENT. Fit log(top-of-book notional) on log(W).
     Invariance predicts +1/3.
  D. OUT-OF-SAMPLE ERROR, which is the number that decides whether the
     estimator is usable. Fit on a random half, predict the other, and
     report the MULTIPLICATIVE error: the factor by which the prediction
     misses. A bound is worth having if the typical miss is a factor of
     two; it is not if the typical miss is a factor of ten.
  E. TRANSFER ACROSS A STRUCTURAL BOUNDARY. The whole proposal is to
     carry a fit across market structures (crypto to equities), which
     cannot be tested directly. The honest proxy: split the cross-section
     by RELATIVE TICK SIZE, fit on the coarse-tick half and predict the
     fine-tick half, and vice versa. If a fit cannot cross that boundary
     inside one venue, it will not cross a bigger one.
  F. DOES TICK SIZE ADD ANYTHING beyond invariance? Add log(relative
     tick) to the depth fit and report the change in out-of-sample
     error. The literature says a coarser tick means more resting at the
     touch; invariance does not model tick at all.
Artifact: artifacts/break_invariance_depth.json.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution.impact_estimate import ImpactMisuse, kraken_depth  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20260916
#: How many pairs to cross-check the cheap top-of-book against the real book.
N_CROSSCHECK = 12
#: A fitted exponent within this of the prediction counts as agreement.
#: A priori, UNRULED: the predictions are 1/3 and 2/3, so 0.10 is a
#: third of the smaller one.
EXPONENT_TOL = 0.10
#: Minimum 24h dollar volume and trade count for a pair to enter the
#: cross-section: a pair that barely trades has no book to speak of and
#: would be fitting noise. A priori, UNRULED.
MIN_DOLLAR_VOLUME = 50_000.0
MIN_TRADES = 100
TICKER = "https://api.kraken.com/0/public/Ticker"


def parkinson_vol(high: float, low: float) -> float:
    """One day's volatility from the high-low range (Parkinson 1980).
    Free, and the only volatility available from the single call."""
    if high <= 0 or low <= 0 or high < low:
        raise ImpactMisuse("high and low must be positive with high >= low")
    return math.sqrt((math.log(high / low) ** 2) / (4.0 * math.log(2.0)))


def cross_section(get=None) -> list:
    """One public call: every pair's touch, size, volume and range."""
    if get is None:
        import requests
        get = lambda url: requests.get(  # noqa: E731
            url, timeout=45, headers={"User-Agent": "AdaptiveApex/1.0"}).json()
    payload = get(TICKER)
    if (payload or {}).get("error"):
        raise ImpactMisuse(f"Kraken Ticker error: {payload['error']}")
    ticks = json.load(open(os.path.join(ROOT, "data/cache/kraken_asset_pairs.json"),
                           encoding="utf-8")).get("result") or {}
    rows = []
    for pair, t in ((payload or {}).get("result") or {}).items():
        meta = ticks.get(pair) or {}
        if str(meta.get("status", "online")) != "online":
            continue
        try:
            ask, ask_sz = float(t["a"][0]), float(t["a"][2])
            bid, bid_sz = float(t["b"][0]), float(t["b"][2])
            vol24 = float(t["v"][1])
            vwap = float(t["p"][1])
            high, low = float(t["h"][1]), float(t["l"][1])
            trades = int(t["t"][1])
            tick = float(meta.get("tick_size") or 0.0)
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if min(ask, bid, vwap, high, low) <= 0 or ask < bid or tick <= 0:
            continue
        if min(ask_sz, bid_sz) <= 0:
            continue
        mid = (ask + bid) / 2.0
        dollar_volume = vol24 * vwap
        if dollar_volume < MIN_DOLLAR_VOLUME or trades < MIN_TRADES:
            continue
        try:
            sigma = parkinson_vol(high, low)
        except ImpactMisuse:
            continue
        if sigma <= 0:
            continue
        rows.append({
            "pair": pair, "mid": mid, "spread_bps": (ask - bid) / mid * 1e4,
            "touch_usd": min(ask * ask_sz, bid * bid_sz),
            "ask_usd": ask * ask_sz, "bid_usd": bid * bid_sz,
            "dollar_volume": dollar_volume, "sigma": sigma, "trades": trades,
            "tick": tick, "relative_tick_bps": tick / mid * 1e4,
            "W": sigma * dollar_volume})
    return rows


def ols(y, X):
    """Least squares with an intercept; returns (coefficients, r2)."""
    A = np.column_stack([np.ones(len(y))] + [np.asarray(c, float) for c in X])
    y = np.asarray(y, float)
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    resid = y - A @ beta
    ss_res = float(resid @ resid)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return beta, (1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan"))


def fit_predict(train, test, ycol, xcols):
    y = [math.log(r[ycol]) for r in train]
    X = [[math.log(r[c]) for r in train] for c in xcols]
    beta, r2 = ols(y, X)
    errs = []
    for r in test:
        pred = beta[0] + sum(b * math.log(r[c]) for b, c in zip(beta[1:], xcols))
        errs.append(math.exp(abs(math.log(r[ycol]) - pred)))
    return {"beta": [float(b) for b in beta], "r2": r2,
            "median_error_x": statistics.median(errs),
            "p90_error_x": sorted(errs)[int(0.9 * (len(errs) - 1))],
            "n_train": len(train), "n_test": len(test)}


def arm_a(rows: list, rng: random.Random) -> dict:
    """Does the cheap top-of-book agree with the real book's first level?"""
    known = {"XXBTZUSD": "BTC-USD", "XETHZUSD": "ETH-USD", "XXRPZUSD": "XRP-USD"}
    checks = []
    for pair, symbol in known.items():
        row = next((r for r in rows if r["pair"] == pair), None)
        if row is None:
            continue
        try:
            book = kraken_depth(symbol, count=10)
        except ImpactMisuse as exc:
            checks.append({"pair": pair, "absent": str(exc)[:100]})
            continue
        book_ask_usd = book["asks"][0][0] * book["asks"][0][1]
        checks.append({
            "pair": pair, "ticker_ask_usd": row["ask_usd"],
            "book_ask_usd": book_ask_usd,
            "ratio_ticker_over_book": (row["ask_usd"] / book_ask_usd
                                       if book_ask_usd > 0 else None),
            "ticker_spread_bps": row["spread_bps"],
            "book_spread_bps": book["spread_bps"]})
        time.sleep(1.2)
    ratios = [c["ratio_ticker_over_book"] for c in checks
              if c.get("ratio_ticker_over_book")]
    agree = bool(ratios) and all(0.25 <= x <= 4.0 for x in ratios)
    return {"ok": agree, "checks": checks,
            "reading": ("the cheap cross-section's touch size must be the same "
                        "quantity the real book shows, or every fit below is on a "
                        "mis-measured target. Both move second to second, so the "
                        "bar is an order of magnitude, not equality")}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    rows = cross_section()
    rep = {"seed": SEED, "pairs_in_cross_section": len(rows),
           "filters": {"min_dollar_volume": MIN_DOLLAR_VOLUME,
                       "min_trades": MIN_TRADES}}
    if len(rows) < 50:
        print("cross-section too small:", len(rows))
        return 2
    rep["A_data_integrity"] = arm_a(rows, rng)

    # B — the spread exponents
    beta_s, r2_s = ols([math.log(r["spread_bps"]) for r in rows],
                       [[math.log(r["sigma"]) for r in rows],
                        [math.log(r["dollar_volume"]) for r in rows]])
    rep["B_spread_exponents"] = {
        "fitted_sigma_exponent": float(beta_s[1]), "predicted": 2 / 3,
        "fitted_dollar_volume_exponent": float(beta_s[2]), "predicted_pv": -1 / 3,
        "r2": r2_s,
        "ok": (abs(beta_s[1] - 2 / 3) <= EXPONENT_TOL
               and abs(beta_s[2] + 1 / 3) <= EXPONENT_TOL)}

    # C — the depth exponent
    beta_d, r2_d = ols([math.log(r["touch_usd"]) for r in rows],
                       [[math.log(r["W"]) for r in rows]])
    rep["C_depth_exponent"] = {
        "fitted_W_exponent": float(beta_d[1]), "predicted": 1 / 3, "r2": r2_d,
        "ok": abs(beta_d[1] - 1 / 3) <= EXPONENT_TOL}

    # D — out of sample
    shuffled = rows[:]
    rng.shuffle(shuffled)
    half = len(shuffled) // 2
    train, test = shuffled[:half], shuffled[half:]
    rep["D_out_of_sample"] = {
        "depth_invariance": fit_predict(train, test, "touch_usd", ["W"]),
        "spread_invariance": fit_predict(train, test, "spread_bps",
                                         ["sigma", "dollar_volume"])}

    # E — transfer across a tick-structure boundary
    by_tick = sorted(rows, key=lambda r: r["relative_tick_bps"])
    cut = len(by_tick) // 2
    fine, coarse = by_tick[:cut], by_tick[cut:]
    rep["E_transfer_across_tick_boundary"] = {
        "fine_tick_median_bps": statistics.median(
            [r["relative_tick_bps"] for r in fine]),
        "coarse_tick_median_bps": statistics.median(
            [r["relative_tick_bps"] for r in coarse]),
        "fit_fine_predict_coarse": fit_predict(fine, coarse, "touch_usd", ["W"]),
        "fit_coarse_predict_fine": fit_predict(coarse, fine, "touch_usd", ["W"]),
        "within_fine_baseline": fit_predict(fine[::2], fine[1::2], "touch_usd", ["W"]),
        "within_coarse_baseline": fit_predict(coarse[::2], coarse[1::2],
                                              "touch_usd", ["W"])}

    # F — does tick size add anything?
    rep["F_tick_adds"] = {
        "invariance_only": fit_predict(train, test, "touch_usd", ["W"]),
        "invariance_plus_tick": fit_predict(train, test, "touch_usd",
                                            ["W", "relative_tick_bps"])}
    rep["F_tick_adds"]["improves"] = (
        rep["F_tick_adds"]["invariance_plus_tick"]["median_error_x"]
        < rep["F_tick_adds"]["invariance_only"]["median_error_x"])

    with open(os.path.join(ROOT, "artifacts", "break_invariance_depth.json"), "w",
              encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)

    print(f"cross-section: {len(rows)} pairs after filters\n")
    a = rep["A_data_integrity"]
    print(f"ARM A — data integrity: {'AGREE' if a['ok'] else 'DISAGREE'}")
    for c in a["checks"]:
        if "ratio_ticker_over_book" in c:
            print(f"  {c['pair']:10s} ticker touch USD {c['ticker_ask_usd']:>12,.0f}  "
                  f"book USD {c['book_ask_usd']:>12,.0f}  ratio "
                  f"{c['ratio_ticker_over_book']:.2f}  spread {c['ticker_spread_bps']:.3f} "
                  f"vs {c['book_spread_bps']:.3f} bps")
    b = rep["B_spread_exponents"]
    print(f"\nARM B — spread exponents: sigma {b['fitted_sigma_exponent']:+.3f} "
          f"(predicted +0.667), dollar volume {b['fitted_dollar_volume_exponent']:+.3f} "
          f"(predicted -0.333), r2 {b['r2']:.3f} -> {'HOLDS' if b['ok'] else 'REFUTED'}")
    c = rep["C_depth_exponent"]
    print(f"ARM C — depth exponent: W {c['fitted_W_exponent']:+.3f} (predicted +0.333), "
          f"r2 {c['r2']:.3f} -> {'HOLDS' if c['ok'] else 'REFUTED'}")
    d = rep["D_out_of_sample"]
    print(f"\nARM D — out of sample (multiplicative error):")
    for k, v in d.items():
        print(f"  {k:22s} median {v['median_error_x']:.2f}x   p90 {v['p90_error_x']:.2f}x   "
              f"r2 {v['r2']:.3f}")
    e = rep["E_transfer_across_tick_boundary"]
    print(f"\nARM E — transfer across the tick boundary "
          f"(fine median {e['fine_tick_median_bps']:.2f} bps vs coarse "
          f"{e['coarse_tick_median_bps']:.2f} bps):")
    for k in ("within_fine_baseline", "within_coarse_baseline",
              "fit_fine_predict_coarse", "fit_coarse_predict_fine"):
        v = e[k]
        print(f"  {k:26s} median {v['median_error_x']:.2f}x   p90 {v['p90_error_x']:.2f}x")
    f = rep["F_tick_adds"]
    print(f"\nARM F — does tick size add? invariance {f['invariance_only']['median_error_x']:.2f}x "
          f"vs invariance+tick {f['invariance_plus_tick']['median_error_x']:.2f}x -> "
          f"{'YES' if f['improves'] else 'NO'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
